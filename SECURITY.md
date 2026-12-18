# Security and privacy

The project is working toward a reviewed temporary-root release for one exact firmware configuration. The current public code remains supporting diagnostics only: it analyzes local inputs and diagnoses an existing, user-authorized root environment. It does not acquire root, flash firmware, unlock a bootloader, or change SELinux policy. The optional ordinary `su` identity check is an explicit request to an already installed root manager, not an exploit or authorization bypass.

## Reporting

Use the [XO contact page](https://xplosivoctopus.com/contact/) for an exposed secret, personal identifier or security-sensitive defect. Do not repeat it in a public issue. Report upstream vulnerabilities through the relevant upstream maintainer's published security channel where available.

Ordinary issues may contain minimal sanitized reports and synthetic reproductions. Never attach device serials, IMEI, EID, ICCID, credentials, signing keys, complete system/radio dumps, firmware images or working privilege-escalation payloads.

## Trust boundaries

- Treat firmware, modules and symbol listings as untrusted files. The ABI parser checks its supported format, but a compatibility result is not a runtime security guarantee.
- Device capture uses an allowlist of configuration fields, not a complete diagnostic dump. Review every report before sharing; do not add unrelated local information.
- Root requests should be limited to the diagnostic task and revoked in the root manager when finished. The toolkit does not edit authorization policy automatically.
- Build signing material stays outside version control and release assets. An experimental diagnostic APK is not proof of a production signing or update lifecycle.
- Automated host tests, APK builds and signature checks are separate from physical-device testing. New build artifacts must not inherit claims from an older diagnostic build merely because the source is related.

Firmware-specific adaptations and direct privileged-driver probes remain outside the public repository while private release review and upstream coordination are pending. Their disposition and original contributions are documented in [the release-scope inventory](docs/contributions-and-release-scope.md), and the concrete gates are tracked in [Temporary-root release status](docs/temporary-root-release.md). Do not post target profiles, offsets, patches, payloads, firmware-derived data, crash logs, or operational reproduction steps in public issues. This project does not claim discovery of the upstream vulnerability.