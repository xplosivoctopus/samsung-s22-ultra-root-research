# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Xplosiv Octopus

"""Compare ELF64 module version CRCs with exports in a local ARM64 Image.

Offline and standard-library-only. Requires a matching symbol listing and the
studied export-table layout; symbol/Image correspondence is not verified here.
"""

import argparse
import json
import struct
from pathlib import Path


def section(data: bytes, target: str) -> bytes:
    if data[:4] != b"\x7fELF" or data[4:6] != b"\x02\x01":
        raise ValueError("expected little-endian ELF64")
    shoff = struct.unpack_from("<Q", data, 0x28)[0]
    shentsize, shnum, shstrndx = struct.unpack_from("<HHH", data, 0x3A)
    headers = [struct.unpack_from("<IIQQQQIIQQ", data, shoff + i * shentsize)
               for i in range(shnum)]
    names_hdr = headers[shstrndx]
    names = data[names_hdr[4]:names_hdr[4] + names_hdr[5]]
    for h in headers:
        start = h[0]
        name = names[start:names.find(b"\0", start)].decode()
        if name == target:
            return data[h[4]:h[4] + h[5]]
    raise ValueError(f"missing section {target}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("module", type=Path)
    ap.add_argument("image", type=Path)
    ap.add_argument("kallsyms", type=Path)
    ap.add_argument("--output", type=Path)
    args = ap.parse_args()
    mod = args.module.read_bytes()
    image = args.image.read_bytes()
    if image[0x38:0x3c] != b"ARMd":
        raise ValueError("not an ARM64 Image")
    info = dict(x.split("=", 1) for x in section(mod, ".modinfo").decode(errors="replace").strip("\0").split("\0") if "=" in x)
    versions = section(mod, "__versions")
    if len(versions) % 64:
        raise ValueError("unexpected modversion_info record size")
    requested = {}
    for i in range(0, len(versions), 64):
        crc = struct.unpack_from("<Q", versions, i)[0]
        name = versions[i+8:i+64].split(b"\0", 1)[0].decode()
        requested[name] = crc

    symbols = {}
    for line in args.kallsyms.read_text().splitlines():
        fields = line.split()
        if len(fields) >= 3:
            symbols[fields[2]] = int(fields[0], 16)
    base = symbols["_text"]
    image_exports = {}
    for kind, suffix in (("normal", ""), ("gpl", "_gpl")):
        sym_start = symbols["__start___ksymtab" + suffix]
        sym_stop = symbols["__stop___ksymtab" + suffix]
        crc_start = symbols["__start___kcrctab" + suffix]
        for key, address in symbols.items():
            if not key.startswith("__ksymtab_") or not sym_start <= address < sym_stop:
                continue
            delta = address - sym_start
            if delta % 12:
                raise ValueError(f"unaligned ksymtab entry {key}")
            crc_addr = crc_start + (delta // 12) * 4
            offset = crc_addr - base
            if offset < 0 or offset + 4 > len(image):
                raise ValueError(f"CRC outside Image for {key}")
            image_exports[key[len("__ksymtab_"):]] = {
                "crc": struct.unpack_from("<I", image, offset)[0],
                "export": kind,
            }

    rows = []
    for name, module_crc in requested.items():
        stock = image_exports.get(name)
        rows.append({
            "symbol": name,
            "module_crc": f"0x{module_crc:08x}",
            "image_crc": None if stock is None else f"0x{stock['crc']:08x}",
            "export": None if stock is None else stock["export"],
            "status": "not_in_image" if stock is None else "match" if module_crc == stock["crc"] else "mismatch",
        })
    result = {
        "module_vermagic": info.get("vermagic"),
        "module_license": info.get("license"),
        "image_base": f"0x{base:x}",
        "image_sha256_not_computed": "Use Get-FileHash or sha256sum on the input files",
        "counts": {status: sum(r["status"] == status for r in rows)
                   for status in ("match", "mismatch", "not_in_image")},
        "symbols": rows,
    }
    output = json.dumps(result, indent=2)
    if args.output:
        args.output.write_text(output + "\n")
    print(json.dumps(result["counts"]))
    for row in rows:
        if row["status"] != "match":
            print(row)


if __name__ == "__main__":
    main()
