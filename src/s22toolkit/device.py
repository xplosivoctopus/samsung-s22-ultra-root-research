"""Fixed read-only ADB observations. No remote command API."""
import re
import subprocess
import threading
import time
from .profile import normalize, assess

PROPERTIES = {
    'model': 'ro.product.model', 'csc': 'ro.csc.sales_code',
    'firmware': 'ro.bootloader', 'android': 'ro.build.version.release',
    'one_ui': 'ro.build.version.oneui', 'flash_locked': 'ro.boot.flash.locked',
    'device_state': 'ro.boot.vbmeta.device_state',
    'verified_boot': 'ro.boot.verifiedbootstate',
    'security_patch': 'ro.build.version.security_patch',
}
COMMANDS = {('getprop', p) for p in PROPERTIES.values()} | {
    ('uname', '-r'), ('id',), ('getenforce',), ('test', '-d', '/sys/kernel/ksu'), ('su', '-c', 'id')}

ADB_TIMEOUT_SECONDS = 15
MAX_STDOUT_BYTES = 4096


def _bounded_capture(argv):
    """Drain at most cap+1 stdout bytes, discard stderr, kill/reap on failure.

    A pipe-reader thread works with both Windows and POSIX subprocess pipes;
    no selectors, shell interpretation or unbounded communicate/read is used.
    """
    deadline = time.monotonic() + ADB_TIMEOUT_SECONDS
    process = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                               stderr=subprocess.DEVNULL, bufsize=0)
    output = bytearray()
    finished = threading.Event()
    read_failed = []

    def read_stdout():
        try:
            while len(output) <= MAX_STDOUT_BYTES:
                chunk = process.stdout.read(MAX_STDOUT_BYTES + 1 - len(output))
                if not chunk:
                    break
                output.extend(chunk)
                if len(output) > MAX_STDOUT_BYTES:
                    break
        except OSError:
            read_failed.append(True)
        finally:
            finished.set()

    reader = threading.Thread(target=read_stdout, daemon=True)
    reader.start()
    try:
        if not finished.wait(max(0, deadline - time.monotonic())):
            raise subprocess.TimeoutExpired(argv, ADB_TIMEOUT_SECONDS)
        if read_failed or len(output) > MAX_STDOUT_BYTES:
            return None, None
        process.wait(timeout=max(0, deadline - time.monotonic()))
        return process.returncode, bytes(output)
    finally:
        if process.poll() is None:
            try:
                process.kill()
            except ProcessLookupError:
                pass
        process.wait()
        # The direct child is reaped before closing its pipe. The join is bounded
        # even if an unexpected descendant inherited a write handle.
        reader.join(timeout=1)
        process.stdout.close()


class _Transport:
    def __init__(self, serial):
        if serial is not None and not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}', serial):
            raise ValueError('invalid_selector')
        self.prefix = ['adb'] + (['-s', serial] if serial else []) + ['shell']
        self.errors = []

    def read(self, command):
        if command not in COMMANDS:
            raise ValueError('unsupported_command')
        try:
            returncode, stdout = _bounded_capture(self.prefix + list(command))
        except (OSError, subprocess.TimeoutExpired):
            self.errors.append('adb_unavailable_or_timeout')
            return None
        if stdout is None:
            self.errors.append('adb_command_failed')
            return None
        if command[0] == 'test' and returncode == 1:
            return False
        if returncode != 0:
            self.errors.append('adb_command_failed')
            return None
        if command[0] == 'test':
            return True
        text = stdout.decode('utf-8', errors='replace')
        # Remove one normal line terminator only, never arbitrary control bytes
        # or repeated blank records that identity validation must see.
        if text.endswith('\r\n'):
            return text[:-2]
        return text[:-1] if text.endswith('\n') else text

def capture_device(serial=None):
    t = _Transport(serial)
    observations = {}
    for key, prop in PROPERTIES.items():
        value = t.read(('getprop', prop))
        if not value:
            continue
        if key == 'one_ui':
            value = {'80000': '8'}.get(value, '')
        try:
            observations.update(normalize({key: value}))
        except ValueError:
            t.errors.append('invalid_observation')
    kernel = t.read(('uname', '-r'))
    match = re.fullmatch(r'([0-9]{1,2}\.[0-9]{1,3}\.[0-9]{1,3})(?:-[A-Za-z0-9_.+-]{1,160})?', kernel or '')
    if match:
        observations['kernel'] = match[1]
    elif kernel:
        t.errors.append('invalid_observation')
    # CHA is the US sales configuration, not a physical-location assertion.
    if observations.get('csc') == 'CHA':
        observations['region'] = 'US'
    result = assess(observations)
    return {'status': result['status'] if not t.errors else 'unverified',
            'assessment': result, 'errors': sorted(set(t.errors))}

def _uid_zero(value):
    if not isinstance(value, str) or not value or len(value) > MAX_STDOUT_BYTES:
        return None
    if any(ord(c) < 32 or ord(c) > 126 for c in value):
        return None
    number = r'(?:0|[1-9][0-9]{0,9})'
    identity = number + r'(?:\([A-Za-z_][A-Za-z0-9_.-]*\))?'
    match = re.fullmatch(
        r'uid=(?P<uid>' + identity + r') gid=(?P<gid>' + identity + r')'
        r'(?: groups=(?P<groups>' + identity + r'(?:,' + identity + r')*))?'
        r'(?: context=[A-Za-z0-9_.:-]+(?:,[A-Za-z0-9_.:-]+)*)?', value)
    if not match:
        return None
    tokens = [match['uid'], match['gid']] + (match['groups'].split(',') if match['groups'] else [])
    numbers = [int(token.split('(', 1)[0]) for token in tokens]
    if any(n > 0xffffffff for n in numbers):
        return None
    return numbers[0] == 0

def capture_root(serial=None, request_root=False):
    t = _Transport(serial)
    ordinary = _uid_zero(t.read(('id',)))
    mode = t.read(('getenforce',))
    mode = mode.lower() if mode in ('Enforcing', 'Permissive', 'Disabled') else None
    indicator = t.read(('test', '-d', '/sys/kernel/ksu'))
    authorized = _uid_zero(t.read(('su', '-c', 'id'))) if request_root else None
    if ordinary is None or mode is None or (request_root and authorized is None):
        t.errors.append('identity_or_state_unverified')
    return {'status': 'unverified' if t.errors else 'observed',
            'ordinary_uid_zero': ordinary, 'selinux': mode,
            'kernelsu_indicator': indicator, 'root_requested': request_root,
            'authorized_su_uid_zero': authorized, 'errors': sorted(set(t.errors)),
            'limitations': ['Indicators and identity are observations, not attestation.',
                           'KernelSU directory presence does not prove active management.',
                           'No root acquisition or persistence test is performed.']}
