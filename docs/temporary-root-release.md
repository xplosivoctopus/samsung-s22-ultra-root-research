# Temporary-root release status

## Completed research and public-release scope

Temporary root was successfully demonstrated on an owner-authorized **SM-S908U** running **S908USQU8GYJ1**, Android 16, One UI 8, kernel 5.10.236, bootloader revision 8, with its locked bootloader unchanged. The completed session also demonstrated KernelSU Next managed access, application-level root, authorization revocation, and manual restoration of temporary root after a restart.

**Public rooting-package status: not released.** The research accomplishment is established, but the public repository does not yet contain an approved implementation that reproduces it for another previously unrooted supported device. A public release must include reviewed components, exact compatibility checks, functional validation, and a documented return to the original unrooted state.

## What the private release review established

The previously successful path is based on IonStack-S22U at a pinned upstream revision plus seven changed files. The changes separate into:

- an exact firmware target profile and compatibility-stage correction that directly enable the tested target;
- generic runtime identity, recovery, and temporary-helper access hardening;
- a bounded control used inside the target-specific path; and
- generic host-side symbol-tool portability improvements.

The exact target profile and compatibility change are essential to the historical result and are security-sensitive. They remain private pending upstream coordination and release-security review. Generic improvements are being prepared separately so they can be reviewed without disclosing the target adaptation.

The private build review reconstructed the corrected IonStack candidate twice from independent clean clones of the pinned upstream source plus the exact reviewed seven-file delta. Every emitted file was byte-identical between the two builds and matched the historical successful artifacts by hash, size, and ELF structure. This closes the IonStack source-to-binary provenance gap without executing or publishing the rebuilt binaries.

The review also separated the seven-file delta into two generic maintainer-review candidates and one confidential exact-target patch. All 13 audited hunks and all seven source identities were preserved, the combined series reconstructed the reviewed delta, and the focused host/static suite passed six tests.

KernelSU Next v3.4.0 userspace and the Manager were rebuilt from pinned source. Android `ksuinit` was byte-reproducible, while `ksud`, six Manager native libraries, and the final APK were not byte-identical across repeats. More importantly, no exact Samsung kernel module was built: the necessary Samsung source/build metadata and matching `Module.symvers` remain unavailable, and Manager trust is bound to its signing-certificate identity. The exact paired KernelSU module remains the central build blocker.

## Completed evidence

- The target configuration and stock build were identified and preserved.
- A firmware-specific adaptation of existing IonStack research historically established temporary root.
- KernelSU Next integration, ordinary-application root, authorization changes, and enforcing SELinux were historically observed.
- Offline analysis of the preserved inputs produced 133 CRC matches, zero mismatches, and zero missing entries.
- The diagnostic toolkit, compatibility utility, screenshots, and research record remain available as supporting evidence.
- Safe host-only checks established that several upstream utilities and userspace components remain buildable from pinned source.
- Two independent IonStack builds reproduced the historical successful artifacts exactly.
- Generic portability and runtime-safety patches were separated from the confidential target adaptation and verified independently.
- Pinned KernelSU Next userspace and Manager builds succeeded, with their reproducibility limits and certificate-pairing requirement recorded.

No phone testing was performed during the current release-preparation phase. Historical validation is not being relabeled as a test of a newly packaged release.

## Release gates

### 1. Security and distribution review

The firmware-specific adaptation contains material target and runtime changes. It needs a private security review and a file-by-file release decision before any patch, payload, target profile, or operational procedure is published.

### 2. Upstream coordination

The project is based on IonStack and KernelSU Next. Upstream coordination must establish an appropriate private review channel, attribution expectations, and whether generic improvements should be proposed separately from firmware-specific security-sensitive changes.

IonStack-S22U does not currently publish a private vulnerability-reporting route. Any public contact must contain only a request for a private channel. KernelSU Next publishes a direct security contact, but no message has been sent. No coordination outcome is claimed.

### 3. Publishable and reproducible build: IonStack

The private source-to-binary reconstruction is complete: two independent builds matched one another and the historical successful artifacts exactly. Publication still requires an approved distribution decision, a clean public build procedure that does not redistribute proprietary firmware-derived inputs, and maintainer/security review of the confidential target adaptation.

### 4. Reproducible KernelSU Next integration

The exact KernelSU module and paired Manager need reproducible provenance. The Manager certificate identity is compiled into the module build, so they must be built and reviewed as a matched set. Exact Samsung module provenance currently lacks the required Samsung source/build metadata and `Module.symvers`; a generic module recipe and ABI matches do not close that gap.

### 5. Owner-approved device validation

The final candidate must be tested on the exact supported configuration only after separate owner approval. Validation must begin from the intended supported state, demonstrate temporary root and KernelSU Next management, verify ordinary-application root and authorization revocation, record SELinux state, and exercise the documented return to the original unrooted state. Kernel panic and recovery handling must be documented without treating a successful run as universal compatibility.

### 6. Independent release review

The exact source, build outputs, instructions, warnings, recovery procedure, licenses, and release history need security, privacy, licensing, and factual review before publication.

## Concrete path to release

1. Preserve the completed exact rebuild evidence and the verified split between generic patches and the confidential target adaptation.
2. Establish private maintainer channels and agree on review, credit, disclosure scope, and publication order.
3. Convert the verified private IonStack reconstruction into a maintainer-approved, redistributable build path without exposing confidential material prematurely.
4. Resolve KernelSU Next userspace/APK nondeterminism, then resolve the exact module-source, `Module.symvers`, and certificate-pairing gap.
5. Assemble a private candidate with recovery documentation and no proprietary firmware, private identifiers, or signing keys.
6. Request separate approval for controlled testing on the matching owned device.
7. Submit the exact candidate to independent security, licensing, privacy, and factual review before publishing a rooting release.

## Public boundary

Until these gates pass, the repository will retain the research and supporting tools but will not publish the withheld adaptation, a working privilege-escalation payload, a turnkey rooting package, proprietary firmware, private identifiers, or instructions that bypass the release review.

The existing `v0.1.0-alpha` draft remains a diagnostic-toolkit draft. It is not the temporary-root release and will not be published as though it satisfies the rooting acceptance criterion.
