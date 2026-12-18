# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Xplosiv Octopus
"""Hardened derivative of tools/compare_module_crc.py's offline CRC algorithm.

Supports ELF64 LE AArch64 modversion records (64 bytes), direct 32-bit CRC
arrays and 12-byte relative export entries, not other kernel export layouts.
"""
import hashlib
import re
import struct


def _span(data, offset, size):
    if offset < 0 or size < 0 or offset > len(data) or size > len(data) - offset:
        raise ValueError('invalid_bounds')
    return data[offset:offset + size]


def _name(data, offset):
    if offset < 0 or offset >= len(data):
        raise ValueError('invalid_string_offset')
    end = data.find(b'\0', offset)
    if end < 0:
        raise ValueError('unterminated_string')
    try:
        return data[offset:end].decode('ascii')
    except UnicodeError:
        raise ValueError('invalid_string') from None


def section(data, target):
    if len(data) < 64 or data[:7] != b'\x7fELF\x02\x01\x01':
        raise ValueError('expected_elf64_le')
    if struct.unpack_from('<HHI', data, 16) != (1, 183, 1):
        raise ValueError('expected_aarch64_relocatable')
    shoff = struct.unpack_from('<Q', data, 40)[0]
    ehsize, _, _, shentsize, shnum, shstrndx = struct.unpack_from('<HHHHHH', data, 52)
    if ehsize != 64 or shentsize != 64 or not 0 < shstrndx < shnum or shoff < 64:
        raise ValueError('invalid_section_table')
    _span(data, shoff, shnum * shentsize)
    headers = [struct.unpack_from('<IIQQQQIIQQ', data, shoff + i * shentsize) for i in range(shnum)]
    names_hdr = headers[shstrndx]
    if names_hdr[1] != 3:
        raise ValueError('invalid_string_table')
    names = _span(data, names_hdr[4], names_hdr[5])
    matches = []
    for h in headers:
        name = _name(names, h[0])
        if h[1] != 8:
            _span(data, h[4], h[5])
        if name == target:
            if h[1] != 1:
                raise ValueError('invalid_section_type')
            matches.append(_span(data, h[4], h[5]))
    if len(matches) != 1:
        raise ValueError('missing_or_duplicate_section')
    return matches[0]


def compare(module, image, symbol_text):
    versions = section(module, '__versions')
    if not versions or len(versions) % 64:
        raise ValueError('invalid_modversion_record_size')
    requested = {}
    for i in range(0, len(versions), 64):
        crc = struct.unpack_from('<Q', versions, i)[0]
        name = _name(versions[i+8:i+64], 0)
        if not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_]{0,54}', name) or name in requested or crc > 0xffffffff:
            raise ValueError('invalid_modversion_record')
        requested[name] = crc
    if len(image) < 64 or image[56:60] != b'ARMd':
        raise ValueError('expected_arm64_image')
    image_size = struct.unpack_from('<Q', image, 16)[0]
    if image_size < 64:
        raise ValueError('invalid_image_size')
    # arm64 image_size is the effective memory footprint, including BSS; it
    # need not equal physical file length. Never read/fabricate memory-only data.
    image_bytes = image[:min(image_size, len(image))]
    mapping_names = {'_text'} | {
        prefix + suffix
        for prefix in ('__start___ksymtab', '__stop___ksymtab', '__start___kcrctab')
        for suffix in ('', '_gpl')
    }
    symbols = {}
    for line in symbol_text.splitlines():
        if not line.strip():
            continue
        f = line.split()
        if len(f) != 3 or not re.fullmatch(r'[0-9a-fA-F]{1,16}', f[0]) or len(f[1]) != 1:
            raise ValueError('invalid_symbol_listing')
        name = f[2]
        if name not in mapping_names and not name.startswith('__ksymtab_'):
            # Local/assembler kallsyms labels may repeat and need not be C names.
            # They have no role in the comparison and are deliberately not stored.
            continue
        if name.startswith('__ksymtab_') and not re.fullmatch(r'[A-Za-z_][A-Za-z0-9_.$]*', name[len('__ksymtab_'):]):
            raise ValueError('invalid_symbol_listing')
        if name in symbols:
            raise ValueError('duplicate_symbol')
        symbols[name] = int(f[0], 16)
    try:
        base = symbols['_text']
        image_exports = {}
        ranges = []
        for suffix in ('', '_gpl'):
            start = symbols['__start___ksymtab' + suffix]
            stop = symbols['__stop___ksymtab' + suffix]
            crc_start = symbols['__start___kcrctab' + suffix]
            if stop < start or (stop-start) % 12:
                raise ValueError('invalid_export_range')
            _span(image_bytes, start-base, stop-start)
            _span(image_bytes, crc_start-base, ((stop-start)//12)*4)
            if stop > start:
                ranges.append((start,stop))
            for key,address in symbols.items():
                if not key.startswith('__ksymtab_') or not start <= address < stop:
                    continue
                delta = address-start
                if delta % 12:
                    raise ValueError('unaligned_export')
                name = key[len('__ksymtab_'):]
                if name in image_exports:
                    raise ValueError('ambiguous_export')
                offset = crc_start-base+(delta//12)*4
                image_exports[name] = struct.unpack('<I',_span(image_bytes,offset,4))[0]
        if len(ranges) == 2 and max(ranges[0][0],ranges[1][0]) < min(ranges[0][1],ranges[1][1]):
            raise ValueError('overlapping_export_ranges')
    except KeyError:
        raise ValueError('missing_mapping_symbols') from None
    counts = dict(match=0, mismatch=0, missing=0)
    for name, crc in requested.items():
        status = 'missing' if name not in image_exports else 'match' if image_exports[name] == crc else 'mismatch'
        counts[status] += 1
    return {'status': 'mismatch' if counts['mismatch'] else 'unverified' if counts['missing'] else 'crc_match_only',
            'counts': counts,
            'input_sha256': {'module': hashlib.sha256(module).hexdigest(),
                             'image': hashlib.sha256(image).hexdigest(),
                             'symbols': hashlib.sha256(symbol_text.encode()).hexdigest()},
            'limitations': ['Caller must establish Image/symbol correspondence and supported table layout.',
                           'Missing exports are unverified; they may reside in other modules.',
                           'Matching CRCs do not establish runtime safety, loadability or root compatibility.']}
