#!/usr/bin/env python3
"""Build a small Android APK with installed SDK tools and a JDK (stdlib only)."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
import subprocess
import sys
import zipfile

SOURCE = Path(__file__).resolve().parent
PACKAGE = 'com.xplosivoctopus.s22diagnostics'


def overlaps(a, b):
    return a == b or a in b.parents or b in a.parents


def validate_output(output, source, protected):
    raw = Path(os.path.abspath(output))
    if any(p.is_symlink() for p in [raw, *raw.parents]):
        raise ValueError('output must not traverse symlinks')
    target = raw.resolve()
    if target.exists():
        raise ValueError('output must be a new directory')
    if any(overlaps(target, Path(p).resolve()) for p in [source, *protected]):
        raise ValueError('output overlaps a protected source, SDK, JDK or key path')
    return target


def write_zip(path, entries):
    with zipfile.ZipFile(path, 'w', compression=zipfile.ZIP_STORED) as archive:
        for name, data in sorted(entries.items()):
            info = zipfile.ZipInfo(name, (1980, 1, 1, 0, 0, 0))
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, data)


def assemble_apk(base_apk, dex_directory, license_path, output):
    """Assemble only linked resources, dex and the exact original-software notice."""
    with zipfile.ZipFile(base_apk) as archive:
        entries = {info.filename: archive.read(info) for info in archive.infolist()}
    entries.update({path.name: path.read_bytes() for path in sorted(dex_directory.glob('*.dex'))})
    license_bytes = license_path.read_bytes()
    entries['assets/LICENSE.txt'] = license_bytes
    write_zip(output, entries)
    return hashlib.sha256(license_bytes).hexdigest()


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def version_token(output):
    """Extract only a version token, never arbitrary stderr or local paths."""
    pattern = re.compile(r'^(?:openjdk version "|java version "|javac |D8 |Android Asset Packaging Tool \(aapt\) |Android Asset Packaging Tool, v)?([0-9]+(?:\.[0-9]+)+(?:[-+._][A-Za-z0-9]+)*)(?:".*| \(build.*)?$')
    for line in output.splitlines():
        match = pattern.fullmatch(line.strip())
        if match:
            return match.group(1)
    raise ValueError('tool version could not be extracted safely')


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sdk-root', type=Path, required=True)
    parser.add_argument('--java-home', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--build-tools', default='36.0.0')
    parser.add_argument('--platform', default='android-37.0')
    parser.add_argument('--debug-sign', action='store_true', help='Generate a NEW experimental key at --keystore (not a production identity)')
    parser.add_argument('--keystore', type=Path)
    parser.add_argument('--key-alias', default='experimental')
    parser.add_argument('--store-pass-env', help='Name of environment variable, never its value')
    parser.add_argument('--key-pass-env', help='Name of environment variable; defaults to store password variable')
    args = parser.parse_args(argv)
    sdk, java = args.sdk_root.resolve(), args.java_home.resolve()
    if any(Path(v).name != v or v in ('.', '..') for v in (args.build_tools, args.platform)):
        parser.error('tool/platform versions must be simple directory names')
    bt = sdk/'build-tools'/args.build_tools
    android = sdk/'platforms'/args.platform/'android.jar'
    ext = '.exe' if os.name == 'nt' else ''
    tools = {n: java/'bin'/(n+ext) for n in ('java','javac','keytool')}
    tools.update({n: bt/(n+ext) for n in ('aapt2','aapt','zipalign')})
    tools.update({'d8.jar': bt/'lib/d8.jar', 'apksigner.jar': bt/'lib/apksigner.jar', 'android.jar': android})
    if any(not p.is_file() for p in tools.values()):
        parser.error('installed SDK/JDK tools are missing; see documented prerequisites')
    if args.debug_sign and not args.keystore:
        parser.error('--debug-sign requires --keystore outside source/output')
    key = args.keystore.resolve() if args.keystore else None
    if key:
        if overlaps(key, SOURCE.parent) or overlaps(key, sdk) or overlaps(key, java):
            parser.error('keystore overlaps protected source/SDK/JDK')
        if args.debug_sign and key.exists():
            parser.error('experimental keystore must not already exist')
        if not args.debug_sign and not key.is_file():
            parser.error('explicit keystore does not exist')
        if not args.store_pass_env or not args.store_pass_env.isidentifier():
            parser.error('signing requires --store-pass-env VARIABLE_NAME')
        args.key_pass_env = args.key_pass_env or args.store_pass_env
        if not args.key_pass_env.isidentifier():
            parser.error('invalid key password environment variable name')
        if not os.environ.get(args.store_pass_env) or not os.environ.get(args.key_pass_env):
            parser.error('signing password environment variable is empty')
    elif args.store_pass_env or args.key_pass_env:
        parser.error('password variable options require --keystore')
    try:
        output = validate_output(args.output, SOURCE.parent, [sdk, java] + ([key] if key else []))
    except ValueError as error:
        parser.error(str(error))
    output.mkdir(parents=True, exist_ok=False)
    commands = []

    def run(label, command):
        # Never print raw commands, paths, tool stderr or environment. Tool errors
        # can include local/private paths. Stable labels are enough for public CI.
        result = subprocess.run([str(x) for x in command], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        commands.append({'step': label, 'exit_code': result.returncode})
        if result.returncode:
            raise RuntimeError(label + ' failed (tool diagnostics withheld; check installed prerequisites)')
        return result.stdout.decode('utf-8', errors='replace')

    classes, dex = output/'classes', output/'dex'
    classes.mkdir(); dex.mkdir()
    sources = sorted((SOURCE/'src').rglob('*.java'))
    if not sources:
        raise RuntimeError('no Java sources')
    versions = {
        'java': run('java-version', [tools['java'], '-version']).strip().splitlines(),
        'javac': run('javac-version', [tools['javac'], '-version']).strip(),
        'aapt2': run('aapt2-version', [tools['aapt2'], 'version']).strip(),
        'aapt': run('aapt-version', [tools['aapt'], 'version']).strip(),
        'd8': run('d8-version', [tools['java'], '-cp', tools['d8.jar'], 'com.android.tools.r8.D8', '--version']).strip(),
        'apksigner': run('apksigner-version', [tools['java'], '-jar', tools['apksigner.jar'], 'version']).strip(),
    }
    versions = {name: version_token(value if isinstance(value, str) else '\n'.join(value)) for name, value in versions.items()}
    run('compile-java', [tools['javac'], '--release', '8', '-Xlint:-options', '-classpath', android, '-encoding', 'UTF-8', '-g:none', '-d', classes, *sources])
    run('dex', [tools['java'], '-cp', tools['d8.jar'], 'com.android.tools.r8.D8', '--min-api', '26', '--lib', android, '--output', dex, *sorted(classes.rglob('*.class'))])
    run('link-manifest', [tools['aapt2'], 'link', '-o', output/'base.apk', '--manifest', SOURCE/'AndroidManifest.xml', '-I', android])
    license_sha256 = assemble_apk(output/'base.apk', dex, SOURCE/'LICENSE', output/'assembled.apk')
    unsigned = output/'s22-diagnostics-unsigned.apk'
    run('align', [tools['zipalign'], '-p', '4', output/'assembled.apk', unsigned])
    run('verify-alignment', [tools['zipalign'], '-c', '-v', '4', unsigned])
    manifest = run('verify-manifest', [tools['aapt'], 'dump', 'badging', unsigned])
    permissions = run('verify-permissions', [tools['aapt'], 'dump', 'permissions', unsigned])
    if ("package: name='"+PACKAGE+"'") not in manifest or "sdkVersion:'26'" not in manifest or "targetSdkVersion:'36'" not in manifest:
        raise RuntimeError('unexpected APK package or SDK manifest')
    if 'uses-permission' in permissions:
        raise RuntimeError('unexpected APK permission')
    artifact = unsigned
    certificate = None
    if key:
        if args.debug_sign:
            key.parent.mkdir(parents=True, exist_ok=True)
            # A private restrictive parent directory must be prepared by the owner.
            run('generate-experimental-key', [tools['keytool'], '-genkeypair', '-keystore', key, '-storetype', 'PKCS12', '-alias', args.key_alias, '-keyalg', 'RSA', '-keysize', '3072', '-validity', '3650', '-dname', 'CN=Experimental Android Diagnostic', '-storepass:env', args.store_pass_env, '-keypass:env', args.key_pass_env])
            if os.name != 'nt': key.chmod(0o600)
        artifact = output/'s22-diagnostics-experimental.apk'
        signer = [tools['java'], '-jar', tools['apksigner.jar']]
        run('sign', signer + ['sign', '--ks', key, '--ks-key-alias', args.key_alias, '--ks-pass', 'env:'+args.store_pass_env, '--key-pass', 'env:'+args.key_pass_env, '--out', artifact, unsigned])
        verification = run('verify-signature', signer + ['verify', '--verbose', '--print-certs', artifact])
        for line in verification.splitlines():
            if 'certificate SHA-256 digest:' in line:
                certificate = line.split(':', 1)[1].strip()
        if not certificate:
            raise RuntimeError('signature verification omitted signer certificate digest')
    metadata = {
        'schema': 1, 'package': PACKAGE, 'version_name': '0.1.0', 'version_code': 1,
        'min_sdk': 26, 'target_sdk': 36, 'compile_platform': args.platform,
        'build_tools': args.build_tools, 'tools': versions,
        'tool_sha256': {n: sha(p) for n,p in sorted(tools.items())},
        'source_sha256': {'LICENSE': license_sha256, **{p.relative_to(SOURCE).as_posix(): sha(p) for p in [SOURCE/'AndroidManifest.xml', SOURCE/'build.py', *sources]}},
        'license': {'source': 'LICENSE', 'asset': 'assets/LICENSE.txt', 'sha256': license_sha256},
        'artifact': artifact.name, 'artifact_sha256': sha(artifact),
        'unsigned_sha256': sha(unsigned), 'permissions': [],
        'signed': bool(key), 'generated_experimental_key': args.debug_sign,
        'certificate_sha256': certificate, 'steps': commands,
        'device_validation': 'NOT PERFORMED: no device connection, install or launch',
    }
    (output/'artifact-metadata.json').write_text(json.dumps(metadata, indent=2)+'\n', encoding='utf-8')
    (output/'manifest-verification.txt').write_text(manifest+'\n'+permissions, encoding='utf-8')
    print(json.dumps(metadata, indent=2))
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError):
        print('Build failed; no artifact is certified. Check prerequisites and use a fresh output directory.', file=sys.stderr)
        sys.exit(1)
