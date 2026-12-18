# Report schema (version 1)

Every CLI report is a JSON object with `schema_version: 1`,
`tool_version: "0.1.0a1"`, `command` (`profile`, `device`, `root`, `abi`) and
`result`. No timestamps, selectors, local paths, raw errors or full symbol tables
are included. Same normalized observations produce the same report bytes.
Unknown input fields are rejected, not copied into reports.

## Profile result

* `status`: `historical_profile_match` or `unverified`.
* `observations`: validated public fields listed in [CLI documentation](cli.md).
* `unverified_fields`: sorted historical-profile field names absent or different.
* `bootloader_revision`: conservative numeric revision for recognized SM-S908U
  firmware grammar, otherwise null. No alphabetic-revision guesses.
* `limitations`: interpretation caveats; configuration is not attestation.

## Device result

`status`, `assessment` (the profile result) and `errors` (sorted unique codes).
Transport/normalization errors make the outer status `unverified`, even if enough
remaining fields match the profile. Missing required profile fields are shown in
`assessment.unverified_fields`. Optional properties can be absent.

## Root result

* `status`: `observed` or `unverified`.
* `ordinary_uid_zero`: boolean, or null if identity cannot be parsed.
* `selinux`: `enforcing`, `permissive`, `disabled`, or null.
* `kernelsu_indicator`: boolean for fixed directory existence, or null on error.
* `root_requested`: explicit user choice, false by default.
* `authorized_su_uid_zero`: boolean identity observation, or null when not
  requested/unavailable. False is a non-root identity, not evidence of bypass.
* `errors`: sorted unique codes; `limitations`: observation caveats.

Raw `id` output, usernames, group membership and security contexts are discarded.
Error codes: `adb_unavailable_or_timeout`, `adb_command_failed`,
`invalid_observation`, `identity_or_state_unverified`. A failed directory test
with exit 1 is treated as an absent indicator, not proof no root exists.

## ABI result

* `status`: `crc_match_only`, `mismatch`, or `unverified`.
* `counts`: integer `match`, `mismatch`, `missing`; total equals the nonempty
  module request-record count. A mismatch takes precedence over missing entries.
* `input_sha256`: SHA-256 for `module`, `image`, and `symbols`. Symbol text is
  ASCII decoded and re-encoded without newline translation, preserving file bytes.
* `limitations`: mapping/layout trust and runtime-safety caveats.

No per-symbol addresses, symbol table, vermagic/license strings or filenames are
emitted. Invalid/malformed mappings fail with exit 2, not invented compatibility
counts. A valid listing can still be from the wrong Image: callers must establish
correspondence independently. Missing exports can belong to another module;
no automatic compatibility or loading decision is made.

Reports are minimized, not anonymization guarantees. Firmware and hashes may
still identify a build/artifact. Review before sharing.
