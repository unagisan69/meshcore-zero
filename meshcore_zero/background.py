"""Opt-in user service for receiving while the foreground client is closed."""
import asyncio
import logging
import os
from pathlib import Path
import signal
from .radio_conflict import command,ServiceError,is_running

UNIT='meshcore-zero-receiver.service'
UNIT_FILE=Path('/usr/share/meshcore-zero')/UNIT
log=logging.getLogger(__name__)

def data_directory():
    return Path(os.getenv('XDG_DATA_HOME',str(Path.home()/'.local/share')))/'meshcore-zero'

class BackgroundControl:
    def __init__(self,store,allowed=None):
        self.store=store
        self.allowed=(store.directory.resolve()==(Path.home()/'.local/share/meshcore-zero').resolve()) if allowed is None else allowed
    @property
    def enabled(self):return self.store.get('background_receiver','off')=='on'
    async def stop(self):
        if not self.allowed:return
        code,text=await command('/usr/bin/systemctl','--user','show',UNIT,'--property=LoadState,ActiveState,MainPID')
        fields=dict(line.split('=',1) for line in text.splitlines() if '=' in line)
        if fields.get('ActiveState')=='failed' and self.enabled:
            self.store.set('background_error','Receiver failed; check user service logs')
        if fields.get('LoadState')=='not-found' and fields.get('ActiveState','inactive') in ('inactive','failed') and fields.get('MainPID','0')=='0':return
        if code and not fields and not self.enabled:return
        if fields.get('LoadState')=='masked' and fields.get('ActiveState') in ('inactive','failed') and fields.get('MainPID')=='0':return
        if fields.get('LoadState') not in ('loaded','not-found') or code and fields.get('LoadState')!='not-found':raise ServiceError('Cannot check background receiver')
        code,_=await command('/usr/bin/systemctl','--user','stop',UNIT,timeout=25)
        if code:raise ServiceError('Cannot stop background receiver; radio not started')
        code,text=await command('/usr/bin/systemctl','--user','show',UNIT,'--property=ActiveState,MainPID')
        fields=dict(line.split('=',1) for line in text.splitlines() if '=' in line)
        if code or fields.get('ActiveState') not in ('inactive','failed') or fields.get('MainPID')!='0':
            raise ServiceError('Background receiver still owns the radio')
    async def prepare(self):
        if not self.allowed:raise ServiceError('Background reception requires the installed app data directory')
        code,_=await command('/usr/bin/systemctl','--user','link',str(UNIT_FILE),timeout=20)
        if code:raise ServiceError('Cannot register background receiver user unit')
        code,_=await command('/usr/bin/systemctl','--user','daemon-reload',timeout=20)
        if code:raise ServiceError('User service manager is unavailable')
        code,text=await command('/usr/bin/systemctl','--user','show',UNIT,'--property=LoadState',timeout=10)
        if code or 'LoadState=loaded' not in text:raise ServiceError('Background receiver unit is unavailable')
    async def start(self):
        if not self.allowed or not self.enabled:return
        await self.prepare()  # Register/refresh the private unit after package upgrades.
        code,_=await command('/usr/bin/systemctl','--user','--no-block','start',UNIT,timeout=10)
        if code:raise ServiceError('Background receiver failed; check user service logs')
        self.store.set('background_error','')
    async def set_enabled(self,enabled):
        if enabled:await self.prepare()
        else:await self.stop()
        self.store.set('background_receiver','on' if enabled else 'off')
        self.store.set('background_error','')

