# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Xplosiv Octopus
"""Legacy positional source-checkout interface to the retained CRC algorithm.

The original ELF64 __versions (64-byte records), 12-byte export stride and
32-bit CRC comparison are retained in s22toolkit.crc with bounds validation.
Reports intentionally omit raw symbol names, metadata strings and addresses.
"""
import sys
from pathlib import Path

# Source-checkout execution without requiring installation.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))
from s22toolkit.crc import section  # retained import interface
from s22toolkit.cli import main as toolkit_main


def main():
    import argparse
    from s22toolkit.cli import Parser
    parser = Parser(description=__doc__)
    parser.add_argument('module')
    parser.add_argument('image')
    parser.add_argument('kallsyms', help='Already-possessed local symbol listing; never captured from a phone')
    parser.add_argument('--output')
    args = parser.parse_args()
    argv = ['abi', '--module', args.module, '--image', args.image, '--symbols', args.kallsyms]
    if args.output:
        argv += ['--output', args.output]
    return toolkit_main(argv)


if __name__ == '__main__':
    raise SystemExit(main())
