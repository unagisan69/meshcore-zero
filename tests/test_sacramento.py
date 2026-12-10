"""Offline preset selection and preservation; no RF transmissions."""
import tempfile
import unittest
from unittest.mock import AsyncMock,patch
from meshcore_zero.store import Store,radio_config
from meshcore_zero.ui import UI
from meshcore_zero import preset_catalog as pc
from meshcore_zero.regions import protocol_config

class SacramentoTests(unittest.IsolatedAsyncioTestCase):
    async def test_catalog_refresh_and_selection_preserve_existing_profile_and_history(self):
        with tempfile.TemporaryDirectory() as d:
            store=Store(d);self.addCleanup(store.db.close)
            store.set('identity',bytes(range(32)).hex());store.set('coding_rate_US',8);store.set('path_bytes_US',2)
            store.join('#testing');store.add('#testing','Example','Saved history')
            ui=UI(store)
            with patch.object(pc,'download_entries',new=AsyncMock(return_value=pc.bundled_entries())):
                await pc.refresh(ui,manual=True)
            entry=pc.catalog(store)['US_SAC']
            expected=dict(frequency=909875000,bandwidth=62500,spreading_factor=9,coding_rate=5,tx_power=20)
            self.assertEqual(entry['radio'],expected);self.assertEqual(entry['path_bytes'],1)
            self.assertTrue(pc.supported(entry));self.assertFalse(pc.experimental(entry))
            ui.settings_ui.focus('region');await ui.key('enter')
            ui.selected=list(ui.region_choices()).index('US_SAC');ui.render();await ui.key('enter')
            self.assertEqual(store.get('region'),'US_SAC');self.assertEqual(radio_config(store),expected)
            self.assertEqual(protocol_config(store),('',1))
            self.assertEqual(radio_config(store,'US')['coding_rate'],8);self.assertEqual(store.get('path_bytes_US'),'2')
            self.assertEqual(store.get('identity'),bytes(range(32)).hex())
            self.assertEqual(store.history('#testing')[0]['text'],'Saved history')
