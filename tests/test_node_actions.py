import asyncio
import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'vendor'))
from openhop_core import LocalIdentity
from openhop_core.protocol.packet_builder import PacketBuilder
from meshcore_zero.node_actions import NodeActions,path_hops,trace_route,share_contact,qr_png
from meshcore_zero.store import Store
from meshcore_zero.ui import UI

KEY=bytes.fromhex('ab'*32)
def contact(kind=2,length=0,path=b''):
    return SimpleNamespace(public_key=KEY,adv_type=kind,out_path_len=length,out_path=path)
class Engine:
    is_running=True
    def __init__(self,c):self.c=c;self.callbacks={};self._pending_discovery_tags=set();self.calls=[]
    def get_contact_by_key(self,k):return self.c if k==KEY else None
    def on_path_discovery_response(self,cb):self.callbacks['path_discovery_response']=cb
    def on_trace_received(self,cb):self.callbacks['trace_received']=cb
    def remove_push_callback(self,event,cb):self.callbacks.pop(event)
    def reset_path(self,key):self.calls.append(('reset',key));self.c.out_path_len=-1;self.c.out_path=b'';return True
class NodeTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.engine=Engine(contact());self.persisted=0
        def persist():self.persisted+=1
        self.backend=SimpleNamespace(engine=self.engine,radio=SimpleNamespace(),send_lock=asyncio.Lock(),persist_contacts=persist)
        self.actions=NodeActions(self.backend)
    async def asyncTearDown(self):await self.actions.close()
    async def test_fast_ping_matches_tag_and_key_and_cleans_up(self):
        async def send(key):
            cb=self.engine.callbacks['path_discovery_response'];tag=(42).to_bytes(4,'little')
            cb(tag,b'\xff'*32,0,b'',0,b'')
            cb((41).to_bytes(4,'little'),key,0,b'',0,b'')
            cb(tag,key,65,b'\xaa\xbb',129,b'\xcc\xdd\xee')
            self.engine._pending_discovery_tags.add(42)
            return SimpleNamespace(success=True,expected_ack=42,timeout_ms=100)
        self.engine.send_path_discovery_req=send
        self.actions.start(KEY.hex(),'ping');await self.actions.task
        r=self.actions.result;self.assertEqual(r['state'],'done');self.assertEqual(r['out_path'],['aabb']);self.assertEqual(r['in_path'],['ccddee'])
        self.assertEqual(self.persisted,1);self.assertEqual(self.engine.callbacks,{});self.assertEqual(self.engine._pending_discovery_tags,set())
    async def test_trace_correlates_exact_round_trip_and_signed_snr(self):
        self.engine.c=contact(2,129,bytes.fromhex('112233'))
        async def send(tag,auth,flags,route):
            self.assertEqual(route,bytes.fromhex('1122abab1122'));self.assertEqual(flags,1)
            cb=self.engine.callbacks['trace_received'];info=dict(tag=tag,auth_code=auth,flags=flags,path_hashes=route,path_snrs=bytes([16,248,0]))
            cb(dict(info,tag=tag+1));cb(dict(info,path_hashes=b'wrong'));cb(info)
            return SimpleNamespace(success=True,timeout_ms=100)
        self.engine.send_trace_path_raw=send
        self.actions.start(KEY.hex(),'trace');await self.actions.task
        self.assertEqual(self.actions.result['state'],'done');self.assertEqual([h['snr'] for h in self.actions.result['hops']],[4,-2,0]);self.assertEqual(self.engine.callbacks,{})
    async def test_reset_needs_confirmation_and_is_local(self):
        with self.assertRaisesRegex(ValueError,'Confirm'):self.actions.start(KEY.hex(),'reset')
        self.assertEqual(self.engine.calls,[])
        self.actions.start(KEY.hex(),'reset',confirm=True);await self.actions.task
        self.assertEqual(self.engine.c.out_path_len,-1);self.assertEqual(self.persisted,1);self.assertEqual(self.engine.calls,[('reset',KEY)])
    async def test_busy_cancellation_and_callback_cleanup(self):
        gate=asyncio.Event()
        async def send(key):
            self.engine._pending_discovery_tags.add(42);gate.set();return SimpleNamespace(success=True,expected_ack=42,timeout_ms=100)
        self.engine.send_path_discovery_req=send
        self.actions.start(KEY.hex(),'ping');await gate.wait();await asyncio.sleep(0)
        with self.assertRaisesRegex(ValueError,'busy'):self.actions.start(KEY.hex(),'ping')
        await self.actions.close();self.assertEqual(self.engine.callbacks,{});self.assertFalse(self.backend.send_lock.locked());self.assertEqual(self.engine._pending_discovery_tags,set())
    async def test_failed_send_and_timeout_cleanup(self):
        async def send(key):return SimpleNamespace(success=False)
        self.engine.send_path_discovery_req=send
        self.actions.start(KEY.hex(),'ping');await self.actions.task;self.assertEqual(self.actions.result['state'],'error');self.assertEqual(self.engine.callbacks,{})
        async def okay(key):return SimpleNamespace(success=True,expected_ack=42,timeout_ms=100)
        self.engine.send_path_discovery_req=okay
        async def timeout(awaitable,*args):awaitable.close();raise asyncio.TimeoutError()
        with patch('meshcore_zero.node_actions.asyncio.wait_for',side_effect=timeout):
            self.actions.start(KEY.hex(),'ping');await self.actions.task
        self.assertIn('No reply',self.actions.result['message']);self.assertEqual(self.engine.callbacks,{})
    def test_trace_width_and_endpoint_rules(self):
        for size in (1,2,3):
            path=bytes(range(size*2));c=contact(1,((size-1)<<6)|2,path)
            raw,width,relay=trace_route(c);self.assertEqual(width,min(size,2));self.assertFalse(relay);self.assertEqual(len(raw),4*width)
        with self.assertRaisesRegex(ValueError,'Direct chat'):trace_route(contact(1))
        with self.assertRaisesRegex(ValueError,'Run Ping'):trace_route(contact(2,-1))
        with self.assertRaises(ValueError):path_hops(66,b'a')
        with self.assertRaises(ValueError):trace_route(contact(2,32,b'a'*32))

class ShareTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.store=Store(self.tmp.name);self.addCleanup(self.store.db.close)
        peer=LocalIdentity(bytes(range(32)));packet=PacketBuilder.create_advert(peer,name='Fixture peer');self.raw=packet.write_to();self.key=peer.get_public_key().hex()
        self.node=dict(public_key=self.key,name='Fixture peer',adv_type=2,last_advert_packet=self.raw.hex())
        self.save()
    def save(self):
        with self.store.db:self.store.db.execute('INSERT OR REPLACE INTO nodes VALUES(?,?)',(self.key,json.dumps(self.node)))
    def test_standard_uri_and_decodable_qr_use_original_peer_advert(self):
        import zxingcpp
        from PIL import Image
        import io
        result=share_contact(self.store,self.key);self.assertEqual(bytes.fromhex(result['url'][11:]),self.raw)
        image=Image.open(io.BytesIO(qr_png(result['url'])));self.assertEqual(zxingcpp.read_barcode(image).text,result['url'])
        self.node['last_advert_packet']='';self.save();self.assertIsNone(share_contact(self.store,self.key)['url'])
        other=LocalIdentity(bytes(range(32,64)));self.node['last_advert_packet']=PacketBuilder.create_advert(other,name='Other').write_to().hex();self.save()
        self.assertIsNone(share_contact(self.store,self.key)['url'])
    async def test_native_menu_reset_cancel_and_share_render(self):
        ui=UI(self.store);ui.node_ui.open(self.node)
        self.assertEqual(ui.active_tab(),2);self.assertEqual(ui.render().size,(320,170))
        await ui.key('x');self.assertEqual(ui.node_ui.selected,1)
        await ui.key('f');self.assertEqual(ui.node_ui.selected,0)
        await ui.key('tab');self.assertEqual(ui.screen,'map');ui.node_ui.open(self.node)
        ui.node_ui.selected=3;await ui.key('enter');self.assertEqual(ui.node_ui.state,'confirm');await ui.key('enter');self.assertEqual(ui.node_ui.state,'menu')
        ui.node_ui.selected=4;await ui.key('enter');self.assertEqual(ui.node_ui.state,'share');self.assertEqual(ui.render().size,(320,170))
        import zxingcpp
        self.assertEqual(zxingcpp.read_barcode(ui.render()).text,share_contact(self.store,self.key)['url'])
        await ui.key('escape');await ui.key('escape');self.assertEqual(ui.screen,'nodes')
