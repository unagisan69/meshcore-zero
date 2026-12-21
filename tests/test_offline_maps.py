import asyncio
import gzip
import json
import math
from pathlib import Path
import subprocess
import shutil
import tempfile
import threading
import time
import unittest
from unittest.mock import patch
from meshcore_zero.offline_maps import OfflineMaps,convert,query,download,MAX_BYTES,service
from meshcore_zero.map_geometry import bounds,contains,mercator
from meshcore_zero.map_ui import position_report,report_age
from meshcore_zero.store import Store
from meshcore_zero.ui import UI

CENTRE=(55.95,-3.19)
def fixture():
 return {'elements':[
  {'type':'way','tags':{'highway':'primary','name':'Main road'},'geometry':[{'lat':55.94,'lon':-3.20},{'lat':55.95,'lon':-3.19},{'lat':55.96,'lon':-3.18}]},
  {'type':'way','tags':{'natural':'water'},'geometry':[{'lat':55.95,'lon':-3.20},{'lat':55.96,'lon':-3.20},{'lat':55.95,'lon':-3.19},{'lat':55.95,'lon':-3.20}]},
  {'type':'way','tags':{'natural':'coastline'},'geometry':[{'lat':55.96,'lon':-3.18},{'lat':55.97,'lon':-3.17}]},
  {'type':'node','tags':{'place':'town','name':'Sample town'},'lat':55.95,'lon':-3.19}]}

