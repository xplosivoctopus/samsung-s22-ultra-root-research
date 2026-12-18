# Samsung Galaxy S22 Ultra Root Research

Firmware-specific temporary managed root on a U.S. Samsung Galaxy S22 Ultra, with the bootloader still locked.

I adapted existing IonStack work to **S908USQU8GYJ1**, investigated KernelSU Next compatibility, and demonstrated root access from an ordinary Android application. Separate permission checks confirmed that root requests were allowed or denied according to the app's authorization. SELinux was enforcing during the completed managed-root tests.

This repository contains the research write-up, actual device screenshots and an offline ABI comparison utility. It does not include exploit patches, rooting binaries, proprietary firmware or installation instructions.

[Project page](https://xplosivoctopus.com/projects/samsung-galaxy-s22-ultra-root-research/) · [Technical research](RESEARCH.md) · [Credits](NOTICE) · [Licensing](LICENSING.md)

## Tested device

- Samsung Galaxy S22 Ultra, **SM-S908U (United States)**
- Firmware **S908USQU8GYJ1**; bootloader revision **8**, locked
- Android **16** / One UI **8**
- Kernel **5.10.236**
- Root implementation: adapted IonStack and KernelSU Next
- Result: **functional temporary managed root**

All **133 module symbol-version CRCs matched** the tested stock kernel, with no mismatches or missing exports. KernelSU Next subsequently reported Working, and the ordinary test app returned `uid=0(root)`.

Root was also restored after a restart. That was a new temporary session, not persistence: root does not survive a complete restart. Bootloader unlocking, carrier unlocking and custom firmware installation were not achieved. Compatibility outside the tested configuration is unverified.

## Device captures

### KernelSU Next working

![KernelSU Next reports Working on the Galaxy S22 Ultra](images/kernelsu-next-working.webp)

KernelSU Next recognizing its running kernel component on the test phone.

### Root from an ordinary application

![An ordinary Android app displays uid=0(root)](images/ordinary-app-root-identity.webp)

The test Activity returned UID 0 through the supported userspace interface.

### Permission revoked

![The test app's Superuser permission is switched off](images/superuser-permission-revoked.webp)

The app's Superuser permission switched off after testing. Authorization enforcement was tested separately; see [the results](RESEARCH.md#application-access-and-permissions).

## Offline ABI utility

`tools/compare_module_crc.py` compares an ELF64 module's version records with export CRCs in a local ARM64 kernel Image and a matching symbol listing. It uses Python 3's standard library and does not contact a phone or modify its inputs.

```sh
python3 -B tools/compare_module_crc.py --help
```

Supply your own trusted local inputs. The optional `--output` path can be overwritten. A zero process exit means parsing finished; check the match, mismatch and missing-export counts. Matching CRCs alone do not establish runtime safety. [Parser assumptions](RESEARCH.md#offline-utility).

## Credits

By **Xplosiv Octopus**, building on IonStack, KernelSU Next and their contributors. Exact source revisions and upstream notices are in [NOTICE](NOTICE).

The utility is MIT-licensed; original writing and capture contributions are CC BY 4.0. See [LICENSING.md](LICENSING.md) for scope and third-party exclusions.

I used AI assistance during development and documentation.
