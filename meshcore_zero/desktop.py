"""Linux desktop host for the shared radio engine and responsive web interface."""
import asyncio
import fcntl
import logging
import os
from pathlib import Path
import shutil
import signal

log=logging.getLogger(__name__)

def data_directory():
    return Path(os.getenv('XDG_DATA_HOME',str(Path.home()/'.local/share')))/'meshcore-zero-linux'

def browser_command(url,directory):
    browser=shutil.which('chromium') or shutil.which('chromium-browser')
    if not browser:raise RuntimeError('Install Chromium to open the desktop window, or use --headless')
    return [browser,'--app='+url,'--user-data-dir='+str(directory/'browser'),
        '--no-first-run','--password-store=basic','--disable-sync','--disable-background-mode','--disable-extensions',
        '--start-maximized','--class=meshcore-zero-linux','--ozone-platform-hint=auto']

async def run(args):
    from .store import Store
    from .ui import UI
    from .radio import Backend
    from .platforms import HARDWARE
    from .sound import MessageSound
    from .signal_log import monitor
    from .web import WebServer
    directory=Path(args.data) if args.data else data_directory()
    directory.mkdir(parents=True,exist_ok=True,mode=0o700)
    lock=(directory/'desktop.lock').open('a')
    try:fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BlockingIOError:
        lock.close();raise RuntimeError('MeshCore Linux is already running') from None
    store=Store(directory);ui=UI(store);ui.background.allowed=False;ui.desktop=True
    if not store.get('name'):store.set('name','MeshCore Linux')
    if store.get('web_enabled') is None:store.set('web_enabled','on')
    sound=MessageSound(store)
    backend=Backend(store,notify=ui.notice,message_received=sound.received,hardware=HARDWARE[args.hardware])
    ui.backend=backend;backend.gps=ui.gps
    # No framebuffer, evdev grab, system idle override, low-power helper or Zero updater.
    stopped=asyncio.Event();loop=asyncio.get_running_loop();browser=None;local=None
    for sig in (signal.SIGINT,signal.SIGTERM):loop.add_signal_handler(sig,stopped.set)
    try:
        await backend.start()
        if not backend.engine:raise RuntimeError(backend.error or 'Radio startup failed')
        await ui.web.apply()  # Existing configured listener, including paired Wi-Fi access.
        if ui.web.error:raise RuntimeError(ui.web.error)
        local=DesktopWeb.server(ui)
        ui.desktop_web=local
        if not await local.start():raise RuntimeError('Cannot start desktop web listener')
        for work in (monitor(backend),ui.gps.run()):
            task=asyncio.create_task(work);ui.tasks.add(task);task.add_done_callback(ui.tasks.discard)
        url=f'http://127.0.0.1:{local.port}'
        log.info('Desktop ready at %s; configured web access: %s',url,ui.web.status())
        if not args.headless:
            browser=await asyncio.create_subprocess_exec(*browser_command(url,directory),stdout=asyncio.subprocess.DEVNULL,stderr=asyncio.subprocess.DEVNULL)
        async def wait():
            if browser:await browser.wait()
            else:await stopped.wait()
        work=asyncio.create_task(wait());stop=asyncio.create_task(stopped.wait())
        try:await asyncio.wait((work,stop),timeout=args.duration,return_when=asyncio.FIRST_COMPLETED)
        finally:
            for task in (work,stop):task.cancel()
            await asyncio.gather(work,stop,return_exceptions=True)
    finally:
        ui.running=False
        if browser and browser.returncode is None:
            browser.terminate()
            try:await asyncio.wait_for(browser.wait(),5)
            except asyncio.TimeoutError:browser.kill();await browser.wait()
        if local and local is not ui.web.server:await local.close()
        await ui.web.close()
        tasks=list(ui.tasks)
        for task in tasks:task.cancel()
        await asyncio.gather(*tasks,return_exceptions=True)
        await backend.close();await sound.close();store.db.close();lock.close()

class DesktopWeb:
    """Private loopback controls for pairing a remote browser from the app window."""
    @staticmethod
    def server(ui):
        from .web import WebServer,HTTPError
        class LocalServer(WebServer):
            def __init__(self):
                super().__init__(ui,port=0)
                script=Path(__file__).with_name('web_static')/'desktop.js'
                self.static['/desktop.js']=(script.read_bytes(),'text/javascript; charset=utf-8')
                data,kind=self.static['/']
                self.static['/']=(data.replace(b'</body>',b'<script src="/desktop.js"></script></body>'),kind)
            def get(self,path,query):
                if path=='/api/desktop/web':
                    auth=ui.web.auth
                    return {'url':ui.web.status(),'wifi':ui.store.get('web_access','device')=='wifi',
                        'code':auth.code if auth.remaining() else '', 'seconds':auth.remaining()}
                return super().get(path,query)
            async def post(self,path,body):
                if path!='/api/desktop/web':return await super().post(path,body)
                action=body.get('action')
                if action=='pair':
                    if not ui.web.server or not ui.web.server.auth:raise ValueError('Enable network access first')
                    ui.web.auth.start()
                elif action=='access':
                    if type(body.get('wifi')) is not bool:raise ValueError('Choose local or network access')
                    if body['wifi'] and body.get('confirm') is not True:raise ValueError('Confirm local-network browser access')
                    ui.store.set('web_enabled','on');ui.store.set('web_access','wifi' if body['wifi'] else 'device')
                    await ui.web.apply()
                    if ui.web.error:raise ValueError(ui.web.error)
                elif action=='revoke':ui.web.auth.revoke_all()
                else:raise HTTPError(400,'Unknown desktop action')
                return 200,self.get(path,{})
        return LocalServer()
