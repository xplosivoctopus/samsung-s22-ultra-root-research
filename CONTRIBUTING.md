# Contributing

Contributions should improve the existing compatibility and diagnostic tools, not add a second rooting implementation.

## Development

Use Python 3.10 or newer. Runtime tools use the standard library; package-building requirements are declared in `pyproject.toml`.

```sh
python -m pip install .
python -m unittest discover -s tests -v
```

Android source and its SDK-only build instructions are in [android/](android/) and [docs/android.md](docs/android.md). No phone is needed for host-side tests or an APK build.

Write a regression test before changing parser, transport, privacy, compatibility or packaging behavior. Use small, clearly synthetic inputs. Test the actual CLI as well as library helpers. Keep optional device checks opt-in, read-only and separate from ordinary test runs.

## Reports and compatibility evidence

Report the tool version, operating system, command, sanitized output and expected result. Do not post serial numbers, IMEI, EID, ICCID, credentials, signing keys, firmware dumps or raw device logs. Use the fixed report schema rather than attaching a complete `getprop` or `dumpsys` dump.

A different model or firmware remains unverified until actual evidence supports it. A matching kernel label or CRC table is not proof of runtime safety. Label mocked transports, synthetic parser fixtures, build checks, emulator runs and physical-device observations separately.

## Security-sensitive work

Do not post working exploit payloads, firmware-specific privilege-escalation adaptations or authorization-bypass instructions in public issues or pull requests. Discuss security-sensitive proposals privately first; see [SECURITY.md](SECURITY.md). The current public release scope and intentionally withheld components are explained in [docs/contributions-and-release-scope.md](docs/contributions-and-release-scope.md).

## Licensing

Original toolkit software is MIT-licensed. Original prose and capture contributions are CC BY 4.0. Preserve notices and identify third-party material before proposing it; do not copy upstream GPL/Apache code into the original-code license scope without a file-level review. See [LICENSING.md](LICENSING.md).
