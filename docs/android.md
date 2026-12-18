# Android identity diagnostic (experimental)

The small platform-only app in `android/` asks an **already installed, supported `su` interface** to run the constant read-only command `id`. It is not a rooting tool, exploit, root installer, attestation tool or proof of device-wide security. Its application ID is `com.xplosivoctopus.s22diagnostics`, separate from the original private diagnostic.

**This rebuilt application has not been installed, launched or validated on a device or emulator.** Historical validation of the original application's ordinary supported-`su` path does not validate this new package, signing identity, UI, timeout handling or behavior on any particular Android/KernelSU version.

## What it does

Nothing runs automatically when the app opens. Press **Check supported su identity** to make one bounded request through `/system/bin/su -c id`. The UI displays only:

- **Root:** the completed child command returned UID 0.
- **Not root:** the completed child command returned a valid nonzero UID.
- **Denied:** a failing supported-`su` request reported permission/access denial.
- **Error:** unavailable interface, another failure, malformed output, output limit or timeout.

The app also attempts an unprivileged read of the SELinux enforcing-state interface, displaying **Enforcing**, **Permissive** or **Unknown**. Unknown includes unavailable/denied access; the app does not use root to obtain that state. Identity and SELinux state describe different things.

Authorization belongs to the existing root manager. If appropriate for your own device, manually authorize this package in your existing KernelSU manager, return and press Check. Manually revoke it there and press Check again to observe a new result. The app does not grant, revoke, cache successful authorization, retry automatically or acquire root. A denied/error result is not proof that a device lacks root. An existing manager may show its own authorization prompt or retain its own decision/logs.

The child-output cap is 4,096 bytes and the request timeout is 15 seconds. Raw identity output, groups, exception text and device paths are not displayed or exported. No app results are written to storage. There are no Android permissions, network access, service, boot receiver, native library, JNI entry point, direct driver probe, private-device-ID collection or policy changes. Standard supported-`su` execution replaces the original direct-probe and metadata-collection controls; none of those controls or native files are shipped.

## Build dependencies

No Gradle, Maven, third-party Python packages, AndroidX or downloaded dependencies are required. Supply separately installed:

- Python 3.10 or newer (stdlib only; exercised with Python 3.13 on Windows).
- A full JDK with `java`, `javac` and `keytool`; JDK 17 or newer recommended. The actual build used Android Studio's JBR **25.0.3**.
- Android SDK Build Tools **36.0.0** (`aapt2`, `aapt`, `zipalign`, `lib/d8.jar`, `lib/apksigner.jar`).
- Android SDK platform **android-37.0**, providing `android.jar`.

The manifest targets API **36**, with minimum API **26**. Compiling against platform 37 does not change those manifest values. The code uses ordinary platform APIs; the selected `su` path still must be provided by an existing compatible root environment. There is no CPU-specific native payload.

The tested SDK tool versions were aapt2 `2.20-13193326`, aapt `0.2-13193326`, D8 `8.10.9-dev` and apksigner `0.9`. Tools and SDK libraries are **not bundled**. They retain their upstream licenses and must be obtained separately.

## Unsigned build

Run from a clean source export containing the repository files. In a shell where `ANDROID_SDK_ROOT` and `JAVA_HOME` identify your installed toolchains, and `BUILD_OUTPUT` names a **new directory outside the source export and toolchain directories**:

```sh
python android/build.py --sdk-root "$ANDROID_SDK_ROOT" --java-home "$JAVA_HOME" --output "$BUILD_OUTPUT"
```

On Windows PowerShell the same interface uses environment syntax:

```powershell
python android/build.py --sdk-root "$env:ANDROID_SDK_ROOT" --java-home "$env:JAVA_HOME" --output "$env:BUILD_OUTPUT"
```

There is no automatic SDK discovery, installation or global environment modification. Defaults can be selected explicitly with `--build-tools 36.0.0 --platform android-37.0`. Existing outputs, output symlinks, and paths overlapping the source export, JDK, SDK or signing key are rejected. Failed output directories are left for inspection; choose a fresh output directory when retrying.

The wrapper compiles Java 8 class files with `javac --release 8` and the Android API jar on the classpath, runs D8 with `--min-api 26`, links the manifest with aapt2, adds dex using a deterministic ZIP writer, then aligns with zipalign. It calls the installed D8/apksigner jars through the supplied JDK rather than executing Windows batch wrappers. It does not run any original private build script.

Unsigned output: `s22-diagnostics-unsigned.apk`. This is a build/checking artifact, not an install-ready release. The wrapper verifies manifest package, minimum/target SDK and absence of requested permissions with the installed `aapt`, and checks ZIP alignment.

## Experimental signing

