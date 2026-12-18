"""Only synthetic fake ADB; no phone access."""
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from fake_adb import redirected_popen

FAKE = '''#!/usr/bin/env python3
import sys,json,os
with open(os.environ['FAKE_LOG'],'a') as f: f.write(json.dumps(sys.argv[1:])+'\\n')
a=sys.argv[1:]
if a[:1]==['-s']: a=a[2:]
if os.environ.get('FAKE_FAIL'):
 print('PRIVATE SERIAL /personal/path multi devices',file=sys.stderr); sys.exit(1)
c=a[1:]
if c[:1]==['getprop']:
 print({'ro.product.model':'SM-S908U','ro.csc.sales_code':'CHA','ro.bootloader':'S908USQU8GYJ1','ro.build.version.release':'16','ro.build.version.oneui':'80000','ro.boot.flash.locked':'1','ro.boot.vbmeta.device_state':'locked'}.get(c[1],''))
elif c==['uname','-r']: print('5.10.236-synthetic')
elif c==['id']: print('uid=2000(shell) gid=2000(shell) groups=1000(private)')
elif c==['su','-c','id']: print('uid=0(root) gid=0(root)')
elif c==['getenforce']: print('Enforcing')
elif c==['test','-d','/sys/kernel/ksu']: sys.exit(0)
else: sys.exit(42)
'''

class DeviceTests(unittest.TestCase):
    def setUp(self):
        self.t = tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup)
        p=Path(self.t.name); self.log=p/'calls'; adb=p/'adb'; adb.write_text(FAKE); adb.chmod(0o755)
        self.env=patch.dict(os.environ, {'FAKE_LOG':str(self.log)})
        self.env.start(); self.addCleanup(self.env.stop)
        self.fake = patch('s22toolkit.device.subprocess.Popen', new=redirected_popen(adb))
        self.fake.start(); self.addCleanup(self.fake.stop)
    def api(self):
        self.assertIsNotNone(importlib.util.find_spec('s22toolkit.device'), 'missing device API')
        from s22toolkit.device import capture_device, capture_root
        return capture_device, capture_root
    def calls(self): return [json.loads(x) for x in self.log.read_text().splitlines()]
    def test_device_fixed_allowlist_no_selector_in_report(self):
        device,_=self.api(); report=device('PRIVATE_SELECTOR')
        self.assertEqual(report['assessment']['status'],'historical_profile_match')
        self.assertNotIn('PRIVATE',json.dumps(report))
        for call in self.calls():
            self.assertEqual(call[:3],['-s','PRIVATE_SELECTOR','shell'])
            self.assertTrue(call[3:]==['uname','-r'] or (call[3]=='getprop' and len(call)==5))
    def test_default_root_does_not_request_root(self):
        _,root=self.api(); r=root()
        self.assertFalse(r['ordinary_uid_zero']); self.assertIsNone(r['authorized_su_uid_zero'])
        self.assertTrue(r['kernelsu_indicator']); self.assertEqual(r['selinux'],'enforcing')
        self.assertNotIn(['shell','su','-c','id'], self.calls())
        self.assertNotIn('groups',json.dumps(r))
    def test_explicit_existing_su_only(self):
        _,root=self.api(); r=root(request_root=True)
        self.assertTrue(r['authorized_su_uid_zero'])
        self.assertEqual(self.calls().count(['shell','su','-c','id']),1)
    def test_error_redaction_no_multi_device_list(self):
        device,root=self.api()
        with patch.dict(os.environ,{'FAKE_FAIL':'1'}):
            for r in (device(),root(request_root=True)):
                self.assertNotIn('PRIVATE',json.dumps(r)); self.assertTrue(r['errors'])
                self.assertEqual(r['status'],'unverified')
    def test_invalid_selector_rejected_before_execution(self):
        device,_=self.api()
        with self.assertRaises(ValueError): device('-evil')
        self.assertFalse(self.log.exists())
