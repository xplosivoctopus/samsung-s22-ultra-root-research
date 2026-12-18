# Galaxy S22 Ultra Temporary Root Research

This project is working toward a usable open source **temporary root** solution for the United States Samsung Galaxy S22 Ultra. The **primary objective** is for an authorized owner to connect a supported, previously unrooted device, establish temporary root, initialize managed superuser access through KernelSU Next, verify the result, and understand how to return safely to the original unrooted state.

The original research achieved temporary managed root on one locked-bootloader SM-S908U running `S908USQU8GYJ1`. The repository does not yet provide a public root-acquisition package. Two private clean rebuilds of the corrected IonStack adaptation were byte-identical to each other and to the historical successful artifacts, closing its source-to-binary provenance gap. The adaptation still remains under private security, redistribution, and upstream-coordination review, and the exact paired KernelSU module is not reproducible from the currently available Samsung source metadata. The central release criterion is therefore **not satisfied** by the current public code.

The existing v0.1.0-alpha remains an unpublished draft. It preserves useful **supporting tools**—firmware/profile checks, offline ABI comparison, existing-root diagnostics, an Android identity-check app, tests, screenshots, and research documentation—but those tools are not the product goal. Existing-root diagnostics do not satisfy the requirement to root a previously unrooted supported device.

[Temporary-root release status](docs/temporary-root-release.md) · [Project page](https://xplosivoctopus.com/projects/samsung-galaxy-s22-ultra-root-research/) · [Research record](docs/research.md) · [Contribution ledger](docs/contributions-and-release-scope.md)

## Initial supported configuration

| Field | Configuration |
| --- | --- |
| Device | Samsung Galaxy S22 Ultra |
| Model / region / CSC | SM-S908U / United States / CHA |
| Firmware | S908USQU8GYJ1 |
| Android / One UI | 16 / 8 |
| Kernel | 5.10.236 |
| Bootloader | Revision 8, locked |
| Intended release | Temporary root with KernelSU Next managed superuser access |

Compatibility outside this exact configuration is unverified and is not part of the first rooting release.

## What was demonstrated

The completed private research recorded:

- a firmware-specific adaptation of existing IonStack work;
- temporary root on the supported configuration;
- restoration of temporary root after a restart, performed manually rather than automatically;
- all **133** compared module symbol-version CRCs matching the installed kernel;
- KernelSU Next reporting Working;
- ordinary Android application access returning UID 0;
- application authorization and revocation while SELinux was enforcing.

These are historical observations from the completed research session. They do not establish that a public package can currently reproduce the result. See [the technical research record](docs/research.md).

## Temporary-root release work

The current release effort is limited to turning the previously successful implementation into a responsible, reproducible package. It is not an effort to discover another vulnerability or broaden the target set.

Before a rooting release can be published, the project must establish:

1. a reviewed distribution decision for the firmware-specific IonStack adaptation;
2. appropriate private coordination with upstream maintainers;
3. a publishable build process derived from the verified private IonStack reconstruction, without proprietary firmware inputs or confidential target material;
4. a verified KernelSU Next integration and provenance for every shipped component;
5. an owner-approved device-validation run on the exact supported configuration;
6. recovery and troubleshooting instructions grounded in that validation;
7. an independent security, privacy, licensing, and factual review of the final package.

No rooting payload, target adaptation, or operational exploit instructions will be published before those gates are complete. See [temporary-root release status](docs/temporary-root-release.md).

## Supporting tools

The diagnostic toolkit remains available because it supports compatibility checks, build review, validation, and future troubleshooting.

### Install

Python **3.10+** is required. Runtime code uses only the standard library. ADB is needed only for the device-connected diagnostic commands and must be installed separately.

```sh
git clone https://github.com/xplosivoctopus/samsung-s22-ultra-root-research.git
cd samsung-s22-ultra-root-research
python -m venv .venv
python -m pip install .
s22-toolkit --help
```

`python -m s22toolkit` is equivalent.

### Profile and ABI checks

```sh
s22-toolkit profile --input examples/sm-s908u-gyj1.json --output profile-report.json
s22-toolkit abi --module owned.ko --image Image --symbols owned-symbols.txt --output abi-report.json
```

The example profile is historical reference data, not a new device observation. ABI inputs must be lawfully obtained by the user. CRC agreement is not proof that a module is safe to load.

### Existing-root diagnostics

```sh
s22-toolkit device --output device-report.json
s22-toolkit root --output root-report.json
s22-toolkit root --request-root --output authorized-su-report.json
```

The default root check does not request elevated access. `--request-root` only asks an already installed root manager to run `id`; it cannot root an unrooted phone or bypass authorization. Reports are privacy-minimized but should still be reviewed before sharing. See [CLI documentation](docs/cli.md) and [report schema](docs/report-schema.md).

### Android diagnostic application

The source under `android/` builds a minimal supported-`su` identity checker. It does not acquire root, change manager policy, communicate over a network, or use the withheld direct-driver probes.

```sh
python android/build.py --sdk-root "$ANDROID_SDK_ROOT" --java-home "$JAVA_HOME" --output "$BUILD_OUTPUT"
```

The rebuilt app has not been installed or tested on a phone or emulator. Its host build and signature checks are separate from the older application's historical device evidence. See [Android build documentation](docs/android.md).

## Screenshots from the historical session

<details>
<summary>Show the three reviewed captures</summary>

### KernelSU Next working

![KernelSU Next reports Working](images/kernelsu-next-working.webp)

### Ordinary application root identity

![An ordinary Android app displays uid=0(root)](images/ordinary-app-root-identity.webp)

### Permission revoked

![The test app's Superuser permission is switched off](images/superuser-permission-revoked.webp)

The captures are genuine crops from the completed research session. The permission-off image records the final UI state; separate tests established deny/allow/deny behavior.

</details>

## Development

```sh
python -m unittest discover -s tests -v
python -m unittest discover -s android/tests -p 'test_*.py' -v
```

Tests use synthetic files and explicitly substituted transports. They do not validate a rooting implementation or contact a phone. See [CONTRIBUTING.md](CONTRIBUTING.md), [SECURITY.md](SECURITY.md), and [release preparation](docs/release-process.md).

## Credits and licensing

By **Xplosiv Octopus**, building on IonStack, KernelSU Next, and their contributors. [NOTICE](NOTICE) preserves upstream identities and attribution. [The contribution ledger](docs/contributions-and-release-scope.md) distinguishes original work, upstream dependencies, and withheld components.

Original toolkit software is MIT-licensed. Original prose and capture contributions are CC BY 4.0, with third-party rights excluded; see [LICENSING.md](LICENSING.md).

I used AI assistance during development and documentation.
