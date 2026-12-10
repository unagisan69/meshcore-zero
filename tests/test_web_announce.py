"""Web Announce this node: same backend path as the device, guarded like radio apply. No RF."""
import asyncio
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'vendor'))
try:import test_web
except ImportError:from tests import test_web


class AnnounceTests(test_web.WebTests):
    async def asyncSetUp(self):
        await super().asyncSetUp()
        self.backend.announce=AsyncMock(return_value=True)

    async def test_announce_uses_device_backend_and_reports_success(self):
        status,data=await self.post('/api/settings/announce',{})
        self.assertEqual((status,data),(200,{'sent':True}))
        self.backend.announce.assert_awaited_once_with()
        self.assertEqual(self.server.settings.snapshot()['result'],'Announcement sent')
        self.assertFalse(self.backend.sent)  # Announcing never sends a chat message.
        status,_,_=await self.call('GET','/api/settings/announce')
        self.assertNotEqual(status,200);self.backend.announce.assert_awaited_once()

    async def test_refused_until_radio_ready_and_while_busy(self):
        self.backend.engine=None
        status,data=await self.post('/api/settings/announce',{})
        self.assertEqual(status,400);self.assertIn('Radio not ready',data['error'])
        self.backend.engine=SimpleNamespace(is_running=False)
        self.assertEqual((await self.post('/api/settings/announce',{}))[0],400)
        self.backend.engine=SimpleNamespace(is_running=True)
        await self.backend.send_lock.acquire()
        try:
            status,data=await self.post('/api/settings/announce',{})
            self.assertEqual(status,400);self.assertIn('Radio busy',data['error'])
        finally:self.backend.send_lock.release()
        self.server.settings.restarting=True
        self.assertEqual((await self.post('/api/settings/announce',{}))[0],400)
        self.server.settings.restarting=False
        self.backend.announce.assert_not_awaited()

    async def test_one_announcement_at_a_time(self):
        gate=asyncio.Event()
        async def slow():await gate.wait();return True
        self.backend.announce=AsyncMock(side_effect=slow)
        first=asyncio.create_task(self.post('/api/settings/announce',{}))
        while not self.server.settings.announcing:await asyncio.sleep(0)
        status,data=await self.post('/api/settings/announce',{})
        self.assertEqual(status,400);self.assertIn('Radio busy',data['error'])
        gate.set();self.assertEqual((await first)[0],200)
        self.assertFalse(self.server.settings.announcing);self.assertEqual(self.backend.announce.await_count,1)

    async def test_failures_are_reported_without_internals(self):
        self.backend.announce=AsyncMock(return_value=False)
        status,data=await self.post('/api/settings/announce',{})
        self.assertEqual((status,data['error']),(400,'Announcement failed'))
        self.backend.announce=AsyncMock(side_effect=ValueError('Hourly airtime limit reached'))
        status,data=await self.post('/api/settings/announce',{})
        self.assertEqual((status,data['error']),(400,'Hourly airtime limit reached'))
        self.backend.announce=AsyncMock(side_effect=RuntimeError('/dev/spidev0.1 secret path'))
        with self.assertLogs('meshcore_zero.web_settings','ERROR'):
            status,data=await self.post('/api/settings/announce',{})
        self.assertEqual(status,400);self.assertNotIn('spidev',data['error'])
        self.assertFalse(self.server.settings.announcing)


for name in dir(test_web.WebTests):
    if name.startswith('test_') and name not in AnnounceTests.__dict__:setattr(AnnounceTests,name,None)
