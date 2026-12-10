"""Sacramento-Foothills preset and user-defined radio profiles. Offline; no RF."""
import copy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock,MagicMock,patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'vendor'))
from meshcore_zero import backup
from meshcore_zero import custom_profiles as cp
from meshcore_zero import preset_catalog as pc
from meshcore_zero.regions import PRESETS,EUROPE,protocol_config
from meshcore_zero.store import Store,radio_config
from meshcore_zero.ui import UI

SAC=dict(frequency=909875000,bandwidth=62500,spreading_factor=9,coding_rate=5,tx_power=20)


class CustomProfileTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup)
        self.store=Store(self.tmp.name);self.addCleanup(self.store.db.close)
        self.store.set('identity',bytes(range(32)).hex())
        self.ui=UI(self.store)
        self.ui.backend=SimpleNamespace(engine=MagicMock(),state='Ready',error='')

    def custom(self,title='Foothills test',frequency='909.875',**kw):
        values=dict(bandwidth=62500,spreading_factor=9,coding_rate=5,path_bytes=1);values.update(kw)
        return cp.build(title,frequency,**values)

    async def type(self,text):
        for ch in text:await self.ui.key(ch)

    def test_build_validates_band_power_and_namespace(self):
        entry=self.custom()
        self.assertRegex(entry['id'],'^CUSTOM_[0-9A-F]{8}$');self.assertEqual(entry['radio'],SAC)
        self.assertEqual(cp.parse_frequency('869.618'),869618000);self.assertEqual(cp.parse_frequency(915),915000000)
        self.assertEqual(self.custom(frequency='869.618')['radio']['tx_power'],14)
        self.assertTrue(pc.experimental(self.custom(frequency='927.875')))
        for bad in ('433.650','927.99','960','abc','nan','909.8751234','',' '):
            with self.subTest(frequency=bad),self.assertRaises(ValueError):self.custom(frequency=bad)
        for kw in (dict(bandwidth=100000),dict(spreading_factor=13),dict(coding_rate=4),dict(path_bytes=4),dict(path_bytes=True)):
            with self.subTest(**kw),self.assertRaises(ValueError):self.custom(**kw)
        for title in ('',' ','x'*33,'bad\nname'):
            with self.subTest(title=title),self.assertRaises(ValueError):self.custom(title=title)
        self.assertFalse(pc.title_key('CUSTOM_00000000').startswith('CUSTOM_'))

    async def test_custom_profiles_listed_first_survive_refresh_and_select(self):
        s=self.store;entry=cp.save(s,self.custom())
        self.assertEqual(list(pc.catalog(s))[0],entry['id'])
        rows=pc.parse_api({'config':{'suggested_radio_settings':{'entries':[dict(title='Foothills test',frequency='910.525',bandwidth='62.5',spreading_factor='7',coding_rate='5')]}}})
        with patch.object(pc,'download_entries',new=AsyncMock(return_value=rows)):await pc.refresh(self.ui,manual=True)
        self.assertEqual(pc.catalog(s)[entry['id']],entry)
        pc.select_profile(s,entry);self.assertEqual(radio_config(s),SAC);self.assertEqual(protocol_config(s),('',1))

    async def test_edit_active_updates_snapshot_and_inactive_edit_drops_stale_snapshot(self):
        s=self.store;entry=cp.save(s,self.custom());pc.select_profile(s,entry)
        s.set('coding_rate_'+entry['id'],8);s.set('path_bytes_'+entry['id'],3);s.set('scope_'+entry['id'],'local')
        edited=cp.save(s,self.custom(frequency='910.525',spreading_factor=7,coding_rate=6,path_bytes=2,key=entry['id']))
        self.assertEqual(radio_config(s),dict(SAC,frequency=910525000,spreading_factor=7,coding_rate=6))
        self.assertEqual(protocol_config(s),('local',2))
        s.set('region','US');cp.save(s,dict(edited,title='Renamed'))
        self.assertIsNone(s.get(pc.PROFILE_PREFIX+entry['id']));self.assertEqual(pc.catalog(s)[entry['id']]['title'],'Renamed')

    async def test_experimental_edit_of_active_profile_needs_confirmation(self):
        s=self.store;entry=cp.save(s,self.custom());pc.select_profile(s,entry);before=radio_config(s)
        upper=self.custom(frequency='927.875',key=entry['id'])
        with self.assertRaises(ValueError):cp.save(s,upper)
        self.assertEqual(radio_config(s),before);self.assertEqual(pc.catalog(s)[entry['id']],entry)
        cp.save(s,upper,allow_experimental=True);self.assertEqual(radio_config(s)['frequency'],927875000)
        self.assertTrue(pc.accepted(s,upper))

    async def test_delete_limits_and_duplicate_names(self):
        s=self.store;entry=cp.save(s,self.custom());pc.select_profile(s,entry);s.set('scope_'+entry['id'],'local')
        with self.assertRaises(ValueError):cp.delete(s,entry['id'])
        with self.assertRaises(ValueError):cp.save(s,self.custom(title='FOOTHILLS TEST'))
        with self.assertRaises(ValueError):cp.delete(s,'US')
        pc.select_profile(s,pc.catalog(s)['US']);cp.delete(s,entry['id'])
        self.assertFalse([k for k, in s.db.execute('SELECT key FROM settings') if entry['id'] in k])
        for i in range(cp.LIMIT):cp.save(s,self.custom(title=f'P{i}'))
        with self.assertRaises(ValueError):cp.save(s,self.custom(title='One more'))
        s.set(cp.PREFIX+'CUSTOM_DEADBEEF','not json')  # A corrupt row never blocks the catalog.
        self.assertEqual(len(cp.rows(s)),cp.LIMIT);self.assertIn('US',pc.catalog(s))

    async def test_encrypted_backup_restores_selected_custom_profile(self):
        s=self.store;entry=cp.save(s,self.custom());pc.select_profile(s,entry);s.set('scope_'+entry['id'],'local')
        path=backup.export(self.tmp.name,'disposable password');data=backup.read(path,'disposable password')
        cp.save(s,self.custom(title='Later'));s.set('region','US')
        backup.apply_restore(s,data,'disposable password')
        self.assertEqual(s.get('region'),entry['id']);self.assertEqual(radio_config(s),SAC)
        self.assertEqual(protocol_config(s),('local',1));self.assertEqual(list(cp.rows(s)),[entry['id']])
        for value in ('bad json',json.dumps(dict(entry,radio=dict(entry['radio'],frequency=433650000,tx_power=10))),json.dumps(dict(entry,id='CUSTOM_00000000'))):
            bad=copy.deepcopy(data);key=cp.PREFIX+entry['id']
            bad['settings']=[r for r in bad['settings'] if r['key']!=key]+[dict(key=key,value=value)]
            with self.assertRaises(ValueError):backup.validate(bad)

    async def test_device_editor_creates_edits_and_deletes(self):
        s=self.store;u=self.ui;u.screen='regions';u.region_catalog=None
        u.selected=list(u.region_choices()).index('US_SAC')
        await u.key('e');self.assertEqual(u.screen,'regions')  # Built-ins are copied, not edited.
        await u.key('n');self.assertEqual(u.screen,'custom_profile');self.assertTrue(u.text_entry_active())
        self.assertEqual(u.render().size,(320,170))
        await self.type('Fox');await u.key('enter')  # 'f'/'x' type text while editing.
        self.assertFalse(u.text_entry_active())
        for _ in range(6):await u.key('x')  # F/X navigate once editing ends.
        await u.key('enter')
        self.assertEqual(u.screen,'regions');key=list(u.region_choices())[u.selected]
        self.assertTrue(cp.is_custom(key));self.assertEqual(pc.catalog(s)[key]['radio'],SAC)
        self.assertEqual(s.get('region','US'),'US')  # Saving never selects or retunes.
        await u.key('e');self.assertEqual(u.screen,'custom_profile');self.assertEqual(u.render().size,(320,170))
        await u.key('down');await u.key('enter')
        for _ in range(7):await u.key('backspace')
        await self.type('915.5');await u.key('enter')
        await u.key('down');await u.key('right')  # 62.5 -> 125 kHz
        for _ in range(4):await u.key('down')
        await u.key('enter');row=pc.catalog(s)[key]
        self.assertEqual((row['radio']['frequency'],row['radio']['bandwidth']),(915500000,125000))
        await u.key('e')
        for _ in range(7):await u.key('down')
        await u.key('enter');self.assertIn(key,cp.rows(s));self.assertEqual(u.render().size,(320,170))
        await u.key('enter');self.assertNotIn(key,cp.rows(s));self.assertEqual(u.screen,'regions')

    async def test_device_new_profile_copies_effective_coding_and_path_overrides(self):
        s=self.store;u=self.ui;s.set('coding_rate_US',8);s.set('path_bytes_US',2)
        u.screen='regions';u.region_catalog=None;u.selected=list(u.region_choices()).index('US')
        await u.key('n');values=u.custom_profile_ui.values
        self.assertEqual((values['coding_rate'],values['path_bytes']),(8,2))
        self.assertEqual(values['frequency'],'910.525')
        await self.type('Copied');await u.key('enter')
        for _ in range(6):await u.key('down')
        await u.key('enter');key=list(u.region_choices())[u.selected]
        row=pc.catalog(s)[key];self.assertEqual((row['radio']['coding_rate'],row['path_bytes']),(8,2))
        # Copies made without overrides keep the preset's own values, and the web shows the same.
        u.selected=list(u.region_choices()).index('US_SAC');await u.key('n')
        self.assertEqual((u.custom_profile_ui.values['coding_rate'],u.custom_profile_ui.values['path_bytes']),(5,1))
        self.assertEqual(cp.effective(s,pc.catalog(s)['US']),(8,2))
        s.set('coding_rate_US','bogus');self.assertEqual(cp.effective(s,pc.catalog(s)['US']),(5,2))

    async def test_device_experimental_edit_uses_cancel_first_confirmation(self):
        s=self.store;u=self.ui;entry=cp.save(s,self.custom());pc.select_profile(s,entry)
        u.screen='regions';u.region_catalog=None;u.selected=list(u.region_choices()).index(entry['id'])
        await u.key('e');await u.key('down');await u.key('enter')
        for _ in range(7):await u.key('backspace')
        await self.type('927.875');await u.key('enter')
        for _ in range(5):await u.key('down')
        await u.key('enter');self.assertIsNotNone(u.experimental_entry);self.assertEqual(u.render().size,(320,170))
        await u.key('enter')  # Cancel is the default.
        self.assertEqual(radio_config(s),SAC);self.assertIsNone(u.experimental_entry)
        await u.key('enter');await u.key('right');await u.key('enter')
        self.assertEqual(radio_config(s)['frequency'],927875000);self.assertEqual(u.screen,'regions')


