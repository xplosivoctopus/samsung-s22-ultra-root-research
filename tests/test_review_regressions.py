"""R1/R2/R3 regressions: finite local children and synthetic identity only."""
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from s22toolkit.device import _Transport, _uid_zero, capture_root
from test_device import FAKE


class BoundedTransportTests(unittest.TestCase):
    def child(self, source, timeout=3):
        # Private test seam bypasses executable discovery, never launches ADB.
        t = _Transport(None)
        t.prefix = [sys.executable, '-c', source]
        real_popen = subprocess.Popen
        processes, launches, reads = [], [], []

        class Pipe:
            def __init__(self, pipe): self.pipe = pipe
            def read(self, size=-1):
                reads.append(size)
                return self.pipe.read(size)
            def __getattr__(self, name): return getattr(self.pipe, name)

        def launch(*args, **kwargs):
            launches.append(kwargs)
            p = real_popen(*args, **kwargs)
            if p.stdout is not None: p.stdout = Pipe(p.stdout)
            processes.append(p)
            return p

        with patch('s22toolkit.device.subprocess.Popen', side_effect=launch), patch('s22toolkit.device.ADB_TIMEOUT_SECONDS', timeout, create=True):
            result = t.read(('id',))
        self.assertEqual(len(processes), 1)
        self.assertIsNotNone(processes[0].returncode, 'child must be reaped')
        return result, t.errors, launches[0], reads, processes[0]

    def test_exact_4096_bytes_accepted_with_bounded_reads(self):
        result, errors, launch, reads, process = self.child("import sys; sys.stdout.write('x'*4096)")
        self.assertEqual(result, 'x'*4096)
        self.assertEqual(errors, [])
        self.assertEqual(launch['stdout'], subprocess.PIPE)
        self.assertEqual(launch['stderr'], subprocess.DEVNULL)
        self.assertTrue(reads)
        self.assertTrue(all(0 < n <= 4097 for n in reads), reads)

    def test_4097_bytes_kill_and_reap_without_waiting_for_natural_exit(self):
        result, errors, launch, reads, process = self.child("import sys,time; sys.stdout.write('x'*4097); sys.stdout.flush(); time.sleep(1)")
        self.assertIsNone(result)
        self.assertEqual(errors, ['adb_command_failed'])
        self.assertNotEqual(process.returncode, 0, 'overflow child must be killed')
        self.assertTrue(all(0 < n <= 4097 for n in reads), reads)

    def test_large_unused_stderr_is_discarded_with_normal_stdout(self):
        result, errors, launch, reads, process = self.child("import sys; sys.stderr.write('PRIVATE'*200000); sys.stdout.write('synthetic')")
        self.assertEqual(result, 'synthetic')
        self.assertEqual(errors, [])
        self.assertEqual(launch['stderr'], subprocess.DEVNULL)
        self.assertIsNone(process.stderr)

    def test_sleeping_child_timeout_is_killed_and_reaped(self):
        result, errors, launch, reads, process = self.child("import time; time.sleep(1)", timeout=0.15)
        self.assertIsNone(result)
        self.assertEqual(errors, ['adb_unavailable_or_timeout'])
        self.assertNotEqual(process.returncode, 0)


