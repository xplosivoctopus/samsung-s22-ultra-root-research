"""Ensure diagnostic tests cannot fall through to an installed ADB client."""
import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import patch


class SyntheticTransportTests(unittest.TestCase):
    def factory(self):
        self.assertIsNotNone(importlib.util.find_spec('fake_adb'), 'explicit fake transport is required')
        from fake_adb import redirected_popen
        return redirected_popen

    def test_fake_adb_uses_explicit_python_not_path_lookup(self):
        factory = self.factory()
        with patch('subprocess.Popen') as launch:
            adapter = factory(Path('synthetic-adb.py'))
        adapter(['adb', '-s', 'SYNTHETIC', 'shell', 'id'], stdout=subprocess.PIPE)
        args, kwargs = launch.call_args
        self.assertEqual(args[0], [sys.executable, 'synthetic-adb.py', '-s', 'SYNTHETIC', 'shell', 'id'])
        self.assertIs(kwargs['stdout'], subprocess.PIPE)

    def test_unknown_executable_is_rejected_without_launch(self):
        factory = self.factory()
        with patch('subprocess.Popen') as launch:
            adapter = factory(Path('synthetic-adb.py'))
        for argv in (['adb.exe', 'shell', 'id'], ['other', 'id'], []):
            with self.assertRaises(AssertionError):
                adapter(argv)
        launch.assert_not_called()

    def test_cli_bootstrap_without_explicit_fixture_fails_closed(self):
        self.factory()
        env = dict(os.environ)
        env.pop('S22_TEST_ADB_SCRIPT', None)
        helper = Path(__file__).with_name('fake_adb.py')
        result = subprocess.run([sys.executable, str(helper), 'root', '--output', 'unused.json'],
                                env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual(result.returncode, 2)
        self.assertIn('synthetic transport not configured', result.stderr)


if __name__ == '__main__':
    unittest.main()
