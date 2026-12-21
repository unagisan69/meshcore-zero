import unittest
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace
from meshcore_zero.traffic_log import TrafficLog

class TrafficLogTests(unittest.TestCase):
    def packet(self,kind=5,digest=b'\x01'):
        return SimpleNamespace(get_payload_type=lambda:kind,calculate_packet_hash=lambda:digest,
            get_route_type=lambda:1,get_path_hash_count=lambda:2,get_path_hashes=lambda:[b'\x12\x34',b'\xab\xcd'],payload=b'secret')
    def test_accepted_details_update_old_rows_and_repeated_receptions(self):
        log=TrafficLog();packet=self.packet()
        log.packet(packet,40,-80,2)
        cursor=log.serial
        self.assertEqual(log.packets[0]['content'],'Encrypted')
        log.note('01','Alice','#testing: hello')
        rows=log.snapshot(cursor)['packets']
        self.assertEqual(len(rows),1)
        self.assertEqual(rows[0]['node'],'Alice')
        self.assertEqual(rows[0]['content'],'#testing: hello')
        log.packet(packet,40,-85,3)
        self.assertEqual(log.packets[-1]['content'],'#testing: hello')
        self.assertNotIn('payload',log.packets[-1])
        self.assertEqual(log.packets[-1]['path'],['1234','abcd'])
    def test_bounds_and_trace_signal_not_route(self):
        log=TrafficLog()
        for i in range(550):
            digest=i.to_bytes(2,'big');log.packet(self.packet(9,digest),50,-90,1)
            log.note(digest.hex(),'Node','Summary')
        self.assertEqual((len(log.packets),len(log.details)),(500,500))
        self.assertEqual(log.packets[-1]['path'],[])
        self.assertIsNone(log.packets[-1]['hops'])
        self.assertEqual(len(log.snapshot(log.serial+1)['packets']),500)
        self.assertEqual(log.snapshot(log.serial)['packets'],[])

    @unittest.skipUnless(shutil.which('node'), 'Node.js runs the browser fixture in CI')
    def test_browser_enrichment_dedupe_pause_clear_and_text_rendering(self):
        root=Path(__file__).resolve().parents[1]
        result=subprocess.run(['node',str(root/'tests/traffic_dom.js'),str(root/'meshcore_zero/web_static/traffic.js')],capture_output=True,text=True)
        self.assertEqual(result.returncode,0,result.stderr)
