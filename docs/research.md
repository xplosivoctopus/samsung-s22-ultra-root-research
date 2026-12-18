# Technical research

## Firmware adaptation

The December 2026 sessions targeted the [device configuration in the README](../README.md#initial-supported-configuration). It used sarabpal-dev's IonStack-S22U implementation as its base and madt3k's IonStack-S22U1 work as comparison material. The original vulnerability and exploitation approach are upstream work; my contribution was the GYJ1 adaptation, compatibility analysis, integration and validation.

The target needed to match the actual stock firmware rather than inherit assumptions from another S22-family profile. The stock kernel, configuration, build identity and extracted symbols informed that analysis. The adaptation also addressed Windows tooling compatibility, exact-build checks, restoration of diagnostic tracing state and temporary-helper access boundaries.

An early candidate compiled but failed at Android's runtime ABI boundary. Correcting the 32-bit compatibility component's TLS metadata resolved that loader rejection. Internal retry behavior was also bounded. A successful build was therefore only an intermediate result, not proof of root.

## Temporary root and restart restoration

An independent identity check returned:

```text
uid=0(root) gid=0(root) groups=0(root) context=u:r:kernel:s0
```

The normal shell remained unprivileged. A separate protected-file access comparison also distinguished the root process from the ordinary shell.

SELinux was permissive during this initial standalone phase. It returned to enforcing during the later KernelSU Next managed-root initialization; the two phases should not be conflated.

Temporary root was subsequently restored after the phone restarted into the same firmware. This established another working session, not automatic persistence or a measured success rate.

## KernelSU Next compatibility

The selected KernelSU Next component carried a `5.10.245-dirty` release identifier. The handset reported:

```text
5.10.236-android12-9-31998796-abS908USQU8GYJ1
```

The initial assumption that the different release label made loading impossible was corrected by examining the actual stock loader and module-version metadata. For this combination, the release string alone was not the deciding compatibility check.

The offline comparison returned:

```text
match: 133
mismatch: 0
not_in_image: 0
```

All 132 undefined module imports were covered by the 133 version records, with the additional record covering `module_layout`. The original analysis found matching core-kernel exports rather than a dependency on separate vendor modules. A later offline recheck of the same preserved inputs returned the same counts.

The Manager and kernel component also needed to be paired correctly. The recorded assessment checked the selected APK signature and corresponding certificate configuration. The screenshots show kernel component **v3.4.0 (33240-4)** and Manager **v3.4.0 (33303-4)**.

These checks supported the subsequent runtime test. They were not a substitute for demonstrating initialization or application behavior. A complete exact vendor kernel source/build set and an independently reproduced KernelSU Next binary build were not established.

## Application access and permissions

KernelSU Next reported Working, and the kernel component was recorded as live. SELinux was enforcing during the completed managed-root checks. Android continued to report locked/green boot properties; those properties are not a fresh independent hardware attestation after privilege elevation.

The permission results came from distinct tests:

- A policy toggle showed that Manager could change the application's profile.
- A diagnostic running under the application's UID was denied before authorization, obtained UID 0 while authorized, and was denied after revocation. This was not an ordinary Activity launch.
- A separate, normal Android Activity used the supported userspace interface and displayed:

```text
exit=0 output=uid=0(root) gid=0(root) groups=0(root) context=u:r:ksu:s0
```

The app's Superuser permission was revoked afterward. The published permission-off image records the final UI state; the separate deny/allow/deny result establishes the tested enforcement behavior.

An earlier direct diagnostic approach encountered Android application syscall restrictions. It was not treated as proof that a normal app could obtain root. The later supported-interface Activity test supplied that evidence.

## Evidence and limits

The images are genuine, lossless crops from the completed research session. Relevant pixels are unchanged; status/navigation areas and unnecessary metadata were removed. No device identifier, result text or permission state was recreated.

A later integrity-investigation capture displays a missing-interface error, while separate diagnostic text records a successful integrity read matching the reviewed Manager's userspace payload. The full transition between those observations is unresolved. Neither sustained failure nor uninterrupted reliability follows from those artifacts alone.

The supported outcome is functional temporary managed root on the tested handset and firmware. Root does not survive a full restart. Bootloader and carrier unlocking were not achieved, and custom firmware was not installed. Long-term stability, a statistical success rate, universal application compatibility, active cellular service and compatibility with other firmware remain unverified. No automatic startup mechanism was established.

Future research could clarify the unexplained interface transition, strengthen build provenance, improve offline parser coverage and examine repeatability or longer-term stability. Persistence and boot-chain access remain open questions.

## Offline utility

The bundled utility reads local files and compares CRC values; it does not acquire root, load modules, patch a kernel, extract firmware or contact a device.

It assumes the studied little-endian ELF64 section layout, 64-byte module-version records, a flat ARM64 Image and the studied export-table layout. It checks Image magic and individual CRC offset bounds, but does not independently establish that a supplied symbol listing belongs to that Image. Establish correspondence separately and use trusted local inputs, not arbitrary uploads or privileged services.

The optional report path may be overwritten. Parsing can finish successfully even when CRCs differ, so a zero exit status must not be used as an automatic compatibility approval. Even all matching records leave runtime policy, initialization and stability to be established separately.

## Sources

- [Samsung SM-S908U update record](https://doc.samsungmobile.com/SM-S908U/022110220322/wel.html), identifying GYJ1 as Android 16 / One UI 8.0.
- [Pinned upstream source revisions and original notice](../NOTICE).
- The device observations summarized here come from the completed private research record and the three published capture derivatives, not a newly performed device test.