async def receiver(directory=None):
    """Receive and serve the configured web client without owning the display."""
    from .store import Store
    from .radio import Backend
    store=Store(directory or data_directory(),recover_pending=False)
    from .ui import UI
    from .signal_log import monitor
    ui=UI(store)
    backend=Backend(store,notify=ui.notice)
    ui.backend=backend
    backend.gps=ui.gps
    stopped=asyncio.Event();loop=asyncio.get_running_loop()
    for sig in (signal.SIGTERM,signal.SIGINT):loop.add_signal_handler(sig,stopped.set)
    try:
        if store.get('background_receiver','off')!='on':return
        if await is_running():raise ServiceError('MeshZero is running; receiver not started')
        await backend.start()
        if not backend.engine:raise ServiceError('Background radio startup failed')
        await ui.web.apply()
        for work in (monitor(backend),ui.gps.run(allow_broadcast=False)):
            task=asyncio.create_task(work);ui.tasks.add(task);task.add_done_callback(ui.tasks.discard)
        if ui.web.error:log.warning('Background web client: %s',ui.web.error)
        # Notify readiness only after the CAP is initialized and subscriptions exist.
        address=os.getenv('NOTIFY_SOCKET')
        if address:
            import socket
            with socket.socket(socket.AF_UNIX,socket.SOCK_DGRAM) as sock:
                sock.connect('\0'+address[1:] if address.startswith('@') else address)
                sock.sendall(b'READY=1\nSTATUS=Receiving MeshCore messages')
        log.info('Background receiver ready')
        await stopped.wait()
    finally:
        ui.running=False
        await ui.web.close()
        tasks=list(ui.tasks)
        for task in tasks:task.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)
        await backend.close();store.db.close()
        log.info('Background receiver stopped; radio released')

class BackgroundUI:
    def __init__(self,ui):self.ui=ui;self.choice=0;self.state='confirm';self.error=''
    def open(self):self.choice=0;self.state='confirm';self.error='';self.ui.screen='background'
    def revision(self):return self.choice,self.state,self.error
    async def key(self,key):
        u=self.ui
        if self.state=='busy':return
        if key=='escape' or self.state=='error' and key=='enter':u.settings_ui.focus('background');return
        if key in ('tab','left','right','up','down'):self.choice=1-self.choice
        elif key=='enter':
            if self.choice==0:u.settings_ui.focus('background');return
            self.state='busy'
            async def change():
                try:
                    await u.background.set_enabled(not u.background.enabled)
                    u.settings_ui.focus('background');u.notice('Background '+('on when app closes' if u.background.enabled else 'off · radio released on exit'))
                except ServiceError as exc:self.state='error';self.error=str(exc)
            task=asyncio.create_task(change());u.tasks.add(task);task.add_done_callback(u.tasks.discard)
    def draw(self):
        from PIL import Image,ImageDraw
        from .ui import BG,PANEL,SELECT,TEXT,MUTED,ACCENT
        u=self.ui;img=Image.new('RGB',(320,170),BG);d=ImageDraw.Draw(img);u.draw_tabs(img)
        enabling=not u.background.enabled
        u.text.draw(img,(10,25),'Background receiver',TEXT,13,True,300)
        lines=(['Keep receiving and web access on close.', 'Disable this BEFORE using another app', 'that uses the LoRa radio CAP.', 'Reopening MeshCore takes radio control.', 'Brief radio pause during handoff.'] if enabling else ['Stop receiving while MeshCore is closed.', 'Exit will fully release the LoRa CAP.', 'Other LoRa apps can then use the radio.'])
        if self.state=='error':lines=[self.error,'No preference was changed.']
        for i,line in enumerate(lines):u.text.draw(img,(10,48+i*13),line,MUTED,10,width=300)
        for i,label in enumerate(('Cancel','Enable' if enabling else 'Disable')):
            x=8+i*156;d.rounded_rectangle((x,120,x+148,146),4,fill=SELECT if self.choice==i else PANEL)
            u.text.draw(img,(x+40,126),label,ACCENT if self.choice==i else TEXT,11,True,width=100)
        u.text.draw(img,(10,155),'Please wait…' if self.state=='busy' else 'Arrows choose   Enter confirm   Esc back',MUTED,9,width=300)
        return img
