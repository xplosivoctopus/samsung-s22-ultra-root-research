#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
# Copyright (c) 2026 Xplosiv Octopus
"""Package a clean committed checkout and separately reviewed build artifacts."""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import subprocess
import sys
import time
import zipfile

VERSION = "v0.1.0-alpha"
PROHIBITED_SUFFIXES = {".jks", ".keystore", ".key", ".pem", ".p12", ".pfx", ".img", ".ko", ".bin", ".db"}
SECRET_PATTERNS = (
    re.compile(rb"-----BEGIN [A-Z ]*PRIVATE" + rb" KEY-----"),
    re.compile(rb"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{30,})"),
)
MAX_SOURCE_FILE = 16 * 1024 * 1024
MAX_ARTIFACT = 64 * 1024 * 1024


def git(source, *args):
    result = subprocess.run(["git", "-C", str(source), *args], capture_output=True, timeout=30,
                            env=dict(os.environ, GIT_OPTIONAL_LOCKS="0"))
    if result.returncode:
        raise ValueError("unable to inspect committed source")
    return result.stdout


def safe_name(name):
    path = PurePosixPath(name)
    return (not path.is_absolute() and ".." not in path.parts and "\\" not in name
            and ":" not in name and all(part not in {"", ".git"} for part in path.parts))


def inspect_bytes(name, data):
    if Path(name).suffix.lower() in PROHIBITED_SUFFIXES or Path(name).name == ".env":
        raise ValueError("prohibited source or artifact member")
    if any(pattern.search(data) for pattern in SECRET_PATTERNS):
        raise ValueError("prohibited private credential material")


def source_files(source, expect_commit):
    actual = git(source, "rev-parse", "--show-toplevel").decode().strip()
    if Path(actual).resolve() != source:
        raise ValueError("source must be the checkout root")
    if git(source, "status", "--porcelain", "--untracked-files=no").strip():
        raise ValueError("a clean committed source tree is required")
    commit = git(source, "rev-parse", "HEAD").decode().strip()
    if expect_commit and commit != expect_commit:
        raise ValueError("source commit changed")
    epoch = int(git(source, "show", "-s", "--format=%ct", "HEAD").strip())
    files = {}
    for entry in git(source, "ls-tree", "-r", "-z", "HEAD").split(b"\0"):
        if not entry:
            continue
        meta, raw_name = entry.split(b"\t", 1)
        mode, kind, object_id = meta.decode().split()
        name = raw_name.decode("utf-8")
        if mode not in {"100644", "100755"} or kind != "blob" or not safe_name(name):
            raise ValueError("prohibited non-regular source member")
        data = git(source, "cat-file", "blob", object_id)
        if len(data) > MAX_SOURCE_FILE:
            raise ValueError("source member exceeds release size limit")
        inspect_bytes(name, data)
        files[name] = (data, int(mode, 8) & 0o777)
    return commit, epoch, files


def checked_artifact(path, suffix):
    if path.is_symlink() or not path.is_file() or path.suffix.lower() != suffix:
        raise ValueError("invalid artifact input")
    if path.stat().st_size > MAX_ARTIFACT:
        raise ValueError("artifact exceeds release size limit")
    data = path.read_bytes()
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            total = 0
            seen = set()
            for member in archive.infolist():
                if (not safe_name(member.filename) or member.filename in seen
                        or stat.S_ISLNK(member.external_attr >> 16)):
                    raise ValueError("unsafe archive member")
                seen.add(member.filename)
                total += member.file_size
                if total > MAX_ARTIFACT:
                    raise ValueError("unsafe archive expansion")
                if not member.is_dir():
                    inspect_bytes(member.filename, archive.read(member))
            if archive.testzip() is not None:
                raise ValueError("unsafe archive checksum")
    except zipfile.BadZipFile as exc:
        raise ValueError("unsafe archive input") from exc
    return data


def source_zip(files, commit, epoch):
    stream = io.BytesIO()
    manifest = {"commit": commit, "files": {name: hashlib.sha256(data).hexdigest()
                                             for name, (data, _) in sorted(files.items())}}
    members = dict(files)
    if "SOURCE-MANIFEST.json" in members:
        raise ValueError("reserved source manifest filename")
    members["SOURCE-MANIFEST.json"] = ((json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode(), 0o644)
    stamp = time.gmtime(max(epoch, 315532800))[:6]
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, (data, mode) in sorted(members.items()):
            info = zipfile.ZipInfo("samsung-s22-ultra-root-research-" + VERSION + "/" + name, stamp)
            info.external_attr = (stat.S_IFREG | mode) << 16
            info.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(info, data)
    return stream.getvalue()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--output", type=Path, required=True, help="new directory outside the source checkout")
    parser.add_argument("--expect-commit", help="refuse source drift from this exact commit")
    parser.add_argument("--wheel", type=Path, help="reviewed wheel to include unchanged")
    parser.add_argument("--apk", type=Path, help="reviewed signed diagnostic APK to include unchanged")
    args = parser.parse_args(argv)
    try:
        source = args.source.resolve()
        output = args.output.resolve()
        if output == source or source in output.parents:
            raise ValueError("output must be outside the source checkout")
        if args.output.is_symlink() or output.exists():
            raise ValueError("output already exists or is a symlink")
        commit, epoch, files = source_files(source, args.expect_commit)
        notes = files.get("CHANGELOG.md", (b"", 0))[0].decode("utf-8")
        marker = re.search(r"(?m)^##\s+\[?v?0\.1\.0-alpha\]?[^\n]*\n", notes)
        if marker is None:
            raise ValueError("release notes for this version are required")
        body = notes[marker.end():]
        end = re.search(r"(?m)^##\s", body)
        if end:
            body = body[:end.start()]
        payloads = {
            "samsung-s22-ultra-root-research-" + VERSION + "-source.zip": source_zip(files, commit, epoch),
            "RELEASE-NOTES.md": ("# " + VERSION + "\n\n" + body.strip() + "\n").encode(),
        }
        if args.wheel:
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{1,180}\.whl", args.wheel.name):
                raise ValueError("invalid wheel filename")
            payloads[args.wheel.name] = checked_artifact(args.wheel, ".whl")
        if args.apk:
            payloads["xo-root-diagnostics-" + VERSION + ".apk"] = checked_artifact(args.apk, ".apk")
        manifest = {
            "version": VERSION, "commit": commit,
            "device_testing_performed": False,
            "android_artifact_included": args.apk is not None,
            "python_wheel_included": args.wheel is not None,
            "artifact_validation_scope": "Archive/path/credential checks only; build and signature evidence are separate.",
            "artifacts": {name: {"sha256": hashlib.sha256(data).hexdigest(), "bytes": len(data)}
                          for name, data in sorted(payloads.items())},
        }
        payloads["release-manifest.json"] = (json.dumps(manifest, indent=2, sort_keys=True) + "\n").encode()
        payloads["SHA256SUMS"] = "".join(hashlib.sha256(data).hexdigest() + "  " + name + "\n"
                                         for name, data in sorted(payloads.items())).encode()
        output.mkdir(parents=True)
        for name, data in payloads.items():
            (output / name).write_bytes(data)
        print(json.dumps({"version": VERSION, "commit": commit, "files": sorted(payloads)}))
        return 0
    except (ValueError, OSError, UnicodeError, subprocess.SubprocessError) as exc:
        message = str(exc) if isinstance(exc, ValueError) else "unable to package release; inspect local inputs and tools"
        print("error: " + message, file=sys.stderr)
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
