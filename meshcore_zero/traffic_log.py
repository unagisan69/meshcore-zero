"""Bounded receive console. Content comes only from normal accepted app events."""
from collections import OrderedDict, deque
import time
from .signal_log import TYPES, number

class TrafficLog:
    def __init__(self):
        self.packets = deque(maxlen=500)
        self.details = OrderedDict()
        self.serial = self.sequence = 0

    def packet(self, packet, size, rssi, snr):
        kind = packet.get_payload_type()
        self.sequence += 1
        self.serial += 1
        try: digest = packet.calculate_packet_hash().hex().lower()
        except (AttributeError, TypeError, ValueError): digest = ''
        route = packet.get_route_type()
        flood = route in (0, 1)
        path = [bytes(h).hex() for h in packet.get_path_hashes()] if flood and kind != 9 else []
        row = dict(id=self.sequence, revision=self.serial, time=time.time(), type=TYPES.get(kind, 'Other'),
            kind=kind, hash=digest, route='Flood' if flood else 'Direct', path=path,
            hops=packet.get_path_hash_count() if kind != 9 else None, size=size,
            rssi=number(rssi, -200, -1), snr=number(snr, -50, 50), node='Unknown',
            content='Encrypted' if kind in (0, 1, 2, 5, 6, 7, 8) else TYPES.get(kind, 'Other') + ' packet')
        row.update(self.details.get(digest, {}))
        self.packets.append(row)

    def note(self, digest, node, content):
        if not isinstance(digest, str) or not digest: return
        digest = digest.lower()
        detail = dict(node=str(node)[:128], content=str(content)[:1024])
        self.details[digest] = detail
        self.details.move_to_end(digest)
        while len(self.details) > 500: self.details.popitem(last=False)
        for row in self.packets:
            if row['hash'] == digest:
                self.serial += 1
                row.update(detail, revision=self.serial)

    def snapshot(self, since):
        fields = ('id', 'revision', 'time', 'type', 'kind', 'hash', 'route', 'path', 'hops', 'size', 'rssi', 'snr', 'node', 'content')
        return {'latest': self.serial, 'packets': [{k: p[k] for k in fields} for p in self.packets if since > self.serial or p['revision'] > since]}
