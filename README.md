# Galaxy S22 Ultra Root Research Toolkit

A small toolkit for identifying firmware configurations, comparing kernel/module ABI data and diagnosing an **existing, authorized root environment**. It includes a Python CLI and a buildable Android identity-check app.

The toolkit does not root, flash or unlock a phone. The firmware-specific exploit adaptation is [explicitly outside this release](docs/contributions-and-release-scope.md); this is a functional diagnostic subset, not the entire original workspace.

[Project page](https://xplosivoctopus.com/projects/samsung-galaxy-s22-ultra-root-research/) · [CLI reference](docs/cli.md) · [Android build](docs/android.md) · [Research](docs/research.md)

## What you can use

- **Firmware/profile checks:** compare a small configuration record with the historical SM-S908U profile; missing or different values remain unverified.
- **Read-only ADB capture:** collect allowlisted configuration fields without serial numbers, account data or complete system dumps.
- **Root diagnostics:** observe identity, SELinux state and a KernelSU directory indicator. An optional explicit `su -c id` request uses an already installed root manager; it does not bypass authorization.
- **Offline ABI comparison:** compare module symbol-version CRCs with an already-possessed ARM64 Image and matching symbol listing, using the hardened original utility.
- **Android diagnostic:** make a user-initiated supported-su identity request, display a minimal result and observe manual permission changes. No network permission, direct-driver probe or automatic policy change.
- **Versioned reports and release tooling:** machine-readable, privacy-minimized reports; reproducible source archives; artifact/checksum manifests.

## Install the Python tools

Python **3.10+** is required. Runtime code uses only the standard library; building from source uses setuptools as declared in `pyproject.toml`. ADB is needed only for the device-connected commands and must be installed separately.

```sh
git clone https://github.com/xplosivoctopus/samsung-s22-ultra-root-research.git
cd samsung-s22-ultra-root-research
python -m venv .venv
```

Activate the environment with `. .venv/bin/activate` on Linux/macOS or `.venv\Scripts\Activate.ps1` in PowerShell, then:

```sh
python -m pip install .
s22-toolkit --help
```

`python -m s22toolkit` is equivalent. Published binaries, when available, appear under [Releases](https://github.com/xplosivoctopus/samsung-s22-ultra-root-research/releases); a draft is not a public download. Source builds are available directly from this checkout.

## Quick start

The checked-in example describes the historical configuration. It is a **reference input**, not a newly captured observation:

```sh
s22-toolkit profile --input examples/sm-s908u-gyj1.json --output profile-report.json
```

For offline ABI comparison, supply your own compatible files; no firmware, modules or symbol dumps are distributed:

```sh
s22-toolkit abi --module owned.ko --image Image --symbols owned-symbols.txt --output abi-report.json
```

The original positional entry point remains available:

```sh
python tools/compare_module_crc.py owned.ko Image owned-symbols.txt --output abi-report.json
```

<details>
<summary>Read-only checks on an already-authorized device</summary>

```sh
s22-toolkit device --output device-report.json
s22-toolkit root --output root-report.json
```

The default root check does **not** request root. To make an explicit identity request through an existing root manager:

```sh
s22-toolkit root --request-root --output authorized-su-report.json
```

An existing manager may prompt for permission. To compare authorization states, manually grant or revoke the diagnostic application's access in that manager and repeat its check; the toolkit never changes the policy for you. Reports are not a security attestation. Review them before sharing. See [report fields](docs/report-schema.md) and [security guidance](SECURITY.md).

</details>

## Android application

The source is in `android/`. It builds with **Python 3.10+, a full JDK, Android SDK Build Tools 36.0.0 and the documented SDK platform**. No Gradle, Maven, native library or third-party Android UI dependency is needed.

```sh
python android/build.py --sdk-root "$ANDROID_SDK_ROOT" --java-home "$JAVA_HOME" --output "$BUILD_OUTPUT"
```

`BUILD_OUTPUT` must be a new directory outside the checkout and toolchains. Signing, Windows commands, exact exercised tool versions and host tests are documented in [docs/android.md](docs/android.md).

**The rebuilt app has not been installed or tested on a phone or emulator.** Its build, manifest, signature and host-side behavior were checked separately from the older application's historical device results.

## Tested device

Historical on-device research used one handset:

| Field | Configuration |
| --- | --- |
| Device | Samsung Galaxy S22 Ultra |
| Model / region / CSC | SM-S908U / United States / CHA |
| Firmware | S908USQU8GYJ1 |
| Android / One UI | 16 / 8 |
| Kernel | 5.10.236 |
| Bootloader | Revision 8, locked |
| Observed root | Temporary managed root through adapted IonStack and KernelSU Next |

Other configurations are **unverified**. A profile match does not prove root availability. Persistent root, bootloader unlocking and carrier unlocking were not achieved. CRC matches are interface observations, not proof of safe loading or runtime stability.

The original investigation found all **133 module symbol-version CRCs matching**, demonstrated an ordinary app returning UID 0, checked separate deny/allow/deny authorization behavior while SELinux was enforcing, and restored temporary root after a restart. Details and unresolved observations belong to [the research record](docs/research.md).

<details>
<summary>Historical validation screenshots — original research app, not the rebuilt APK</summary>

### KernelSU Next working

![KernelSU Next reports Working](images/kernelsu-next-working.webp)

### Ordinary application root identity

![An ordinary Android app displays uid=0(root)](images/ordinary-app-root-identity.webp)

### Permission revoked

![The test app's Superuser permission is switched off](images/superuser-permission-revoked.webp)

These are genuine cropped captures from the completed research session. The final image shows policy UI state; deny/allow/deny behavior was checked separately.

</details>

## Troubleshooting

- **Exit 3 / unverified:** missing configuration, a different firmware, denied/unavailable ADB or an inconclusive identity/CRC result. Read the report; do not treat it as proof the device is unrootable.
- **Exit 2 / invalid input:** check the documented schema, local files and report destination. Raw input and transport errors are deliberately redacted.
- **ADB selection error:** authorize the intended device normally. If multiple devices are connected, use the local `--serial` selector; it is not included in reports.
- **CRC format rejection:** the tool supports the retained ELF64/table layout, not every kernel encoding or compressed Image. Establish symbol/Image correspondence yourself.
- **Android build failure:** confirm the exact installed SDK/JDK paths and choose a fresh output directory. A signed artifact still does not establish runtime compatibility.

## Development and contributions

```sh
python -m unittest discover -s tests -v
python -m unittest discover -s android/tests -p 'test_*.py' -v
```

Install the package first, or use `PYTHONPATH=src` for source-level Python tests. Java host tests and APK verification require the documented JDK/SDK. Tests use synthetic files and fake transports, never a phone. See [CONTRIBUTING.md](CONTRIBUTING.md), [CHANGELOG.md](CHANGELOG.md) and [release preparation](docs/release-process.md).

## Credits and licensing

By **Xplosiv Octopus**, building on IonStack, KernelSU Next and their contributors. [NOTICE](NOTICE) preserves source revisions and upstream attribution. [The contribution ledger](docs/contributions-and-release-scope.md) distinguishes original work, upstream dependencies and intentionally withheld components.

Original toolkit software is **MIT-licensed**. Original prose and capture contributions are **CC BY 4.0**, with third-party rights excluded; see [LICENSING.md](LICENSING.md).

I used AI assistance during development and documentation.
