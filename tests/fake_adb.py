"""Test-only subprocess substitution; never resolve or run an ADB executable."""
import os
from pathlib import Path
import runpy
import subprocess
import sys
from unittest.mock import patch


def redirected_popen(script):
    launch = subprocess.Popen
    script = str(script)

    def synthetic(argv, *args, **kwargs):
        if not isinstance(argv, list) or not argv or argv[0] != 'adb':
            raise AssertionError('unexpected synthetic transport executable')
        return launch([sys.executable, script, *argv[1:]], *args, **kwargs)

    return synthetic


def main():
    fixture = os.environ.get('S22_TEST_ADB_SCRIPT')
    if not fixture or not Path(fixture).is_file():
        print('synthetic transport not configured', file=sys.stderr)
        return 2
    with patch('s22toolkit.device.subprocess.Popen', new=redirected_popen(fixture)):
        runpy.run_module('s22toolkit', run_name='__main__')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
