import asyncio
from pathlib import Path
from types import SimpleNamespace
import json
import tempfile
import unittest
from unittest.mock import AsyncMock,patch,Mock
from meshcore_zero.background import BackgroundControl,UNIT,UNIT_FILE,receiver
from meshcore_zero.radio_conflict import ServiceError
from meshcore_zero.store import Store
from meshcore_zero.ui import UI

class BackgroundTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.store=Store(self.tmp.name);self.addCleanup(self.store.db.close)
        self.control=BackgroundControl(self.store,allowed=True)

    async def test_default_off_never_starts_and_missing_unit_is_safe(self):
        with patch('meshcore_zero.background.command',new=AsyncMock(return_value=(0,'LoadState=not-found\n'))) as command:
            await self.control.start();command.assert_not_awaited()
            await self.control.stop();self.assertEqual(command.await_count,1)
        self.assertFalse(self.control.enabled)

    async def test_enable_validates_unit_before_saving_and_failed_stop_preserves_setting(self):
        with patch('meshcore_zero.background.command',new=AsyncMock(side_effect=[(0,''),(0,''),(0,'LoadState=loaded\n')])):
            await self.control.set_enabled(True)
        self.assertTrue(self.control.enabled)
        with patch('meshcore_zero.background.command',new=AsyncMock(return_value=(1,''))):
            with self.assertRaises(ServiceError):await self.control.set_enabled(False)
        self.assertTrue(self.control.enabled)
        with patch('meshcore_zero.background.command',new=AsyncMock(side_effect=[(0,'LoadState=loaded\n'),(0,''),(0,'ActiveState=inactive\nMainPID=0\n')])) as command:
            await self.control.set_enabled(False)
            self.assertEqual(command.call_args_list[1].args[2:4],('stop',UNIT))
        self.assertFalse(self.control.enabled)

    async def test_stop_requires_confirmed_release_and_start_reports_failure(self):
        self.store.set('background_receiver','on')
        with patch('meshcore_zero.background.command',new=AsyncMock(side_effect=[(0,'LoadState=loaded\n'),(0,''),(0,'ActiveState=active\nMainPID=123\n')])):
            with self.assertRaises(ServiceError):await self.control.stop()
        replies=[(0,''),(0,''),(0,'LoadState=loaded\n'),(1,'')]
        with patch('meshcore_zero.background.command',new=AsyncMock(side_effect=replies)):
            with self.assertRaisesRegex(ServiceError,'Background receiver failed'):await self.control.start()

    async def test_warning_defaults_to_cancel_and_enable_requires_explicit_choice(self):
        ui=UI(self.store);ui.settings_ui.focus('background');await ui.key('enter')
        self.assertEqual(ui.screen,'background');self.assertEqual(ui.background_ui.choice,0)
        with patch.object(ui.background,'set_enabled',new=AsyncMock()) as change:
            ui.render();await ui.key('enter');change.assert_not_awaited()
        ui.background_ui.open();ui.background.prepare=AsyncMock()
        await ui.key('right');await ui.key('enter')
        await asyncio.gather(*list(ui.tasks));self.assertTrue(ui.background.enabled)
        self.assertEqual(ui.screen,'settings')

    async def test_receiver_off_or_meshzero_conflict_never_opens_radio(self):
        with patch('meshcore_zero.background.data_directory',return_value=Path(self.tmp.name)),patch('meshcore_zero.radio.Backend') as backend:
            backend.return_value.close=AsyncMock()
            await receiver();backend.return_value.start.assert_not_called()
            self.store.set('background_receiver','on')
            with patch('meshcore_zero.background.is_running',new=AsyncMock(return_value=True)):
                with self.assertRaises(ServiceError):await receiver()
            backend.return_value.start.assert_not_called()

    async def test_receiver_persists_messages_and_releases_radio_when_cancelled(self):
        self.store.join('#testing');self.store.set('background_receiver','on')
        started=asyncio.Event()
        class FakeBackend:
            def __init__(inner,store,**kwargs):inner.store=store;inner.engine=None;inner.closed=False;self.backend=inner
            async def start(inner):
                inner.engine=SimpleNamespace(is_running=True);inner.signal=Mock();inner.store.add('#testing','Example','background receive',unread=True);started.set()
            async def close(inner):inner.closed=True
        with patch('meshcore_zero.radio.Backend',FakeBackend),patch('meshcore_zero.background.is_running',new=AsyncMock(return_value=False)),patch.dict('os.environ',{'NOTIFY_SOCKET':''}):
            task=asyncio.create_task(receiver(self.tmp.name));await started.wait()
            task.cancel()
            with self.assertRaises(asyncio.CancelledError):await task
        self.assertTrue(self.backend.closed)
        self.assertEqual(self.store.history('#testing')[-1]['text'],'background receive')
        self.assertGreater(next(c for c in self.store.chats() if c['id']=='#testing')['unread'],0)

    def test_service_preferences_do_not_interrupt_foreground_sends(self):
        mid=self.store.add('public','Example','pending',status='sending')
        other=Store(self.tmp.name,recover_pending=False)
        other.db.close()
        self.assertEqual(self.store.db.execute('SELECT status FROM messages WHERE id=?',(mid,)).fetchone()[0],'sending')

    async def test_enabled_start_registers_private_unit_after_upgrade(self):
        self.store.set('background_receiver','on')
        replies=[(0,''),(0,''),(0,'LoadState=loaded\n'),(0,'')]
        with patch('meshcore_zero.background.command',new=AsyncMock(side_effect=replies)) as command:
            await self.control.start()
            self.assertEqual(command.call_args_list[0].args,('/usr/bin/systemctl','--user','link',str(UNIT_FILE)))
            self.assertEqual(command.call_args_list[-1].args,('/usr/bin/systemctl','--user','--no-block','start',UNIT))

    async def test_removed_unit_with_live_process_is_stopped_before_handoff(self):
        replies=[(0,'LoadState=not-found\nActiveState=active\nMainPID=123\n'),(0,''),(0,'ActiveState=inactive\nMainPID=0\n')]
        with patch('meshcore_zero.background.command',new=AsyncMock(side_effect=replies)) as command:
            await self.control.stop()
            self.assertEqual(command.call_args_list[1].args[2:4],('stop',UNIT))

    async def test_failed_worker_is_reported_on_foreground_handoff(self):
        self.store.set('background_receiver','on')
        replies=[(0,'LoadState=loaded\nActiveState=failed\nMainPID=0\n'),(0,''),(0,'ActiveState=inactive\nMainPID=0\n')]
        with patch('meshcore_zero.background.command',new=AsyncMock(side_effect=replies)):
            await self.control.stop()
        self.assertIn('Receiver failed',self.store.get('background_error'))

    async def test_background_serves_authenticated_web_and_releases_listener_on_exit(self):
        from meshcore_zero.web import WebControl,WebServer
        from meshcore_zero.web_auth import COOKIE
        self.store.set('background_receiver','on')
        self.store.set('web_enabled','on');self.store.set('web_access','wifi')
        self.store.add('public','Example','stored message')
        ready=asyncio.Event();controls=[]
        class FakeBackend:
            def __init__(inner,store,**kwargs):
                inner.engine=None;inner.region='US';inner.state='Radio';inner.error=''
                inner.send_lock=asyncio.Lock();inner.signal=Mock()
                inner.closed=False;self.backend=inner
            async def start(inner):inner.engine=SimpleNamespace(is_running=True,prefs=SimpleNamespace(node_name='Example'))
            async def close(inner):inner.closed=True
            def update_location_policy(inner):pass
        apply=WebControl.apply
        async def start_web(control):
            with patch('meshcore_zero.web.web_port',return_value=0):await apply(control)
            controls.append(control);ready.set()
        async def request(port,path,token=''):
            reader,writer=await asyncio.open_connection('127.0.0.1',port)
            writer.write(f'GET {path} HTTP/1.1\r\nHost: localhost:{port}\r\nCookie: {COOKIE}={token}\r\n\r\n'.encode());await writer.drain()
            response=await reader.read();writer.close();await writer.wait_closed()
            return response
        with patch('meshcore_zero.radio.Backend',FakeBackend),patch('meshcore_zero.background.is_running',new=AsyncMock(return_value=False)),patch.object(WebControl,'apply',start_web),patch.dict('os.environ',{'NOTIFY_SOCKET':''}):
            task=asyncio.create_task(receiver(self.tmp.name))
            try:
                await asyncio.wait_for(ready.wait(),3)
                control=controls[0];port=control.server.port
                self.assertIn(b'401 Unauthorized',await request(port,'/api/state'))
                control.auth.start();token=control.auth.pair(control.auth.code)
                response=await request(port,'/api/state?chat=public',token)
                self.assertIn(b'200 OK',response);self.assertIn(b'stored message',response)
            finally:
                task.cancel()
                with self.assertRaises(asyncio.CancelledError):await task
            self.assertTrue(self.backend.closed);self.assertIsNone(control.server)
            with self.assertRaises(OSError):await asyncio.open_connection('127.0.0.1',port)
            # Paired credentials survive a new foreground/background controller.
            self.assertTrue(WebControl(UI(self.store)).auth.valid(token))
