"""Small-screen download controls for one replaceable local street map."""
from PIL import Image,ImageDraw
from .offline_maps import RADII,SOURCES

class OfflineMapUI:
    def __init__(self,ui):self.ui=ui;self.selected=1;self.confirm=None;self.choice=1;self.error='';self.origin='map'
    def open(self):self.origin=self.ui.screen if self.ui.screen in ('map','settings') else 'map';self.ui.screen='offline_maps';self.confirm=None;self.error=''
    def revision(self):
        m=self.ui.offline_maps
        return self.selected,self.confirm,self.choice,self.error,m.state,m.received,m.message,m.stamp
    async def key(self,key):
        u=self.ui;m=u.offline_maps
        if key=='tab':u.switch_tab(4);return
        if key=='escape':
            if self.confirm:self.confirm=None
            else:u.screen=self.origin
            return
        if self.confirm:
            if key in ('left','right','up','down'):self.choice=1-self.choice
            elif key=='enter':
                if self.choice==0:
                    try:
                        if self.confirm=='remove':m.remove(True)
                        else:m.start(u.map_ui.centre()[0],RADII[self.selected],True)
                        self.error=''
                    except ValueError as exc:self.error=str(exc)
                self.confirm=None
            return
        if key in ('up','down'):self.selected=max(0,min(5,self.selected+(1 if key=='down' else -1)))
        elif key=='enter':
            if m.state=='downloading':m.stop();return
            if self.selected==4:
                keys=list(SOURCES);current=u.store.get('map_provider','auto');u.store.set('map_provider',keys[(keys.index(current)+1)%len(keys)]);return
            self.confirm='remove' if self.selected==5 else 'download';self.choice=1
    def draw(self):
        from .ui import BG,TEXT,MUTED,ACCENT,SELECT,PANEL
        u=self.ui;m=u.offline_maps;info=m.snapshot();img=Image.new('RGB',(320,170),BG);d=ImageDraw.Draw(img);u.draw_tabs(img)
        def text(x,y,s,color=TEXT,size=10):u.text.draw(img,(x,y),s,color,size,width=304-x)
        text(10,25,'Offline street map',ACCENT,13)
        if self.confirm:
            if self.confirm=='download':
                text(9,49,f'Download {RADII[self.selected]} km radius?')
                text(9,69,'Area → Dresel / Private.coffee.',MUTED,10)
                text(9,88,'Replaces saved map after success.',MUTED,10)
            else:text(9,58,'Remove the saved offline map?')
            for i,label in enumerate(('Continue','Cancel')):
                x=8+i*155;d.rounded_rectangle((x,113,x+147,139),4,fill=SELECT if i==self.choice else PANEL);text(x+25,120,label)
        elif m.state=='downloading':
            text(9,54,'Downloading map data…');text(9,77,f'{m.received/1048576:.2f} MiB / 16 MiB limit',MUTED,11)
            text(9,102,'Large areas can take a minute.',MUTED,10);text(9,124,'Enter cancels · Esc returns.',MUTED,10)
        else:
            centre,source=u.map_ui.centre()
            text(9,44,f'{centre[0]:.3f}, {centre[1]:.3f} · {source}' if centre else 'Set GPS / manual centre first',MUTED,9)
            entries=[f'Download {r} km radius' for r in RADII]+['Source: '+SOURCES.get(u.store.get('map_provider','auto'),'Auto'),'Remove saved map']
            start=max(0,self.selected-4)
            for i,label in enumerate(entries[start:start+5],start):
                y=59+(i-start)*17;d.rounded_rectangle((7,y,312,y+16),3,fill=SELECT if i==self.selected else PANEL);text(13,y+2,label,ACCENT if i==self.selected else TEXT,9)
            status=self.error or m.message or (f"Saved: {info['saved']['radius_km']} km · {info['saved']['bytes']/1048576:.1f} MiB" if info['saved'] else 'No map saved · 16 MiB download limit')
            text(9,146,status,MUTED,8)
        text(8,159,'© OSM · ODbL   F/X select   Enter   Esc back',MUTED,8);return img
