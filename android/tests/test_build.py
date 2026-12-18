"""Safety contracts for the dependency-free build wrapper (no SDK required)."""
import importlib.util
from pathlib import Path
import tempfile
import unittest

BUILD = Path(__file__).resolve().parents[1] / 'build.py'

class BuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        assert BUILD.is_file(), 'missing required Android build wrapper'
        spec = importlib.util.spec_from_file_location('android_build', BUILD)
        cls.build = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.build)

    def test_output_boundaries(self):
        with tempfile.TemporaryDirectory() as t:
            base = Path(t)
            source = base/'src'
            source.mkdir()
            for target in (source, source/'new', base):
                with self.assertRaises(ValueError):
                    self.build.validate_output(target, source, [])
            target = base/'fresh'
            self.assertEqual(target.resolve(), self.build.validate_output(target, source, []))
            target.mkdir()
            with self.assertRaises(ValueError): self.build.validate_output(target, source, [])
            sdk = base/'sdk'; sdk.mkdir()
            with self.assertRaises(ValueError): self.build.validate_output(sdk/'new', source, [sdk])
            with self.assertRaises(ValueError): self.build.validate_output(base/'fresh2', source, [base])

    def test_symlink_boundary(self):
        with tempfile.TemporaryDirectory() as t:
            base = Path(t); source=base/'src'; source.mkdir()
            link=base/'alias'
            try: link.symlink_to(source, target_is_directory=True)
            except OSError: self.skipTest('host does not allow symlinks')
            with self.assertRaises(ValueError): self.build.validate_output(link/'new', source, [])
            broken=base/'broken'; broken.symlink_to(base/'absent')
            with self.assertRaises(ValueError): self.build.validate_output(broken, source, [])

    def test_version_metadata_does_not_include_tool_warnings_or_paths(self):
        noisy = 'WARNING: file:/%ANDROID_SDK_ROOT%/lib/tool.jar\nPicked up JAVA_TOOL_OPTIONS: private-value\n\n0.9\n'
        self.assertTrue(hasattr(self.build, 'version_token'), 'missing sanitized version extraction')
        self.assertEqual('0.9', self.build.version_token(noisy))
        self.assertEqual('25.0.3', self.build.version_token('openjdk version "25.0.3" 2026-04-21'))
        self.assertEqual('8.10.9-dev', self.build.version_token('D8 8.10.9-dev (build internal-path)'))
        with self.assertRaises(ValueError): self.build.version_token('warning: private-path-only')

    def test_assembled_apk_contains_exact_original_license(self):
        import hashlib
        import zipfile
        self.assertTrue(hasattr(self.build, 'assemble_apk'), 'missing license-aware APK assembly helper')
        license_path = BUILD.with_name('LICENSE')
        license_bytes = license_path.read_bytes()
        with tempfile.TemporaryDirectory() as t:
            base = Path(t)
            base_apk = base/'base.apk'
            dex = base/'dex'; dex.mkdir()
            (dex/'classes.dex').write_bytes(b'synthetic dex fixture')
            self.build.write_zip(base_apk, {'AndroidManifest.xml': b'synthetic manifest fixture'})
            output = base/'assembled.apk'
            digest = self.build.assemble_apk(base_apk, dex, license_path, output)
            self.assertEqual(hashlib.sha256(license_bytes).hexdigest(), digest)
            with zipfile.ZipFile(output) as archive:
                self.assertEqual(['AndroidManifest.xml', 'assets/LICENSE.txt', 'classes.dex'], archive.namelist())
                self.assertEqual(license_bytes, archive.read('assets/LICENSE.txt'))
                self.assertEqual(b'synthetic dex fixture', archive.read('classes.dex'))
            self.assertEqual(license_bytes, license_path.read_bytes())

    def test_zip_entries_are_deterministic(self):
        import zipfile
        with tempfile.TemporaryDirectory() as t:
            a=Path(t)/'a.zip'; b=Path(t)/'b.zip'
            self.build.write_zip(a, {'z': b'last', 'a': b'first'})
            self.build.write_zip(b, {'a': b'first', 'z': b'last'})
            self.assertEqual(a.read_bytes(), b.read_bytes())
            with zipfile.ZipFile(a) as z:
                self.assertEqual(['a','z'], z.namelist())
                self.assertEqual((1980,1,1,0,0,0), z.infolist()[0].date_time)

if __name__ == '__main__': unittest.main()
