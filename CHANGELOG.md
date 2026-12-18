# Changelog

## v0.1.0-alpha

Initial experimental software release of the existing research project.

### Added

- Installable, standard-library-runtime Python toolkit with `profile`, `device`, `root` and `abi` commands and versioned JSON reports.
- An allowlisted, read-only ADB adapter with opt-in existing-manager identity requests and redacted error reporting.
- Hardened ELF/module-version parsing based on the retained CRC comparison utility, with a source-compatible positional wrapper.
- Android supported-su identity diagnostic source, SDK-only build/signature verification scripts and host tests. No JNI, native driver probe, network permission or automated authorization changes.
- Regression tests, cross-platform Python CI, safe source/artifact packaging and checksum manifests.
- Build/usage instructions, contribution guidance and an explicit original/upstream/withheld contribution inventory.

### Preserved

- Historical research findings, exact upstream notices and the three authentic validation captures.
- MIT licensing for original software and CC BY 4.0 for original prose/capture contributions, without relicensing upstream implementations or depicted third-party interfaces.

### Known limitations

- Only the recorded SM-S908U / CHA / S908USQU8GYJ1 configuration has historical on-device research evidence. Current host tests are not new phone validation.
- The rebuilt diagnostic APK has not been installed, launched or tested on a phone or emulator. Host assertions and a valid APK signature do not establish manager/UI/lifecycle compatibility.
- ABI analysis supports the retained ELF64/table layout and caller-established symbol/Image correspondence. Matching CRCs do not prove runtime safety.
- Root access must already exist. No root installer, persistence, bootloader unlock, carrier unlock, proprietary firmware or exploit adaptation is included.
- Experimental signing is not a production update/signing lifecycle. Keep key recovery private.