class OfflineTests(unittest.IsolatedAsyncioTestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.store=Store(self.tmp.name);self.addCleanup(self.store.db.close)
  self.ui=UI(self.store);self.maps=self.ui.offline_maps
 async def asyncTearDown(self):
  if self.maps.task and not self.maps.task.done():self.maps.task.cancel();await asyncio.gather(self.maps.task,return_exceptions=True)
 def save(self,pack=None):
  self.maps.path.parent.mkdir(exist_ok=True);self.maps.path.write_bytes(gzip.compress(json.dumps(pack or convert(fixture(),CENTRE,5)).encode()));self.maps.stamp=None
 def test_source_selection_only_uses_known_provider_endpoints(self):
  for centre,region in [((40,-75),'na'),((56,-3),'eu'),((35,139),'as'),((-33,151),'oc'),((-23,-46),'sa')]:
   url,resolved=service(centre);self.assertEqual(resolved,region);self.assertTrue(url.startswith('https://ovp.dresel.systems/'))
  with self.assertRaises(ValueError):service(CENTRE,'http://localhost')
  self.assertIn('private.coffee',service(CENTRE,'global')[0])
 def test_corrupt_map_is_ignored_without_repeated_decompression(self):
  self.maps.path.parent.mkdir(exist_ok=True);self.maps.path.write_bytes(b'bad gzip')
  with patch('meshcore_zero.offline_maps.gzip.open',wraps=gzip.open) as reader:
   self.assertIsNone(self.maps.load());self.assertIsNone(self.maps.load());reader.assert_called_once()
 def test_projection_dateline_and_geometry(self):
  x,y=mercator((60,0),(60,.01));self.assertAlmostEqual(x,556.597453966,places=5);self.assertAlmostEqual(y,0)
  x,y=mercator((0,179.9),(0,-179.9));self.assertAlmostEqual(x,22263.89815865,places=4)
  boxes=bounds((0,179.99),5);self.assertEqual(len(boxes),2);self.assertTrue(contains(boxes,(0,-179.99)))
  with self.assertRaises(ValueError):bounds((89,0),5)
  with self.assertRaises(ValueError):mercator((90,0),(90,0))
  pack=convert(fixture(),CENTRE,5);self.assertEqual([f['kind'] for f in pack['features']],['major','water','coastline','place'])
  self.assertTrue(pack['features'][1]['closed']);self.assertIn('coastline',query(boxes));self.assertNotIn('tile.openstreetmap',query(boxes))
 def test_missing_geometry_splits_without_shortcuts(self):
  data=fixture();data['elements'][0]['geometry'].insert(2,{})
  pack=convert(data,CENTRE,5);road=next(f for f in pack['features'] if f['kind']=='major');self.assertEqual(len(road['points']),2)
  with self.assertRaises(ValueError):convert({'remark':'timeout','elements':[]},CENTRE,5)
  with self.assertRaises(ValueError):convert({'elements':[]},CENTRE,5)
 async def test_success_atomic_persistent_save_and_no_network_when_reopened(self):
  before=list(self.store.db.execute('SELECT * FROM chats'))
  with patch('meshcore_zero.offline_maps.download',return_value=convert(fixture(),CENTRE,5)) as request:
   self.ui.map_ui.zoom=12;self.ui.map_ui.saved_centre=False
   self.maps.start(CENTRE,5,True);await self.maps.task
   self.assertTrue(self.ui.map_ui.saved_centre);self.assertIsNone(self.ui.map_ui.zoom)
   self.assertEqual(self.maps.state,'done');self.assertEqual(self.store.get('map_layer'),'street')
   fresh=OfflineMaps(self.ui);self.assertEqual(fresh.load()['centre'],list(CENTRE));fresh.load();self.ui.switch_tab(3);self.ui.render();request.assert_called_once()
  self.assertEqual(list(self.store.db.execute('SELECT * FROM chats')),before);self.assertEqual(self.maps.path.stat().st_mode&0o777,0o600)
  self.assertEqual(len(list(self.maps.path.parent.iterdir())),1)
  self.assertEqual(self.ui.map_ui.centre(),(CENTRE,'Saved map centre'))
 async def test_failures_cancellation_and_disk_limits_keep_previous_map(self):
  self.save();old=self.maps.path.read_bytes()
  with patch('meshcore_zero.offline_maps.download',side_effect=OSError('network')):
   self.maps.start(CENTRE,5,True);await self.maps.task
  self.assertEqual(self.maps.state,'error');self.assertEqual(self.maps.path.read_bytes(),old)
  self.maps.last_attempt=float('-inf');gate=threading.Event();started=threading.Event()
  def blocked(*args):started.set();gate.wait(2);return convert(fixture(),CENTRE,5)
  with patch('meshcore_zero.offline_maps.download',side_effect=blocked):
   self.maps.start(CENTRE,5,True)
   while not started.is_set():await asyncio.sleep(.001)
   self.maps.task.cancel();await asyncio.gather(self.maps.task,return_exceptions=True);gate.set()
  self.assertEqual(self.maps.state,'cancelled');self.assertEqual(self.maps.path.read_bytes(),old)
  self.maps.last_attempt=float('-inf')
  with patch('meshcore_zero.offline_maps.shutil.disk_usage') as usage:
   usage.return_value.free=1
   with self.assertRaisesRegex(ValueError,'32 MiB'):self.maps.start(CENTRE,5,True)
 def test_validation_confirmation_cooldown_and_removal(self):
  for centre,radius in [(None,5),([float('nan'),0],5),(CENTRE,True),(CENTRE,1000)]:
   with self.assertRaises(ValueError):self.maps.start(centre,radius,True)
  with self.assertRaisesRegex(ValueError,'Confirm'):self.maps.start(CENTRE,5)
  self.save();self.maps.load()
  with self.assertRaises(ValueError):self.maps.remove()
  self.maps.remove(True);self.assertIsNone(self.maps.load());self.assertEqual(self.store.get('map_layer'),'radar')
  self.maps.last_attempt=time.monotonic()
  with self.assertRaisesRegex(ValueError,'minute'):self.maps.start(CENTRE,5,True)
 def test_download_limit_is_enforced_before_parsing_and_no_retry(self):
  class Response:
   url='https://overpass-api.de/api/interpreter'
   def __enter__(self):return self
   def __exit__(self,*args):pass
   def read(self,n):return b'x'*65536
  with patch('meshcore_zero.offline_maps.urlopen',return_value=Response()) as request:
   with self.assertRaisesRegex(ValueError,'16 MiB'):download(CENTRE,5,lambda n:None,threading.Event())
   request.assert_called_once()
 async def test_native_controls_and_centre_are_not_silently_changed(self):
  self.store.set('map_position','55.950000,-3.190000');self.ui.switch_tab(3);await self.ui.key('d');self.assertEqual(self.ui.screen,'offline_maps')
  await self.ui.key('x');self.assertEqual(self.ui.offline_map_ui.selected,2)
  await self.ui.key('enter');await self.ui.key('enter');self.assertIsNone(self.maps.task) # Cancel default.
  self.save();self.store.set('map_layer','street');self.ui.screen='map';self.ui.render()
  await self.ui.key('v');self.assertEqual(self.store.get('map_layer'),'radar');self.assertEqual(self.store.get('map_position'),'55.950000,-3.190000')
  await self.ui.activate_setting('offline_maps');self.assertEqual(self.ui.screen,'offline_maps');self.ui.render()
  self.ui.screen='map';self.ui.map_ui.saved_centre=True
  await self.ui.key('m');self.ui.map_ui.input='56,-4';await self.ui.key('enter')
  self.assertEqual(self.ui.map_ui.centre(),((56,-4),'Manual'))
  self.assertFalse(self.ui.map_ui.saved_centre)
 @unittest.skipUnless(shutil.which("node"),"Node.js is only needed for the browser geometry test")
 def test_web_projection_matches_native_and_handles_dateline(self):
  root=Path(__file__).resolve().parents[1];p=subprocess.run(['node',str(root/'tests/map_geometry_dom.js'),str(root/'meshcore_zero/web_static/map.js')],capture_output=True,text=True)
  self.assertEqual(p.returncode,0,p.stderr)

class PositionAccuracy(unittest.TestCase):
 def test_positions_and_report_age_come_from_same_advert(self):
  import sys
  sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'vendor'))
  from openhop_core import LocalIdentity
  from openhop_core.protocol.packet_builder import PacketBuilder
  peer=LocalIdentity(bytes(range(32)))
  with patch('openhop_core.protocol.packet_builder.time.time',return_value=1000000000):
   packet=PacketBuilder.create_advert(peer,name='Fixture',lat=55.96,lon=-3.18)
  node={'public_key':peer.get_public_key().hex(),'gps_lat':1,'gps_lon':2,'last_advert_packet':packet.write_to().hex(),'map_position_at':2000000000,'map_heard_at':2000000000}
  point,stamp,source=position_report(node);self.assertEqual(point,(55.96,-3.18));self.assertEqual(stamp,1000000000)
  self.assertEqual(report_age(stamp,1000090000),90000);self.assertIsNone(report_age(stamp,999999000))
  node['public_key']='ab'*32;self.assertIsNone(position_report(node)[0])
