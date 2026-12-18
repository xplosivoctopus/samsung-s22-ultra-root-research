# Preparing a software release

The release builder packages a clean committed checkout and already reviewed build artifacts. It does not compile an APK, create GitHub releases, publish a tag or test a device.

1. Run the Python suite and build/install the wheel in a fresh environment.
2. Build the Android diagnostic from a source-only checkout using [the documented SDK build](android.md). Verify the APK manifest and signature. Keep signing keys outside the repository and release directory.
3. Review the source inventory, dependency/license scope and `CHANGELOG.md`.
4. Commit the accepted source. Package into a new directory outside the checkout:

```sh
python scripts/build_release.py --output ../release-review --expect-commit COMMIT_SHA --wheel /path/to/reviewed.whl --apk /path/to/reviewed.apk
```

`COMMIT_SHA` is the exact accepted commit; the artifact paths refer to local builds. Paths are operator inputs, not stored environment bindings. Omit an optional artifact only when intentionally preparing a partial source/tool release; the manifest records missing Android/Python artifacts explicitly.

The output contains a deterministic source ZIP with its own file manifest, the supplied wheel/APK unchanged, release notes, `release-manifest.json` and `SHA256SUMS`. The manifest does not hash itself. `SHA256SUMS` covers every other output file, including the release manifest.

The builder refuses a dirty tracked tree, existing output, source-overlapping output, tracked key containers/firmware/module payloads, unsafe archive members and recognized credential markers. It reads committed blobs, so untracked files never enter the source ZIP. These bounded checks do not replace a security or license review. Artifact archive checks are not APK signature verification or runtime validation.

## Verify downloaded artifacts

```sh
python -c "import hashlib,pathlib; p=pathlib.Path('SOURCE-OR-APK-OR-WHEEL'); print(hashlib.sha256(p.read_bytes()).hexdigest())"
```

Compare the printed digest with `SHA256SUMS`. Source ZIP members can also be checked against `SOURCE-MANIFEST.json` after extraction.

## Draft first

Create the GitHub release with `draft=true` and `prerelease=true`, targeting the exact source commit. Upload only the reviewed artifacts and checksum files, read them back and compare their hashes. Keep the draft unpublished until the owner reviews it. An APK build or host test is not physical-device validation; release notes must state which checks actually ran.
