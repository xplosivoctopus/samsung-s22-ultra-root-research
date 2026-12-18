# Samsung Galaxy S22 Ultra Temporary Root Research

Temporary root was successfully demonstrated on a locked-bootloader U.S. Samsung Galaxy S22 Ultra (`SM-S908U`) running firmware `S908USQU8GYJ1`. Building on IonStack and KernelSU Next, Xplosiv Octopus adapted and validated the implementation for this specific firmware.

**The public rooting package has not been released.** This repository does not currently contain a rooting payload, firmware-specific exploit adaptation, KernelSU kernel module, or instructions for rooting an unrooted phone.

The repository currently provides the public research record and supporting diagnostics. Those tools are useful for compatibility review and validation, but they are not a rooting release.

[Release status](docs/temporary-root-release.md) · [Technical research](docs/research.md) · [XO project page](https://xplosivoctopus.com/projects/samsung-galaxy-s22-ultra-root-research/)

## Overview

The completed research demonstrated:

- temporary root with the bootloader locked;
- manual restoration of temporary root after a restart;
- KernelSU Next reporting Working;
- ordinary Android application access returning UID 0;
- authorization and revocation while SELinux was enforcing; and
- 133 matching module symbol-version CRC records, with no mismatches or missing entries in the preserved comparison.

These are results from the completed private research session. They do not mean that the current public repository can reproduce temporary root.

## Supported devices and firmware

| Field | Tested configuration |
| --- | --- |
| Device | Samsung Galaxy S22 Ultra |
| Model | SM-S908U |
| Region / CSC | United States / CHA |
| Firmware | S908USQU8GYJ1 |
| Android / One UI | 16 / 8 |
| Kernel | 5.10.236 |
| Bootloader | Revision 8, locked |
| Root result | Temporary managed root with KernelSU Next |

Compatibility with any other model, carrier configuration, firmware, kernel, or bootloader revision is unverified.

This project does not claim persistent root, bootloader unlock, carrier unlock, custom firmware installation, or support for other Galaxy S22 variants.

## Downloads and release status

### Temporary-root package

**Not released.**

There is currently no public rooting payload, installable root package, KernelSU module, or operational rooting procedure in this repository. Do not treat the diagnostic toolkit or historical screenshots as a rooting release.

The exact status and remaining private blockers are summarized in [Temporary-root release status](docs/temporary-root-release.md).

### Publicly available components

The repository currently provides source for:

- the `s22-toolkit` Python diagnostic and offline-analysis CLI;
- the standalone module ABI comparison utility;
- an experimental Android supported-`su` identity checker;
- synthetic tests;
- sanitized screenshots; and
- research, attribution, and release-status documentation.

The existing `v0.1.0-alpha` remains an unpublished draft. No wheel or APK download should be assumed to exist unless it is attached to a future reviewed release.

## Requirements

### Python toolkit

- Python 3.10 or newer
- no runtime Python dependencies outside the standard library
- ADB installed separately for the `device` and `root` commands
- an authorized device connection for device-connected diagnostics

### Android diagnostic application

Building the Android application requires separately installed Android SDK and JDK tools. The rebuilt application has not been installed or validated on a phone or emulator.

See [Android build documentation](docs/android.md) for exact requirements and verification limits.

## Installation and usage for released components

### Install the Python toolkit from source

```sh
git clone https://github.com/xplosivoctopus/samsung-s22-ultra-root-research.git
cd samsung-s22-ultra-root-research
python -m venv .venv
python -m pip install .
s22-toolkit --help
```

`python -m s22toolkit` provides the same command interface.

### Check an offline device profile

```sh
s22-toolkit profile \
  --input examples/sm-s908u-gyj1.json \
  --output profile-report.json
```

The included profile is historical reference data. A matching profile is not a new root result, hardware attestation, or guarantee of compatibility.

### Compare module ABI records offline

```sh
s22-toolkit abi \
  --module owned.ko \
  --image Image \
  --symbols owned-symbols.txt \
  --output abi-report.json
```

Inputs must be lawfully obtained by the user. Matching CRC records do not prove that a module is safe to load, correctly paired, or functional on a device.

### Collect device information

```sh
s22-toolkit device --output device-report.json
```

This command uses a fixed, privacy-minimized set of ADB queries. Review reports before sharing them.

### Diagnose an existing root environment

```sh
s22-toolkit root --output root-report.json
s22-toolkit root --request-root --output authorized-su-report.json
```

The default command does not request elevated access. `--request-root` asks an already installed root manager to run the constant command `id`. It cannot root an unrooted phone, install a manager, bypass authorization, load a module, or change security policy.

See [Python CLI](docs/cli.md) and [Report schema](docs/report-schema.md) for complete behavior.

### Build the Android diagnostic application

```sh
python android/build.py \
  --sdk-root "$ANDROID_SDK_ROOT" \
  --java-home "$JAVA_HOME" \
  --output "$BUILD_OUTPUT"
```

This is not a rooting application. It does not include a native payload, exploit, direct driver probe, network access, or automatic authorization. Read [Android identity diagnostic](docs/android.md) before building or signing it.

## Known limitations

- The temporary-root result was demonstrated on one device and one exact firmware configuration.
- Root did not survive a full restart automatically; restoration was manual.
- No statistical success rate or long-term stability result was established.
- No public package currently reproduces the demonstrated result.
- The exact paired KernelSU module is not reproducible from the currently available Samsung source and build metadata.
- The rebuilt Android diagnostic application has not been tested on a device or emulator.
- Host-side tests use synthetic inputs and substituted transports. They do not test rooting or contact a phone.
- ABI matches do not establish runtime safety, loadability, initialization, or application compatibility.
- Persistent root, bootloader unlock, carrier unlock, and custom firmware installation were not demonstrated.

## Recovery and troubleshooting

No public temporary-root installation or recovery procedure is available because the rooting package has not been released. The research documents are not operational rooting instructions.

For the public diagnostic tools:

- confirm that ADB is installed and available on your path;
- confirm that the phone has authorized the host;
- use `--serial` when selecting among multiple authorized devices;
- remember that `root --request-root` requires an already installed and compatible root manager;
- treat denial, timeout, unavailable `su`, or missing KernelSU indicators as unverified diagnostic outcomes rather than proof that a device is unrooted; and
- keep generated reports private until you have reviewed them.

Do not attach device identifiers, firmware images, signing keys, full system dumps, payloads, or confidential target information to public issues. See [Security and privacy](SECURITY.md).

## Screenshots

These captures document the completed research session. They are evidence of the demonstrated result, not proof that a public rooting package is available.

<details>
<summary>Show historical screenshots</summary>

### KernelSU Next working

![KernelSU Next reports Working](images/kernelsu-next-working.webp)

### Ordinary application root identity

![An ordinary Android application displays uid=0(root)](images/ordinary-app-root-identity.webp)

### Permission revoked

![The test application's Superuser permission is switched off](images/superuser-permission-revoked.webp)

The captures are genuine crops from the research session. The permission-off image records the final Manager state; separate testing established deny, allow, and deny-after-revocation behavior.

</details>

## Documentation

- [Temporary-root release status](docs/temporary-root-release.md)
- [Technical research](docs/research.md)
- [Python CLI](docs/cli.md)
- [Android identity diagnostic](docs/android.md)
- [Report schema](docs/report-schema.md)
- [Contributions and release scope](docs/contributions-and-release-scope.md)
- [Security and privacy](SECURITY.md)

The supporting diagnostics are included for compatibility review, validation, and future troubleshooting. They are not substitutes for the unreleased rooting package.

## Development

```sh
python -m unittest discover -s tests -p 'test_*.py' -v
python -m unittest discover -s android/tests -p 'test_*.py' -v
```

These tests use synthetic files and explicitly substituted transports. They do not validate a rooting implementation or test a physical device.

See [CONTRIBUTING.md](CONTRIBUTING.md) and [Release preparation](docs/release-process.md).

## Credits and licensing

Research and original tooling by **Xplosiv Octopus**, building on IonStack, KernelSU Next, and related upstream contributors.

The original vulnerability research and upstream implementations belong to their respective authors. [NOTICE](NOTICE) records the inspected source revisions and attribution. [Contributions and release scope](docs/contributions-and-release-scope.md) distinguishes original work, upstream work, and withheld components.

Original toolkit software is licensed under the MIT License. Original repository prose and eligible capture contributions are licensed under CC BY 4.0, excluding third-party rights. See [LICENSING.md](LICENSING.md).

AI assistance was used during development and documentation.
