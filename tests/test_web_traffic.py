import json
from types import SimpleNamespace
import test_web
from meshcore_zero.traffic_log import TrafficLog

class TrafficTests(test_web.WebTests):
    async def test_cursor_reset_bounds_and_metadata_only(self):
        self.backend.traffic = TrafficLog()
        packet = SimpleNamespace(get_payload_type=lambda: 2, get_path_hash_count=lambda: 2,
            get_route_type=lambda: 1, get_path_hashes=lambda: [b'\x12\x34', b'\x56\x78'],
            payload=b'private payload must never be exposed')
        for _ in range(505): self.backend.traffic.packet(packet, 42, -75, 4)
        self.backend.traffic.packets[-1]['secret'] = 'private payload'
        status, _, raw = await self.call('GET', '/api/traffic?since=503')
        data = json.loads(raw)
        self.assertEqual(status, 200)
        self.assertEqual([p['id'] for p in data['packets']], [504, 505])
        self.assertEqual(data['packets'][0]['path'], ['1234', '5678'])
        self.assertNotIn(b'private payload', raw)
        self.assertEqual(data['packets'][0]['route'], 'Flood')
        for cursor in ('0', '999'):
            _, _, raw = await self.call('GET', '/api/traffic?since=' + cursor)
            self.assertEqual(len(json.loads(raw)['packets']), 500)
        self.assertEqual((await self.call('GET', '/api/traffic?since=invalid'))[0], 400)
        status, _, raw = await self.call('GET', '/traffic.js')
        self.assertEqual(status, 200)
        self.assertIn(b'loadTraffic', raw)

for name in dir(test_web.WebTests):
    if name.startswith('test_') and name not in TrafficTests.__dict__: setattr(TrafficTests, name, None)
