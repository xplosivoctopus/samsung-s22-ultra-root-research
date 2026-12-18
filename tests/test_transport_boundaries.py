"""Transport/privacy characterization plus real-child regressions elsewhere."""
import io
import subprocess
import unittest
from unittest.mock import patch
from s22toolkit.device import _Transport, capture_root, capture_device, COMMANDS, ADB_TIMEOUT_SECONDS

class TransportBoundaryTests(unittest.TestCase):
    def test_only_fixed_remote_commands_can_execute(self):
        t=_Transport(None)
        with patch('s22toolkit.device.subprocess.Popen') as launch:
            for command in [('getprop',), ('cat','/proc/kallsyms'), ('adb','root'), ('id;whoami',)]:
                with self.assertRaises(ValueError): t.read(command)
            launch.assert_not_called()
        self.assertIn(('su','-c','id'),COMMANDS)

    def test_timeout_and_missing_binary_are_redacted(self):
        # The reader's actual deadline/kill/reap is exercised with a real finite
        # child in test_review_regressions; here verify report error propagation.
        for error in (FileNotFoundError('/PRIVATE'),subprocess.TimeoutExpired(['PRIVATE'],15,output=b'PRIVATE')):
            with patch('s22toolkit.device._bounded_capture',side_effect=error):
                report=capture_root(request_root=True)
            self.assertEqual(report['status'],'unverified')
            self.assertNotIn('PRIVATE',str(report))
            self.assertIsNone(report['authorized_su_uid_zero'])

    def test_invalid_or_oversize_output_is_not_reported(self):
        # Real 4096/4097-byte transport admission is separately exercised. Keep
        # this configuration-normalization oracle independent of child capture.
        for raw in (b'PRIVATE/path/identifier',b'A'*4097):
            with patch('s22toolkit.device._bounded_capture',return_value=(0,raw)):
                r=capture_device()
            self.assertEqual(r['status'],'unverified')
            self.assertFalse(r['assessment']['observations'])
            self.assertNotIn('PRIVATE',str(r))

    def test_no_shell_interpretation_and_finite_timeout(self):
        class Child:
            stdout=io.BytesIO(b'uid=2000(shell) gid=2000(shell)')
            returncode=0
            def wait(self, timeout=None): return self.returncode
            def poll(self): return self.returncode
        with patch('s22toolkit.device.subprocess.Popen',return_value=Child()) as launch:
            self.assertEqual(_Transport('SYNTHETIC').read(('id',)),'uid=2000(shell) gid=2000(shell)')
        self.assertEqual(launch.call_args.args[0],['adb','-s','SYNTHETIC','shell','id'])
        self.assertNotIn('shell',launch.call_args.kwargs)
        self.assertEqual(launch.call_args.kwargs['stdout'],subprocess.PIPE)
        self.assertEqual(launch.call_args.kwargs['stderr'],subprocess.DEVNULL)
        self.assertEqual(ADB_TIMEOUT_SECONDS,15)
