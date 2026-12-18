# Python CLI

Python 3.10 or later; runtime uses only the standard library. No wheel is currently published. From a source checkout, install with `python -m pip install .`, or run without installation using `PYTHONPATH=src python -m s22toolkit`. If a reviewed wheel is published later, install the exact downloaded filename shown in that release.

Both `s22-toolkit` and `python -m s22toolkit` expose the same commands.
Each command has `--help`; `--version` prints the toolkit version.

```sh
s22-toolkit profile --input sanitized.json --output profile-report.json
s22-toolkit device --output device-report.json
s22-toolkit root --output root-report.json
s22-toolkit root --request-root --output authorized-su-report.json
s22-toolkit abi --module owned.ko --image Image --symbols owned-symbols.txt --output abi-report.json
python tools/compare_module_crc.py owned.ko Image owned-symbols.txt --output abi-report.json
```

`profile` and `abi` are entirely offline. Only use `device` and `root` with an
already-authorized device and ADB installed separately. `--serial` is an optional
local selector for those two commands and is never included in reports. ADB
selection/authorization errors are redacted, including multiple-device lists.
Automated acceptance uses an explicitly substituted synthetic transport; it does not require a phone or an installed ADB client.

The default root command **does not request root**. `--request-root` performs
only standard `su -c id` against an **already-rooted, user-authorized environment**;
an existing root manager may ask for consent. Denial or timeout is unverified.
There is no bypass, alternate helper, exploit, installation, reboot, flash,
bootloader unlock, policy modification or persistence mechanism. No protected
file is read. KernelSU directory presence is merely an indicator, not proof of
an active root manager; its absence does not exclude other root managers.

## Offline profile input

Input is a flat allowlisted JSON object, not an arbitrary device dump or a report
envelope. Unknown fields, duplicate keys, non-string values and malformed values
are rejected without echoing them. Omit unknown observations. Synthetic example:

```json
{"model":"SM-S000X","region":"US","csc":"ZZZ","firmware":"S000XSQU1AAAA","android":"16","one_ui":"8","kernel":"5.10.1","flash_locked":"1","device_state":"locked"}
```

This example is wholly synthetic and intentionally unverified. Allowed fields:
`model`, `region`, `csc`, `firmware`, `android`, `one_ui`, `kernel`, `flash_locked`,
`device_state`, `verified_boot`, `security_patch`. Kernel is the numeric release
triplet, not a full build string. No fingerprint-based identity inference occurs.
The only historical profile is **SM-S908U / US / CHA / S908USQU8GYJ1 / Android 16 /
One UI 8 / kernel 5.10.236 / bootloader revision 8 / locked**, with temporary
managed root. A match is not a new root result or hardware attestation. Missing
or other configurations remain unverified, not universally compatible or unrootable.
No persistent-root, bootloader-unlock or carrier-unlock claim is made.

## Fixed ADB scope

Device capture queries only `ro.product.model`, `ro.csc.sales_code`,
`ro.bootloader`, `ro.build.version.release`, `ro.build.version.oneui`,
`ro.boot.flash.locked`, `ro.boot.vbmeta.device_state`,
`ro.boot.verifiedbootstate`, `ro.build.version.security_patch`, and `uname -r`.
One UI `80000` normalizes to `8`; unrecognized encodings are omitted/unverified.
CHA supplies the US sales-configuration label, not a physical-location claim.
Root capture uses `id`, `getenforce`, `test -d /sys/kernel/ksu`, and only when
explicitly requested `su -c id`. Commands cannot be supplied by the caller.
No full property dump, unique identifier, account, telephony data, raw identity
groups, raw error string, live kernel addresses or full symbol tables are reported.

## Offline ABI limits and provenance

The implementation retains the original MIT `compare_module_crc.py` algorithm:
ELF64 little-endian AArch64 `__versions` records of 64 bytes, 12-byte relative
export-table stride, and direct 32-bit CRC entries, with defensive bounds,
index, duplicate, record, range and address-mapping checks added. It does not
support every kernel table layout, relative CRC encoding or compressed Image.

The arm64 header's `image_size` describes the effective memory footprint, not
necessarily the number of bytes stored in the Image file. Linux v5.10 defines
that header size from the linker's end-of-image minus start-of-image; its end
lies after the BSS section. See the upstream arm64 boot protocol
(`Documentation/arm64/booting.rst`) and linker sources
(`arch/arm64/kernel/image.h`, `arch/arm64/kernel/vmlinux.lds.S`) in the
[Linux v5.10 source tree](https://github.com/torvalds/linux/tree/v5.10).
The comparator requires a header footprint of at least 64 bytes and bounds every
used export/CRC span by the **smaller of the declared footprint and actual file
length**. It never fabricates bytes for the memory-only portion.

Only required mapping names and `__ksymtab_` export keys are retained from the
local symbol listing. Duplicate irrelevant labels and non-C assembler labels
are ignored; relevant duplicates and malformed relevant export names remain
errors. Every nonblank row still requires exactly three columns, a bounded
hexadecimal address and a single-character symbol type. No symbol table or
addresses are included in reports.

The positional legacy wrapper is retained; its JSON output now follows the
privacy-minimized report schema rather than the old address-bearing format.
Only already-possessed files are accepted. No download/extraction or symbol
capture is provided. The caller must independently establish symbol/Image
correspondence and the supported export layout. Plausible bounds cannot prove
correspondence. Missing exports are unverified, not compatibility successes.
Even all matching CRCs prove neither runtime safety nor loadability. The
historical record of 133 matches is not synthesized or replayed as a new result.

## Output and exit status

With `--output`, JSON is written to that path and a concise text status (plus CRC
counts when applicable) goes to stdout. Without it, profile/ABI print JSON to
stdout. Device/root require an output path. Existing output files are replaced;
input paths and hardlink aliases cannot be used as output. Reports do not include
input paths/basenames. Keep reports private unless independently reviewed: public
configuration and file hashes can still correlate a configuration or artifact.

* `0`: completed observation, historical profile match, or CRC-only match.
* `2`: invalid arguments/input, unavailable local file, or report write failure.
* `3`: completed but unverified or CRC mismatch (a JSON report is still produced).

ADB failures become unverified report codes, never raw subprocess diagnostics.
Neither status 0 nor UID zero is a runtime-safety or persistent-root guarantee.
JSON input is capped at 16 KiB; module/symbol inputs at 64 MiB and Image at 512 MiB.
Each ADB call has a 15-second deadline. Stdout capture retains at most 4097 bytes
(the 4097th byte detects overflow beyond the 4096-byte observation limit); unused
stderr is discarded. Overflow/timeout kills and reaps the direct child, rather
than buffering unlimited output. A portable pipe-reader thread supports Windows
and POSIX; a bounded cleanup join follows the deadline. Identity must be one
complete `uid`/`gid` record with optional normal groups/context fields; duplicate
records, controls, malformed suffixes, noncanonical numbers and values outside
uint32 are unverified. Only one normal terminal newline is removed by transport.
Symlink-loop path errors are redacted on supported Python versions.

## Development checks

```sh
PYTHONPATH=src python -m unittest discover -s tests -p 'test_*.py' -v
python -m build --wheel --outdir dist
```

Tests construct synthetic ELF/Image files and fake ADB executables. They must not
be replaced by live-phone tests during ordinary release verification.
