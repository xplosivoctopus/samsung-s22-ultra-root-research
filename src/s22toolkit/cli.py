"""Fixed-command CLI with redacted failures and minimal versioned reports."""
import argparse
import json
from pathlib import Path
import sys
from . import __version__
from .profile import assess
from .device import capture_device, capture_root
from .crc import compare

class Parser(argparse.ArgumentParser):
    def error(self, message):
        self.exit(2, 's22-toolkit: invalid arguments; use --help\n')

def _json_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError('duplicate_json_key')
        result[key] = value
    return result

def _read(path, limit):
    with path.open('rb') as f:
        value = f.read(limit + 1)
    if len(value) > limit:
        raise ValueError('input_too_large')
    return value

def main(argv=None):
    parser = Parser(prog='s22-toolkit', description='Offline CRC/profile checks and authorized read-only ADB observations. No root acquisition.')
    parser.add_argument('--version', action='version', version=__version__)
    sub = parser.add_subparsers(dest='command', required=True)
    profile = sub.add_parser('profile', help='Assess sanitized offline JSON against a historical profile')
    profile.add_argument('--input', type=Path, required=True)
    device = sub.add_parser('device', help='Capture fixed public properties with authorized ADB')
    root = sub.add_parser('root', help='Observe identity, SELinux and KernelSU directory indicator')
    for p in (device, root):
        p.add_argument('--serial', help='Local ADB selector; never stored in reports')
    root.add_argument('--request-root', action='store_true', help='Explicitly request standard su -c id in an already-rooted authorized environment; may prompt for consent')
    abi = sub.add_parser('abi', help='Compare already-possessed module/Image/symbol files offline')
    for name in ('module', 'image', 'symbols'):
        abi.add_argument('--' + name, type=Path, required=True)
    for p in (profile, device, root, abi):
        p.add_argument('--output', type=Path, required=p in (device, root), help='Write minimal JSON report (existing output is replaced)')
    args = parser.parse_args(argv)
    try:
        inputs = [getattr(args, key) for key in ('input', 'module', 'image', 'symbols') if hasattr(args, key)]
        # Python 3.10 raises RuntimeError for symlink loops here, unlike newer
        # pathlib versions. Translate only this path-boundary exception.
        try:
            aliases_input = args.output and any(args.output.resolve() == p.resolve() or (args.output.exists() and p.exists() and args.output.samefile(p)) for p in inputs)
        except RuntimeError:
            raise ValueError('invalid_path_resolution') from None
        if aliases_input:
            raise ValueError('output_is_input')
        if args.command == 'profile':
            result = assess(json.loads(_read(args.input, 16384), object_pairs_hook=_json_object))
        elif args.command == 'device':
            result = capture_device(args.serial)
        elif args.command == 'root':
            result = capture_root(args.serial, args.request_root)
        else:
            result = compare(_read(args.module, 64*1024*1024), _read(args.image, 512*1024*1024), _read(args.symbols, 64*1024*1024).decode('ascii'))
        report = {'schema_version': 1, 'tool_version': __version__, 'command': args.command, 'result': result}
        encoded = json.dumps(report, indent=2, sort_keys=True) + '\n'
        if args.output:
            args.output.write_text(encoded, encoding='utf-8')
            print(args.command + ': ' + result['status'])
            if 'counts' in result:
                print(json.dumps(result['counts'], sort_keys=True))
        else:
            print(encoded, end='')
        return 3 if result['status'] in ('unverified', 'mismatch') else 0
    except (OSError, ValueError, UnicodeError, OverflowError, RecursionError):
        print('s22-toolkit: invalid input, unavailable file, or report write failed; details redacted', file=sys.stderr)
        return 2
