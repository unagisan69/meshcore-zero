"""On-device editor for custom radio profiles. Saving never retunes the running radio."""
from PIL import Image,ImageDraw
from . import custom_profiles as cp

FIELDS=(('title','Name'),('frequency','Frequency'),('bandwidth','Bandwidth'),('spreading_factor','Spreading factor'),
        ('coding_rate','Coding rate'),('path_bytes','Path hash'),('save','Save profile'),('delete','Delete profile'))
CYCLES={'bandwidth':(15625,31250,62500,125000,250000,500000),'spreading_factor':tuple(range(5,13)),
        'coding_rate':(5,6,7,8),'path_bytes':(1,2,3)}
TEXT_LIMITS={'title':cp.TITLE_BYTES,'frequency':11}


class CustomProfileUI:
    def __init__(self,ui):
        self.ui=ui;self.profile_id=None;self.values={};self.selected=0;self.state='menu';self.input='';self.confirm_delete=False

    def open(self,source=None,*,edit=False):
        """Start from a highlighted preset (new) or a custom profile (edit)."""
        radio=dict(source['radio']) if source else dict(frequency=910525000,bandwidth=62500,spreading_factor=7,coding_rate=5)
        path=1
        # New copies and edits both start from the values shown for the source, overrides included.
        if source:radio['coding_rate'],path=cp.effective(self.ui.store,source)
        self.profile_id=source['id'] if source and edit else None
        self.values=dict(title=source['title'] if self.profile_id else '',frequency=f"{radio['frequency']/1e6:.6f}".rstrip('0').rstrip('.'),
            bandwidth=radio['bandwidth'],spreading_factor=radio['spreading_factor'],coding_rate=radio['coding_rate'],path_bytes=path)
        self.selected=0;self.state='edit' if not self.profile_id else 'menu';self.input=self.values['title'];self.confirm_delete=False
        self.ui.screen='custom_profile'

    def fields(self):return FIELDS if self.profile_id else FIELDS[:-1]
    def render_key(self):return self.profile_id,tuple(sorted(self.values.items())),self.selected,self.state,self.input,self.confirm_delete

    def close(self,focus=None):
        u=self.ui;u.screen='regions';u.region_catalog=None;keys=list(u.region_choices())
        focus=focus or self.profile_id
        u.selected=keys.index(focus) if focus in keys else 0
        self.profile_id=None;self.state='menu';self.input=''

    def entry(self):
        v=self.values
        return cp.build(v['title'],v['frequency'],v['bandwidth'],v['spreading_factor'],v['coding_rate'],v['path_bytes'],key=self.profile_id)

    def saved(self,entry):
        active=self.ui.store.get('region','US')==entry['id']
        self.ui.notice('Custom profile saved'+(' · restart to apply' if active else ' · Enter to select'))
        self.close(entry['id'])

    async def key_input(self,key):
        name=self.fields()[self.selected][0]
        if key=='escape':self.state='menu';self.input=''
        elif key=='backspace':self.input=self.input[:-1]
        elif key=='enter':
            value=self.input.strip()
            if name=='frequency':
                try:cp.parse_frequency(value)
                except ValueError as exc:self.ui.notice(str(exc));return
            self.values[name]=value;self.state='menu';self.input=''
        elif len(key)==1 and key.isprintable():
            if name=='frequency' and key not in '0123456789.':return
            if len((self.input+key).encode())<=TEXT_LIMITS[name]:self.input+=key

    async def key(self,key):
        u=self.ui
        if self.state=='edit':return await self.key_input(key)
        fields=self.fields();name=fields[self.selected][0]
        if key=='tab':self.profile_id=None;u.region_catalog=None;u.switch_tab(0);return
        if key=='escape':self.close();return
        if key in ('up','down'):
            self.selected=max(0,min(len(fields)-1,self.selected+(1 if key=='down' else -1)));self.confirm_delete=False
        elif name in CYCLES and key in ('enter','left','right'):
            choices=CYCLES[name];index=choices.index(self.values[name]) if self.values[name] in choices else 0
            self.values[name]=choices[(index+(-1 if key=='left' else 1))%len(choices)]
        elif key!='enter':return
        elif name in TEXT_LIMITS:self.state='edit';self.input=str(self.values[name])
        elif name=='save':
            try:entry=self.entry();cp.save(u.store,entry)
            except ValueError as exc:
                if str(exc)=='Experimental frequency requires confirmation':
                    from copy import deepcopy
                    u.experimental_entry=deepcopy(entry);u.experimental_choice=0;u.experimental_custom=True
                else:u.notice(str(exc))
                return
            self.saved(entry)
        elif name=='delete':
            if not self.confirm_delete:self.confirm_delete=True;return
            try:cp.delete(u.store,self.profile_id)
            except ValueError as exc:u.notice(str(exc));self.confirm_delete=False;return
            u.notice('Custom profile deleted');self.profile_id=None;self.close()

    def label(self,name,label):
        v=self.values.get(name)
        if name=='title':return label+': '+(v or '—')
        if name=='frequency':return f'{label}: {v} MHz'
        if name=='bandwidth':return f'{label}: {v/1000:g} kHz'
        if name=='spreading_factor':return f'{label}: SF{v}'
        if name=='coding_rate':return f'{label}: 4/{v}'
        if name=='path_bytes':return f'{label}: {v} '+('byte' if v==1 else 'bytes')
        if name=='delete' and self.confirm_delete:return 'Press Enter again to delete'
        return label

    def detail(self):
        v=self.values
        try:entry=cp.build('Preview',v['frequency'],v['bandwidth'],v['spreading_factor'],v['coding_rate'],v['path_bytes'],key=self.profile_id)
        except ValueError:return 'Outside 868–928 MHz'
        from .preset_catalog import experimental
        return f"TX {entry['radio']['tx_power']} dBm"+(' · experimental' if experimental(entry) else '')

    def draw(self):
        from .ui import BG,TEXT,MUTED,SELECT,PANEL,ACCENT
        u=self.ui;img=Image.new('RGB',(320,170),BG);d=ImageDraw.Draw(img);u.draw_tabs(img)
        u.text.draw(img,(10,24),'Edit custom profile' if self.profile_id else 'New custom profile',TEXT,12,True,170)
        u.text.draw(img,(182,27),self.detail(),MUTED,8,width=130)
        fields=self.fields();self.selected=max(0,min(len(fields)-1,self.selected));start=max(0,self.selected-4)
        for i,(name,label) in enumerate(fields[start:start+5],start):
            y=44+(i-start)*21;selected=i==self.selected
            d.rounded_rectangle((6,y,313,y+19),3,fill=SELECT if selected else PANEL)
            text=label+': '+self.input+'|' if selected and self.state=='edit' else self.label(name,label)
            color=ACCENT if selected else TEXT
            u.text.draw(img,(12,y+3),text,color,10,selected,294)
        if len(fields)>5:
            d.rectangle((316,44,318,147),fill=PANEL)
            height=round(104*5/len(fields));top=44+round((104-height)*start/(len(fields)-5))
            d.rectangle((316,top,318,top+height-1),fill=MUTED)
        hint=('Enter done   Backspace edit   Esc cancel' if self.state=='edit'
              else '↑↓ select   Enter / Z C change   Esc cancel')
        u.text.draw(img,(8,157),hint,MUTED,8,width=304);u.draw_notice(img);return img
