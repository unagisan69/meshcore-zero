import asyncio
import json
import subprocess
from pathlib import Path
from types import SimpleNamespace
import test_web
from test_node_actions import Engine,contact,KEY

class WebNodeTests(test_web.WebTests):
    async def test_reset_confirmation_result_and_missing_advert(self):
        self.backend.engine=Engine(contact());self.backend.persist_contacts=lambda:None
        node=dict(public_key=KEY.hex(),name='Fixture',adv_type=2)
        with self.store.db:self.store.db.execute('INSERT INTO nodes VALUES(?,?)',(KEY.hex(),json.dumps(node)))
        self.assertEqual((await self.post('/api/node-action',{'key':KEY.hex(),'action':'reset'}))[0],400)
        status,data=await self.post('/api/node-action',{'key':KEY.hex(),'action':'reset','confirm':True});self.assertEqual(status,202)
        await self.backend.node_actions.task
        status,_,raw=await self.call('GET','/api/node-action');self.assertEqual(json.loads(raw)['state'],'done')
        status,_,raw=await self.call('GET','/api/node-share?key='+KEY.hex());self.assertIsNone(json.loads(raw)['url'])
        self.assertEqual((await self.call('GET','/api/node-share.png?key='+KEY.hex()))[0],400)
    def test_web_share_survives_delayed_results(self):
        root=Path(__file__).resolve().parents[1]
        run=subprocess.run(['node',str(root/'tests/node_actions_dom.js'),str(root/'meshcore_zero/web_static/node-actions.js')],capture_output=True,text=True)
        self.assertEqual(run.returncode,0,run.stderr)
for name in dir(test_web.WebTests):
    if name.startswith('test_') and name not in WebNodeTests.__dict__:setattr(WebNodeTests,name,None)