class CompleteIdentityTests(unittest.TestCase):
    def test_valid_normal_id_forms(self):
        for text, expected in (
            ('uid=0(root) gid=0(root)', True),
            ('uid=2000(shell) gid=2000(shell)', False),
            ('uid=0 gid=0 groups=0(root),1000(system) context=u:r:su:s0', True),
            ('uid=10001(u0_a1) gid=10001(u0_a1) groups=10001(u0_a1),9997(everybody) context=u:r:untrusted_app:s0:c123,c456', False),
            ('uid=4294967295 gid=4294967295 groups=4294967295', False),
        ):
            with self.subTest(text=text): self.assertIs(_uid_zero(text), expected)

    def test_malformed_id_records_are_unverified(self):
        for text in (
            'uid=0(root)\nuid=2000(shell)', 'uid=0(root)not-an-id-record',
            'uid=0(root) gid=0(root) garbage', 'uid=00(root) gid=0(root)',
            'uid=4294967296 gid=0', 'uid=0 gid=00', 'uid=0 gid=4294967296',
            'uid=0 gid=0 groups=00(root)', 'uid=0 gid=0 groups=4294967296',
            'uid=0(root)', 'uid=0 gid=0 uid=2000', 'uid=0 gid=0\x00',
            'uid=0 gid=0\t', 'uid=0 gid=0\r', 'uid=0 gid=0\n',
            'uid=0 gid=0 context=bad value', 'uid=0 gid=0 '+('x'*4096),
        ):
            with self.subTest(text=text): self.assertIsNone(_uid_zero(text))

    def test_capture_root_rejects_malformed_requested_identity(self):
        def read(transport, command):
            return {('id',): 'uid=2000(shell) gid=2000(shell)',
                    ('getenforce',): 'Enforcing', ('test','-d','/sys/kernel/ksu'): True,
                    ('su','-c','id'): 'uid=0(root) gid=0(root)garbage'}[command]
        with patch('s22toolkit.device._Transport.read', new=read):
            result = capture_root(request_root=True)
        self.assertEqual(result['status'], 'unverified')
        self.assertIsNone(result['authorized_su_uid_zero'])
        self.assertIn('identity_or_state_unverified', result['errors'])

    def test_capture_root_rejects_contradictory_ordinary_identity(self):
        def read(transport, command):
            return {('id',): 'uid=0(root)\nuid=2000(shell)',
                    ('getenforce',): 'Enforcing', ('test','-d','/sys/kernel/ksu'): True}[command]
        with patch('s22toolkit.device._Transport.read', new=read): result = capture_root()
        self.assertEqual(result['status'], 'unverified')
        self.assertIsNone(result['ordinary_uid_zero'])

    @unittest.skipIf(os.name == 'nt', 'POSIX fake executable; parser/orchestration portable controls run separately')
    def test_cli_malformed_requested_identity_stays_unverified(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            fake = FAKE.replace("print('uid=0(root) gid=0(root)')", "print('uid=0(root) gid=0(root)garbage')")
            adb = p/'adb'; adb.write_text(fake); adb.chmod(0o755)
            env = dict(os.environ, PATH=str(p)+os.pathsep+os.environ['PATH'], FAKE_LOG=str(p/'calls'), PYTHONPATH=str(Path(__file__).resolve().parents[1]/'src'))
            run = subprocess.run([sys.executable,'-m','s22toolkit','root','--request-root','--output',str(p/'report.json')],env=env,capture_output=True,text=True)
            self.assertEqual(run.returncode, 3, run.stderr)
            result = json.loads((p/'report.json').read_text())['result']
            self.assertEqual(result['status'], 'unverified')
            self.assertIsNone(result['authorized_su_uid_zero'])
            self.assertNotIn('garbage',json.dumps(result))


class SymlinkLoopCLITests(unittest.TestCase):
    def test_actual_input_and_output_loops_are_redacted(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp); loop = p/'PRIVATE_loop'
            try: loop.symlink_to(loop.name)
            except (OSError, NotImplementedError): self.skipTest('symlink permission unavailable')
            valid = p/'valid.json'; valid.write_text('{}')
            for source, output in ((loop,p/'report.json'),(valid,loop)):
                env = dict(os.environ, PYTHONPATH=str(Path(__file__).resolve().parents[1]/'src'))
                run = subprocess.run([sys.executable,'-m','s22toolkit','profile','--input',str(source),'--output',str(output)],env=env,capture_output=True,text=True)
                with self.subTest(input_is_loop=source==loop):
                    self.assertEqual(run.returncode,2,run.stderr)
                    self.assertNotIn('Traceback',run.stderr)
                    self.assertNotIn('PRIVATE',run.stderr)
                    self.assertNotIn(tmp,run.stderr)
            self.assertEqual(valid.read_text(),'{}')
