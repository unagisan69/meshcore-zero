"""Small-screen node action menu; diagnostics are explicit, cancellable jobs."""
from PIL import Image,ImageDraw
from .node_actions import controller,share_contact,qr_image

class NodeUI:
    def __init__(self,ui):self.ui=ui;self.node=None;self.selected=0;self.state='menu';self.choice=0;self.offset=0;self.job=None;self.share=None;self.qr=None;self.error=''
    def open(self,node):
        self.node=dict(node);self.selected=0;self.state='menu';self.choice=0;self.offset=0;self.job=None;self.error='';self.share=self.qr=None;self.ui.screen='node_actions'
    def entries(self):
        primary=[('chat','Open chat')] if self.node.get('adv_type')==1 else [('status','Request status')] if self.node.get('adv_type')==2 else []
        return primary+[('ping','Ping'),('trace','Trace route'),('reset','Reset path'),('share','Share contact')]
    def result(self):
        b=self.ui.backend
        data=getattr(getattr(b,'node_actions',None),'result',{})
        return data if data.get('job')==self.job else {}
    def revision(self):return self.node['public_key'] if self.node else None,self.state,self.selected,self.choice,self.offset,self.error,repr(self.result())
    def start(self,action):
        try:self.job=controller(self.ui.backend).start(self.node['public_key'],action,confirm=action=='reset')['job'];self.state='result';self.offset=0;self.error=''
        except (ValueError,AttributeError) as exc:self.error=str(exc) if isinstance(exc,ValueError) else 'Radio not ready';self.state='result'
    async def key(self,key):
        u=self.ui
        if key=='tab':u.switch_tab(0);return
        if self.state=='confirm':
            if key=='escape' or key=='enter' and self.choice==0:self.state='menu';return
            if key in ('up','down','left','right'):self.choice=1-self.choice
            elif key=='enter':self.start('reset')
            return
        if self.state in ('result','share'):
            if key in ('enter','escape'):self.state='menu';self.error='';return
            if self.state=='result' and key in ('up','down'):self.offset=max(0,self.offset+(1 if key=='down' else -1))
            return
        if key=='escape':u.screen='nodes';return
        entries=self.entries()
        if key in ('up','down'):self.selected=max(0,min(len(entries)-1,self.selected+(1 if key=='down' else -1)))
        elif key=='enter':
            action=entries[self.selected][0]
            if action=='chat':
                cid=u.store.dm(self.node['public_key'],self.node.get('name','Node'));u.open_chat(next(c for c in u.store.chats() if c['id']==cid))
            elif action=='status':
                u.repeater=self.node;u.screen='repeater';u.repeater_state='confirm';u.repeater_choice=0;u.repeater_password='';u.repeater_stats={};u.repeater_clock=None;u.repeater_error=''
            elif action=='reset':self.state='confirm';self.choice=0
            elif action=='share':
                try:
                    self.share=share_contact(u.store,self.node['public_key']);self.qr=qr_image(self.share['url']) if self.share['url'] else None;self.state='share'
                except ValueError as exc:self.state='result';self.error=str(exc)
            else:self.start(action)
    def lines(self):
        data=self.result()
        if self.error:return [self.error]
        if data.get('state')=='busy':return ['Waiting for reply…','Esc returns; action continues.']
        lines=[data.get('message','No result')]
        if 'rtt_ms' in data:lines.append(f"Reply in {data['rtt_ms']/1000:.2f}s · {data.get('path_bytes',1)}B hashes")
        if 'out_path' in data:lines+=['Out: '+(', '.join(data['out_path']) or 'Direct'),'Back: '+(', '.join(data['in_path']) or 'Direct')]
        for i,hop in enumerate(data.get('hops',[])):lines.append(f"{i+1}. {hop['hash']} · SNR {hop['snr']:g} dB")
        return lines
    def draw(self):
        from .ui import BG,TEXT,MUTED,PANEL,SELECT,ACCENT
        u=self.ui;img=Image.new('RGB',(320,170),BG);d=ImageDraw.Draw(img)
        def text(x,y,s,color=TEXT,size=11,width=300):u.text.draw(img,(x,y),s,color,size,width=width)
        if self.state=='share':
            if self.qr:
                # Full-height modal leaves room for an integer-scaled, sharp QR.
                units=self.qr.width//3;scale=max(1,160//units);side=units*scale
                img.paste(self.qr.resize((side,side),Image.Resampling.NEAREST),(3,(170-side)//2))
                x=170;width=145
                text(x,16,'Share contact',ACCENT,12,width);text(x,40,self.node.get('name','Node'),size=10,width=width)
                for i in range(4):text(x,63+i*15,self.node['public_key'][i*16:(i+1)*16],MUTED,8,width)
                text(x,133,'Signed public advert',MUTED,8,width);text(x,153,'Enter / Esc back',MUTED,9,width)
            else:
                text(10,25,'Share contact',ACCENT,13)
                for i in range(4):text(10,50+i*17,self.node['public_key'][i*16:(i+1)*16],size=11)
                text(10,124,'No signed advert yet · key only',MUTED,10);text(10,151,'Enter / Esc back',MUTED,9)
            return img
        u.draw_tabs(img);text(10,25,self.node.get('name','Node'),ACCENT,12)
        if self.state=='confirm':
            text(10,51,'Reset this node’s learned route?');text(10,71,'Next DM will rediscover by flood.',MUTED,10)
            for i,label in enumerate(('Cancel','Reset')):
                x=8+i*156;d.rounded_rectangle((x,105,x+148,134),4,fill=SELECT if i==self.choice else PANEL);text(x+34,112,label)
        elif self.state=='result':
            lines=self.lines();self.offset=min(self.offset,max(0,len(lines)-5))
            for i,line in enumerate(lines[self.offset:self.offset+5]):text(10,48+i*19,line,size=9)
        else:
            for i,(_,label) in enumerate(self.entries()):
                y=45+i*21;d.rounded_rectangle((6,y,313,y+19),3,fill=SELECT if i==self.selected else PANEL);text(13,y+3,label)
        text(8,157,'F/X scroll · Enter select · Esc back',MUTED,9);return img
