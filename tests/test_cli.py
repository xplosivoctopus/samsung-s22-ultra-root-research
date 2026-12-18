"""Shipped CLI acceptance with synthetic files and fake ADB only."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from test_crc import fixture
from test_device import FAKE

class CLITests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory(); self.addCleanup(self.t.cleanup); self.p=Path(self.t.name)
        self.env=dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]/'src'))
        adb=self.p/'adb'; adb.write_text(FAKE); adb.chmod(0o755)
        self.env.update(FAKE_LOG=str(self.p/'calls'), S22_TEST_ADB_SCRIPT=str(adb))
    def runcli(self,*args):
        entry = [str(Path(__file__).with_name('fake_adb.py'))] if args and args[0] in ('device', 'root') else ['-m', 's22toolkit']
        return subprocess.run([sys.executable,*entry,*map(str,args)],env=self.env,capture_output=True,text=True)
    def test_help_every_command_and_version(self):
        for command in ([],['profile'],['device'],['root'],['abi']):
            p=self.runcli(*command,'--help'); self.assertEqual(p.returncode,0,p.stderr)
        p=self.runcli('--version'); self.assertEqual(p.returncode,0,p.stderr); self.assertIn('0.1.0a1',p.stdout)
    def test_profile_report_and_private_input_error(self):
        f=self.p/'PRIVATE.json'; f.write_text('{}'); out=self.p/'report.json'
        p=self.runcli('profile','--input',f,'--output',out)
        self.assertEqual(p.returncode,3,p.stderr)
        r=json.loads(out.read_text()); self.assertEqual(r['schema_version'],1); self.assertEqual(r['command'],'profile')
        self.assertNotIn('PRIVATE',out.read_text())
        f.write_text('{"serial":"PRIVATE"}')
        p=self.runcli('profile','--input',f); self.assertEqual(p.returncode,2); self.assertNotIn('PRIVATE',p.stderr+p.stdout)
    def test_abi_and_legacy_wrapper(self):
        m,i,s=fixture()
        for n,d in [('mod.ko',m),('Image',i),('symbols.txt',s.encode())]: (self.p/n).write_bytes(d)
        p=self.runcli('abi','--module',self.p/'mod.ko','--image',self.p/'Image','--symbols',self.p/'symbols.txt','--output',self.p/'abi.json')
        self.assertEqual(p.returncode,0,p.stderr); self.assertEqual(json.loads((self.p/'abi.json').read_text())['result']['counts']['match'],1)
        wrapper=Path(__file__).resolve().parents[1]/'tools/compare_module_crc.py'
        p=subprocess.run([sys.executable,str(wrapper),str(self.p/'mod.ko'),str(self.p/'Image'),str(self.p/'symbols.txt')],env=self.env,capture_output=True,text=True)
        self.assertEqual(p.returncode,0,p.stderr)
    def test_device_root_cli_synthetic_transport(self):
        for cmd in ('device','root'):
            out=self.p/(cmd+'.json'); p=self.runcli(cmd,'--output',out)
            self.assertEqual(p.returncode,0,p.stderr); self.assertEqual(json.loads(out.read_text())['command'],cmd)
        out=self.p/'su.json'; p=self.runcli('root','--request-root','--output',out)
        self.assertEqual(p.returncode,0,p.stderr); self.assertTrue(json.loads(out.read_text())['result']['authorized_su_uid_zero'])
    def test_errors_redacted_and_input_not_overwritten(self):
        f=self.p/'PRIVATE.json'; f.write_text('{}')
        for args in (['profile','--input',f,'--output',f], ['profile','--input',self.p/'PRIVATE_missing'], ['root','--arbitrary','PRIVATE']):
            p=self.runcli(*args); self.assertEqual(p.returncode,2); self.assertNotIn('PRIVATE',p.stdout+p.stderr)
        self.assertEqual(f.read_text(),'{}')
    def test_deep_json_fails_without_traceback_or_path_leak(self):
        f=self.p/'PRIVATE.json'
        f.write_text('['*7000+'0'+']'*7000)
        p=self.runcli('profile','--input',f)
        self.assertEqual(p.returncode,2)
        self.assertNotIn('Traceback',p.stderr)
        self.assertNotIn('PRIVATE',p.stderr)

    def test_package_metadata_and_public_docs(self):
        r=Path(__file__).resolve().parents[1]
        for file in ('pyproject.toml','docs/cli.md','docs/report-schema.md'):
            self.assertTrue((r/file).is_file(),'missing required '+file)
        text=(r/'pyproject.toml').read_text()
        for token in ('s22-root-research-toolkit','0.1.0a1','s22-toolkit','>=3.10','setuptools'):
            self.assertIn(token,text)
