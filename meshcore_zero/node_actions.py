"""Explicit node diagnostics and local sharing through the existing MeshCore engine."""
import asyncio
import io
import json
import re
import secrets
import time


def path_hops(length,raw):
    """Decode the packet path's 1/2/3-byte length encoding, not TRACE flags."""
    if type(length) is not int or length<0:raise ValueError('No learned route. Run Ping first.')
    size=(length>>6)+1;count=length&63
    if size not in (1,2,3) or count*size>64 or len(raw)!=count*size:raise ValueError('Invalid learned route. Reset path and run Ping.')
    return [raw[i:i+size] for i in range(0,len(raw),size)],size


def trace_route(contact):
    hops,size=path_hops(contact.out_path_len,bytes(contact.out_path))
    # TRACE's own hash-width encoding is 1 << flags, unlike packet paths.
    # Match the official CLI's two-byte trace of a three-byte learned route.
    width=min(size,2);hops=[h[:width] for h in hops]
    relay=contact.adv_type in (2,3)
    route=hops+([bytes(contact.public_key)[:width]] if relay else [])+list(reversed(hops))
    if not route:raise ValueError('Direct chat node: no relay route to trace. Use Ping.')
    if len(route)>63:raise ValueError('Route is too long for a round-trip trace')
    return b''.join(route),width,relay


def share_contact(store,key):
    if not isinstance(key,str) or not re.fullmatch('[0-9a-fA-F]{64}',key):raise ValueError('Invalid node key')
    row=store.db.execute('SELECT data FROM nodes WHERE lower(key)=?',(key.lower(),)).fetchone()
    if not row:raise ValueError('Node not found')
    node=json.loads(row[0]);result={'key':key.lower(),'name':node.get('name') or key[:8],'url':None}
    raw=node.get('last_advert_packet')
    try:
        from openhop_core.protocol import Packet
        packet=Packet();raw=bytes.fromhex(raw) if isinstance(raw,str) else bytes(raw or b'')
        if not 100<=len(raw)<=255 or not packet.read_from(raw) or packet.get_payload_type()!=4 or bytes(packet.payload[:32]).hex()!=key.lower():return result
    except (ValueError,TypeError):return result
    # Standard signed-advert URI used by the official MeshCore JS client.
    result['url']='meshcore://'+raw.hex().upper()
    return result


def qr_image(url):
    import qrcode
    qr=qrcode.QRCode(error_correction=qrcode.constants.ERROR_CORRECT_M,border=4,box_size=3)
    qr.add_data(url);qr.make(fit=True)
    return qr.make_image(fill_color='black',back_color='white').convert('RGB')


def qr_png(url):
    out=io.BytesIO();qr_image(url).save(out,format='PNG');return out.getvalue()


