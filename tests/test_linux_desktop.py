"""Linux hosting and board isolation; no physical radio operations."""
import asyncio
import json
import tempfile
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock,patch,Mock
from meshcore_zero.platforms import CARDPUTER,AIO_V2,check_aio_available
from meshcore_zero.desktop import DesktopWeb,browser_command,data_directory
from meshcore_zero.store import Store
from meshcore_zero.ui import UI

class LinuxTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.store=Store(self.tmp.name);self.addCleanup(self.store.db.close)
        self.ui=UI(self.store)
        self.ui.backend=SimpleNamespace(engine=None,send_lock=asyncio.Lock(),region='US',state='Offline',error='')
    def test_explicit_board_wiring_is_independent(self):
        self.assertEqual((AIO_V2.options()['bus_id'],AIO_V2.options()['cs_id'],AIO_V2.options()['reset_pin'],AIO_V2.options()['busy_pin'],AIO_V2.options()['irq_pin']),(1,0,25,24,26))
        self.assertEqual(CARDPUTER.options()['cs_id'],1)
        self.assertEqual(CARDPUTER.options()['dio3_tcxo_voltage'],3.0)
        self.assertEqual(AIO_V2.options()['dio3_tcxo_voltage'],1.8)
    def test_desktop_browser_keeps_sandbox_and_separate_profile(self):
        with patch('meshcore_zero.desktop.shutil.which',return_value='/usr/bin/chromium'):
            cmd=browser_command('http://127.0.0.1:1234',Path(self.tmp.name))
        self.assertNotIn('--no-sandbox',cmd)
        self.assertIn('--start-maximized',cmd)
        self.assertIn('--user-data-dir='+self.tmp.name+'/browser',cmd)
        self.assertEqual(data_directory().name,'meshcore-zero-linux')
    async def test_busy_radio_is_refused_without_stopping_other_services(self):
        for code in (0,2):
            p=SimpleNamespace(returncode=code,communicate=AsyncMock(return_value=(b'',b'')))
            with patch('asyncio.create_subprocess_exec',new=AsyncMock(return_value=p)) as spawn:
                with self.assertRaises(RuntimeError):await check_aio_available()
                self.assertEqual(spawn.call_args.args,('fuser','/dev/spidev1.0'))
    async def test_pairing_controls_exist_only_on_private_listener(self):
        from meshcore_zero.web import WebServer,HTTPError
        private=DesktopWeb.server(self.ui);network=WebServer(self.ui)
        self.assertIn('/desktop.js',private.static);self.assertNotIn('/desktop.js',network.static)
        with self.assertRaises(HTTPError):network.get('/api/desktop/web',{})
        with self.assertRaises(ValueError):await private.post('/api/desktop/web',{'action':'access','wifi':True})
        self.ui.web.apply=AsyncMock()
        await private.post('/api/desktop/web',{'action':'access','wifi':True,'confirm':True})
        self.assertEqual(self.store.get('web_access'),'wifi')
        self.ui.web.apply.assert_awaited_once()
        self.ui.web.server=SimpleNamespace(auth=self.ui.web.auth,port=8470,hostnames=set())
        await private.post('/api/desktop/web',{'action':'pair'})
        self.assertRegex(private.get('/api/desktop/web',{})['code'],r'^\d{6}$')
    async def test_local_window_listener_does_not_bind_network(self):
        server=DesktopWeb.server(self.ui)
        self.assertTrue(await server.start())
        try:
            self.assertEqual(server.server.sockets[0].getsockname()[0],'127.0.0.1')
            reader,writer=await asyncio.open_connection('127.0.0.1',server.port)
            writer.write(f'GET / HTTP/1.1\r\nHost: localhost:{server.port}\r\n\r\n'.encode());await writer.drain()
            reply=await reader.read();writer.close();await writer.wait_closed()
            self.assertIn(b'/desktop.js',reply)
        finally:await server.close()

    def test_aio_power_restores_prior_low_output_and_releases_owned_line(self):
        import sys
        from meshcore_zero.platforms import AioPower
        request=Mock()
        gpio=SimpleNamespace(request_lines=Mock(return_value=request),LineSettings=lambda **kw:kw)
        line=SimpleNamespace(Direction=SimpleNamespace(OUTPUT='output',INPUT='input'),Value=SimpleNamespace(ACTIVE=1,INACTIVE=0))
        with patch.dict(sys.modules,{'gpiod':gpio,'gpiod.line':line}),patch('meshcore_zero.platforms.subprocess.run',return_value=SimpleNamespace(stdout='16: op -- pd | lo // GPIO16 = output')),patch('meshcore_zero.platforms.time.sleep'):
            power=AioPower();power.start()
            self.assertEqual(gpio.request_lines.call_args.kwargs['config'][16]['output_value'],1)
            power.close()
            self.assertEqual(request.reconfigure_lines.call_args.args[0][16],{'direction':'output','output_value':0})
            request.release.assert_called_once()