try:import test_web
except ImportError:from tests import test_web

class WebSettingsDraftTests(unittest.TestCase):
    @unittest.skipUnless(shutil.which('node'),'Node.js is needed to run the web settings script')
    def test_custom_save_cancel_and_delete_keep_unrelated_main_form_draft(self):
        root=Path(__file__).resolve().parents[1]
        result=subprocess.run(['node',str(root/'tests/settings_dom.js'),str(root/'meshcore_zero/web_static/settings.js')],
                              capture_output=True,text=True,timeout=60)
        self.assertEqual(result.returncode,0,result.stderr or result.stdout)


class WebCustomProfileTests(test_web.WebTests):
    async def test_create_edit_delete_and_validation(self):
        s=self.store;profile=dict(title='Foothills test',frequency='909.875',bandwidth=62500,spreading_factor=9,coding_rate=5,path_bytes=1)
        for bad in (dict(profile,frequency='433.65'),dict(profile,extra=1),dict(profile,id='US'),dict(profile,frequency=True),{k:v for k,v in profile.items() if k!='title'}):
            before=list(map(tuple,s.db.execute('SELECT key,value FROM settings')))
            self.assertEqual((await self.post('/api/settings/custom',{'profile':bad}))[0],400)
            self.assertEqual(before,list(map(tuple,s.db.execute('SELECT key,value FROM settings'))))
        status,data=await self.post('/api/settings/custom',{'profile':profile});self.assertEqual(status,200)
        key=data['saved'];option=next(p for p in data['options'] if p['id']==key)
        self.assertTrue(option['custom']);self.assertEqual(option['radio'],SAC);self.assertEqual(data['region'],'US')
        self.assertFalse(next(p for p in data['options'] if p['id']=='US_SAC')['custom'])
        self.assertEqual((await self.post('/api/settings',{'values':{'region':key}}))[0],200)
        self.assertEqual(radio_config(s),SAC)
        status,data=await self.post('/api/settings/custom',{'profile':dict(profile,id=key,frequency='927.875')})
        self.assertEqual(status,400);self.assertEqual(radio_config(s),SAC)
        status,data=await self.post('/api/settings/custom',{'profile':dict(profile,id=key,coding_rate=7),'confirm_experimental':True})
        self.assertEqual(status,200);self.assertEqual(data['coding_rate'],7)
        self.assertEqual((await self.post('/api/settings/custom/delete',{'id':key}))[0],400)
        self.assertEqual((await self.post('/api/settings',{'values':{'region':'US_SAC'}}))[0],200)
        self.assertEqual((await self.post('/api/settings/custom/delete',{'id':key}))[0],200)
        self.assertNotIn(key,cp.rows(s));self.assertFalse(self.backend.sent)

for name in dir(test_web.WebTests):
    if name.startswith('test_') and name not in WebCustomProfileTests.__dict__:setattr(WebCustomProfileTests,name,None)