class NodeActions:
    def __init__(self,backend):
        self.backend=backend;self.task=None;self.serial=0;self.result={'state':'idle'}
    def start(self,key,action,*,confirm=False):
        b=self.backend
        if action not in ('ping','trace','reset'):raise ValueError('Unknown node action')
        if not isinstance(key,str) or not re.fullmatch('[0-9a-fA-F]{64}',key):raise ValueError('Invalid node key')
        if not b.engine or not b.engine.is_running:raise ValueError('Radio not ready')
        contact=b.engine.get_contact_by_key(bytes.fromhex(key))
        if not contact:raise ValueError('Node not found in radio contacts')
        if self.task and not self.task.done() or b.send_lock.locked():raise ValueError('Radio busy · try again shortly')
        if action=='reset' and confirm is not True:raise ValueError('Confirm resetting the learned route')
        if action=='trace':trace_route(contact)  # Refuse unusable paths without transmitting.
        self.serial+=1;job=self.serial
        self.result={'state':'busy','key':key.lower(),'action':action,'job':job}
        self.task=asyncio.create_task(self.work(contact,action,job))
        return dict(self.result)
    async def work(self,contact,action,job):
        b=self.backend
        try:
            async with b.send_lock:
                if action=='ping':data=await self.ping(contact)
                elif action=='trace':data=await self.trace(contact)
                else:
                    if not b.engine.reset_path(bytes(contact.public_key)):raise ValueError('Node not found')
                    b.persist_contacts();data={'message':'Path reset · next direct message will use flood discovery'}
            self.result.update(state='done',**data)
        except asyncio.CancelledError:
            self.result.update(state='cancelled',message='Action cancelled');raise
        except asyncio.TimeoutError:self.result.update(state='error',message='No reply · node may be unreachable or not support this request')
        except ValueError as exc:self.result.update(state='error',message=str(exc))
        except Exception:self.result.update(state='error',message='Node action failed · check radio and retry')
    async def ping(self,contact):
        engine=self.backend.engine;key=bytes(contact.public_key);ready=asyncio.Event();answers={};tag=None;started=time.monotonic()
        def received(raw_tag,pub,out_len,out_path,in_len,in_path):
            nonlocal tag
            value=int.from_bytes(raw_tag,'little')
            if bytes(pub)!=key:return
            if tag is not None and value!=tag:return
            if len(answers)>=16:return
            try:
                out,size=path_hops(out_len,bytes(out_path));back,back_size=path_hops(in_len,bytes(in_path))
            except ValueError:return
            answers[value]={'out_path':[h.hex() for h in out],'in_path':[h.hex() for h in back],
                'path_bytes':size,'return_path_bytes':back_size,'rtt_ms':round((time.monotonic()-started)*1000)}
            if value==tag:ready.set()
        engine.on_path_discovery_response(received)
        try:
            sent=await engine.send_path_discovery_req(key)
            if not sent.success:raise ValueError(getattr(self.backend.radio,'airtime_error','') or 'Ping could not be sent')
            tag=sent.expected_ack
            if tag not in answers:await asyncio.wait_for(ready.wait(),min(60,max(12,(sent.timeout_ms or 0)/1000*1.2)))
            self.backend.persist_contacts()
            return dict(answers[tag],message='Ping replied · learned route refreshed')
        finally:
            engine.remove_push_callback('path_discovery_response',received)
            if tag is not None:getattr(engine,'_pending_discovery_tags',set()).discard(tag)
    async def trace(self,contact):
        engine=self.backend.engine;route,width,relay=trace_route(contact)
        tag=secrets.randbits(32);flags=0 if width==1 else 1;ready=asyncio.Event();answer={};started=time.monotonic()
        def received(info):
            if (not isinstance(info,dict) or info.get('tag')!=tag or info.get('auth_code')!=0
                or info.get('flags')!=flags or bytes(info.get('path_hashes',b''))!=route):return
            snrs=bytes(info.get('path_snrs',b''))
            if len(snrs)!=len(route)//width:return
            answer.update(hops=[{'hash':route[i*width:(i+1)*width].hex(),'snr':(s if s<128 else s-256)/4} for i,s in enumerate(snrs)],
                path_bytes=width,rtt_ms=round((time.monotonic()-started)*1000),endpoint_included=relay)
            ready.set()
        engine.on_trace_received(received)
        try:
            sent=await engine.send_trace_path_raw(tag,0,flags,route)
            if not sent.success:raise ValueError(getattr(self.backend.radio,'airtime_error','') or 'Trace could not be sent')
            await asyncio.wait_for(ready.wait(),min(120,max(12,(sent.timeout_ms or 0)/1000*1.2)))
            return dict(answer,message='Round-trip trace replied' if relay else 'Relay route replied · endpoint itself was not traced')
        finally:engine.remove_push_callback('trace_received',received)
    async def close(self):
        if self.task and not self.task.done():
            self.task.cancel();await asyncio.gather(self.task,return_exceptions=True)


def controller(backend):
    if not hasattr(backend,'node_actions'):backend.node_actions=NodeActions(backend)
    return backend.node_actions
