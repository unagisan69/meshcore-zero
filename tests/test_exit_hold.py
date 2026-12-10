import tempfile
import unittest
from unittest.mock import patch,mock_open,call
from meshcore_zero.exit_hold import ExitHold
from meshcore_zero.hardware import Keyboard
from meshcore_zero.store import Store
from meshcore_zero.ui import UI

class ExitTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.store=Store(self.tmp.name);self.addCleanup(self.store.db.close)
        self.ui=UI(self.store);self.now=0
        self.ui.exit_hold=ExitHold(lambda:self.now)

    async def tap(self):
        await self.ui.input_key('escape_down');self.now+=.1
        await self.ui.input_key('escape_up')

    async def test_short_press_goes_back_but_never_exits_inbox(self):
        self.ui.open_chat(self.store.chats()[0]);self.ui.draft='keep draft'
        await self.tap();self.assertEqual(self.ui.screen,'inbox');self.assertTrue(self.ui.running)
        await self.tap();self.assertTrue(self.ui.running)
        self.ui.open_chat(self.store.chats()[0]);self.assertEqual(self.ui.draft,'keep draft')

    async def test_hold_countdown_release_and_exact_threshold(self):
        await self.ui.input_key('escape_down')
        self.assertIsNone(self.ui.exit_hold.revision())
        self.now=.4;self.assertEqual(self.ui.exit_hold.revision()[0],3)
        first=self.ui.render();first_key=self.ui.render_key()
        self.now=1.2;self.assertEqual(self.ui.exit_hold.revision()[0],2)
        self.assertNotEqual(first_key,self.ui.render_key());self.assertNotEqual(first.tobytes(),self.ui.render().tobytes())
        self.now=2.99;await self.ui.input_key('escape_up')
        self.assertTrue(self.ui.running);self.assertIsNone(self.ui.exit_hold.revision())
        await self.ui.input_key('escape_down');self.now+=3
        self.ui.tick_exit();self.assertFalse(self.ui.running)

    async def test_release_after_threshold_exits_even_without_timer_tick(self):
        self.ui.screen='settings';await self.ui.input_key('escape_down')
        self.now=3;await self.ui.input_key('escape_up');self.assertFalse(self.ui.running)

    async def test_missing_down_and_other_keys_do_not_accidentally_exit(self):
        await self.ui.input_key('escape_up');self.assertTrue(self.ui.running)
        await self.ui.input_key('escape_down');await self.ui.input_key('tab')
        self.now=10;self.ui.tick_exit();await self.ui.input_key('escape_up')
        self.assertTrue(self.ui.running);self.assertEqual(self.ui.screen,'join')

    async def test_busy_update_ignores_exit_hold(self):
        self.ui.screen='update';self.ui.update_state='busy'
        await self.ui.input_key('escape_down');self.now=5;self.ui.tick_exit()
        await self.ui.input_key('escape_up');self.assertTrue(self.ui.running)
        self.assertIsNone(self.ui.exit_hold.started)

    def test_keyboard_reports_edges_and_ignores_esc_repeats(self):
        k=Keyboard.__new__(Keyboard);k.shift=set()
        self.assertEqual(k.translate(1,1,1),'escape_down')
        self.assertIsNone(k.translate(1,1,2))
        self.assertEqual(k.translate(1,1,0),'escape_up')
        self.assertEqual(k.translate(1,45,2),'x')

    def test_applaunch_keyboard_is_exclusive_until_cleanup(self):
        with patch.dict('os.environ',{'APPLAUNCH_LINUX_KEYBOARD_DEVICE':'/dev/input/event3'}),patch('meshcore_zero.hardware.glob.glob',return_value=['/sys/class/input/event3/device/name']),patch('builtins.open',mock_open(read_data='tca8418')),patch('meshcore_zero.hardware.os.open',return_value=55),patch('meshcore_zero.hardware.os.close') as close,patch('meshcore_zero.hardware.fcntl.ioctl') as ioctl:
            keyboard=Keyboard()
            ioctl.assert_called_once_with(55,0x40044590,1)
            keyboard.close()
            self.assertEqual(ioctl.call_args_list[-1],call(55,0x40044590,0))
            close.assert_called_once_with(55)
