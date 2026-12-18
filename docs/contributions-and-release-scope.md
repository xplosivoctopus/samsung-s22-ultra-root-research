# Contributions and release scope

I built this research on existing IonStack and KernelSU Next work. My contribution is the firmware-specific adaptation, compatibility investigation, integration, validation, original diagnostic utilities and application experiments—not the underlying vulnerability research or KernelSU implementation.

The project’s primary objective is a responsible temporary-root release for the exact tested configuration. The unpublished `v0.1.0-alpha` toolkit is a supporting subset, not completion of that objective. Its public scope is read-only diagnostics, offline profile/ABI analysis, and an ordinary Android app using a supported, already-installed `su` interface. It cannot acquire root on an unrooted device. The current release path and blockers are tracked in [Temporary-root release status](temporary-root-release.md).

## Contribution ledger

| Component | Origin and contribution | Release disposition |
| --- | --- | --- |
| IonStack-S22U | Upstream implementation with my firmware adaptation, runtime/helper integration and Windows tooling work. Comparison against the pinned base found seven changed tracked files, with 375 added and seven deleted lines. | **WITHHELD** for security/upstream coordination review; no exploit patch, target profile or exploit-building workflow is distributed. |
| IonStack-S22U1 | Upstream comparison material; the inspected checkout had no local changes. | Reference only. |
| KernelSU Next research fork | Upstream kernel/userspace implementation; my work concerned compatibility, integration and validation. The inspected checkout had no local changes. | Reference only; no upstream code or external kernel binary is bundled. |
| Original Python utilities | ABI comparison, target consistency checks, archive inspection, evidence capture and candidate-building helpers. | Selectively adapted into safe toolkit functions. The original device-connected and exploit-oriented workflows are not shipped unchanged. |
| Android research app | Original Activity experiments combined supported userspace access with separate native diagnostics. | The public app is an ordinary-su adaptation, not a release of the original native probes. JNI/direct-driver privilege probes and the original signing setup are **WITHHELD**. |
| Firmware and carrier research | Vendor firmware, extracted partitions, proprietary service artifacts and unsupported telephony investigations. | **WITHHELD**; no proprietary payloads or carrier-unlock implementation are distributed. |
| Toolchains and build assets | External SDK/NDK, installed dependencies, compiled helpers and downloaded binaries. | Not vendored; possession is not proof of redistribution rights or reproducible provenance. |

The clean secondary IonStack checkout was a comparison aid, not another original implementation. Historical reports, raw diagnostics, local keys and private device records are not part of the toolkit.

## Upstream identity and licensing

The source comparison used these exact revisions:

- IonStack-S22U: `76e4586ca1a68889bbbc82ebd5288edd16ff8200` — Apache-2.0 with its inherited NOTICE.
- IonStack-S22U1: `588d8c25939be043b8d05b91117c326237bd2a6b` — Apache-2.0.
- KernelSU Next research fork: `fed006e620bf699e63fb3c4c3276bc64b2c94bb6` — GPL v3 text at the root and GPL v2 text in `kernel/LICENSE`; these are source-location facts, not a blanket license determination.

[NOTICE](../NOTICE) preserves the upstream credits, including NebuSec/CyberMeowfia, BuSung-dev and F-19-F. My original utility/application code is MIT-licensed within the stated license scope; original prose and capture contributions use CC BY 4.0. Neither grant relicenses upstream implementations, proprietary firmware or third-party material depicted in captures.

## What remains before a rooting release

The withheld adaptation is the substantial enabling contribution required by the historical temporary-root path. It is not omitted because diagnostics are an adequate substitute. Two independent private builds have now reproduced the historical successful artifacts byte-for-byte from the pinned upstream source and exact reviewed delta. It remains private because the exact target profile and compatibility-stage change still require security, redistribution, and upstream-coordination review. No coordination outcome is claimed here.

Earlier failed builds and restricted native diagnostics were intermediate experiments. Later recorded managed-root and normal-Activity results are distinct historical observations, not a newly repeated test or a reproducible kernel-binary build. The [research record](research.md) retains those phase distinctions and unresolved behavior.

Temporary root was demonstrated in the historical record; persistence, bootloader unlock, carrier unlock and custom firmware installation were not. Offline checks do not establish runtime stability, universal compatibility or permission to redistribute their inputs. Current toolkit build/test results and prerequisites must be read separately from historical device results.