An experimental APK must still have a valid Android signature. **No signing key or password is included in the source or release assets.** A locally built experimental APK may use a newly generated, task-owned self-signed RSA key rather than the original diagnostic key, a platform key, a public Android debug key, Play App Signing or any trusted production signing chain. The app is not debuggable, despite the convenience flag being named `--debug-sign`.

Prepare a private signing directory outside the source export and all build/release output directories. Restrict it to your account (0700 directory/0600 files on Unix; owner-only ACLs on Windows). Set a new strong password using your secret manager or private environment provisioning, not in a shared command, shell history, log or source file. `ANDROID_SIGNING_PASSWORD` below is the **environment variable name**, never a literal password. Set `EXPERIMENTAL_KEYSTORE` to a nonexistent key file in that directory:

```sh
python android/build.py --sdk-root "$ANDROID_SDK_ROOT" --java-home "$JAVA_HOME" --output "$BUILD_OUTPUT" --debug-sign --keystore "$EXPERIMENTAL_KEYSTORE" --key-alias experimental --store-pass-env ANDROID_SIGNING_PASSWORD
```

PowerShell uses `$env:ANDROID_SDK_ROOT`, `$env:JAVA_HOME`, `$env:BUILD_OUTPUT` and `$env:EXPERIMENTAL_KEYSTORE` for those path operands. The variable-name argument `ANDROID_SIGNING_PASSWORD` stays literal.

`--debug-sign` generates a new PKCS#12 keystore with a 3072-bit RSA key and a 3,650-day self-signed certificate named `CN=Experimental Android Diagnostic`. It refuses to replace an existing key. For a previously generated or explicitly managed keystore, omit `--debug-sign` and supply the same `--keystore`, `--key-alias` and `--store-pass-env` arguments. Optional `--key-pass-env OTHER_VARIABLE_NAME` selects a separate key password variable; otherwise the store password variable is used. PKCS#12 providers may require matching store/key passwords.

Only password **variable names** are passed to `keytool`/`apksigner` (`:env` / `env:`); values remain in the process environment. The owner must provision and retain passwords and key recovery privately. Do not publish keys or passwords, including test keys. Keep the same key if you intend compatible future updates; a newly generated key is a different signing identity.

The signed output is `s22-diagnostics-experimental.apk`. The build also retains the unsigned artifact and intermediate files privately. If an APK is later approved for distribution, distribute only the selected signed APK, not duplicate unsigned/intermediate APKs or the private keystore. The wrapper verifies its signature with the installed apksigner and records the signer-certificate SHA-256 digest.

## Tests and verification scope

Python safety/packaging contracts (no Android SDK required):

```sh
python -m unittest discover -s android/tests -p 'test_*.py' -v
```

Pure Java parser and execution tests, with `HOST_TEST_OUTPUT` pointing to a new directory outside the source export:

```sh
python android/tests/host_tests.py --java-home "$JAVA_HOME" --output "$HOST_TEST_OUTPUT"
```

Use `$env:JAVA_HOME` and `$env:HOST_TEST_OUTPUT` in PowerShell. The host suite tests UID 0/nonzero/denial, malformed and oversized results, SELinux-state parsing, explicit repeated authorization/revocation **simulations**, and real host child processes for pipe limits and timeouts. It never calls `su`, Android device tooling, a phone or an emulator. The simulated manager sequence does not validate actual manager integration. Static Activity/manifest tests are not a rendered UI test.

`artifact-metadata.json` contains relative source names/hashes, tool hashes and sanitized version tokens, build-step exit codes, APK hashes, manifest values and the optional signer digest. It omits absolute paths and passwords and is suitable for CI provenance. `manifest-verification.txt` preserves the actual aapt output. Raw tool errors are intentionally withheld by the public wrapper because they can contain private paths; no artifact is certified after a failed build. Private build evidence may capture diagnostics separately without printing secrets.

Two unsigned builds of the final source were compared byte-for-byte in the exercised toolchain. This is a bounded reproducibility observation, not a claim across SDK/JDK/OS versions. Newly generated signing keys produce different signing identities; no randomized-key reproducibility is claimed.

No device/emulator install, app launch, supported-`su` authorization or revocation, SELinux access, visual/accessibility behavior or Android lifecycle behavior was tested for this rebuilt app. These remain unperformed checks, not release certification. No phone modifications were made during this build.

## License and provenance

The APK includes the exact bytes of `android/LICENSE` at `assets/LICENSE.txt`; build metadata attests that input as `source_sha256.LICENSE` and records its asset path and SHA-256 under `license`. Only this original-software notice is added, not licenses for upstream implementations that are absent from the APK.

The original XO-authored Android adaptation, build wrapper and tests in `android/` are MIT-licensed; see [`android/LICENSE`](../android/LICENSE). The retained supported-`su` command follows the original owner's ordinary application path, with new result parsing and bounded host-tested execution. No upstream exploit, driver implementation, native library, SDK binary, private signing key or original credential is included. This document does not relicense any third-party tools or research material.
