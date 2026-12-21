import json
from unittest.mock import patch
import test_web
from test_offline_maps import fixture,CENTRE
from meshcore_zero.offline_maps import convert
from meshcore_zero.ui import UI

class OfflineAPI(test_web.WebTests):
 async def asyncSetUp(self):
  await super().asyncSetUp()
  self.ui=UI(self.store);self.ui.backend=self.backend;self.backend.engine.get_public_key=lambda:b'\xff'*32;self.server.ui=self.ui
 async def asyncTearDown(self):
  for task in list(self.ui.tasks):task.cancel()
  await super().asyncTearDown()
 async def test_download_confirmation_local_reuse_and_removal(self):
  body={'centre':list(CENTRE),'radius':5}
  self.assertEqual((await self.post('/api/map/offline',body))[0],400)
  with patch('meshcore_zero.offline_maps.download',return_value=convert(fixture(),CENTRE,5)) as request:
   status,data=await self.post('/api/map/offline',dict(body,confirm=True));self.assertEqual(status,202);await self.ui.offline_maps.task
   status,_,raw=await self.call('GET','/api/map/streets');self.assertEqual(status,200);self.assertTrue(json.loads(raw)['features'])
   status,_,raw=await self.call('GET','/api/map?mode=saved');data=json.loads(raw);self.assertFalse(data['centre_is_position']);self.assertEqual(data['centre'],list(CENTRE));request.assert_called_once()
  self.assertEqual((await self.post('/api/map/layer',{'layer':'street'}))[0],200)
  self.assertEqual((await self.post('/api/map/layer',{'layer':'bad'}))[0],400)
  self.assertEqual((await self.post('/api/map/offline/delete',{}))[0],400)
  self.assertEqual((await self.post('/api/map/offline/delete',{'confirm':True}))[0],200)
  self.assertEqual(self.store.get('map_layer'),'radar')
for name in dir(test_web.WebTests):
 if name.startswith('test_') and name not in OfflineAPI.__dict__:setattr(OfflineAPI,name,None)
