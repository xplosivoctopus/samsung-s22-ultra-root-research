"""Release packaging tests. Fixtures are synthetic and never contact a device."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import zipfile

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "build_release.py"


class ReleaseBuilderTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.base = Path(self.tmp.name)
        self.source = self.base / "source"
        self.source.mkdir()
        env = dict(os.environ, GIT_AUTHOR_NAME="Synthetic Fixture", GIT_AUTHOR_EMAIL="fixture@example.invalid", GIT_COMMITTER_NAME="Synthetic Fixture", GIT_COMMITTER_EMAIL="fixture@example.invalid")
        self.env = env
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.source)], check=True, env=env)
        (self.source / "README.md").write_text("Synthetic release fixture.\n", encoding="utf-8")
        (self.source / "CHANGELOG.md").write_text("# Changelog\n\n## v0.1.0-alpha\n\nSynthetic release notes.\n", encoding="utf-8")
        subprocess.run(["git", "-C", str(self.source), "add", "."], check=True, env=env)
        subprocess.run(["git", "-C", str(self.source), "-c", "commit.gpgsign=false", "commit", "-qm", "Synthetic fixture"], check=True, env=env)

    def run_builder(self, output, *extra):
        self.assertTrue(SCRIPT.is_file(), "missing required release builder")
        return subprocess.run([sys.executable, "-B", str(SCRIPT), "--source", str(self.source), "--output", str(output), *extra], capture_output=True, text=True, timeout=30, env=self.env)

    def test_source_archive_exact_tracked_set_and_checksums(self):
        (self.source / "private-test-key.jks").write_bytes(b"synthetic untracked exclusion fixture")
        output = self.base / "release"
        result = self.run_builder(output)
        self.assertEqual(result.returncode, 0, result.stderr)
        manifest = json.loads((output / "release-manifest.json").read_text())
        self.assertEqual(manifest["version"], "v0.1.0-alpha")
        self.assertFalse(manifest["device_testing_performed"])
        self.assertFalse(manifest["android_artifact_included"])
        archive = output / "samsung-s22-ultra-root-research-v0.1.0-alpha-source.zip"
        with zipfile.ZipFile(archive) as z:
            self.assertIsNone(z.testzip())
            relative = {name.split("/", 1)[1] for name in z.namelist()}
            self.assertEqual(relative, {"README.md", "CHANGELOG.md", "SOURCE-MANIFEST.json"})
            source_manifest = json.loads(z.read("samsung-s22-ultra-root-research-v0.1.0-alpha/SOURCE-MANIFEST.json"))
            for name, digest in source_manifest["files"].items():
                self.assertEqual(hashlib.sha256(z.read("samsung-s22-ultra-root-research-v0.1.0-alpha/" + name)).hexdigest(), digest)
        for line in (output / "SHA256SUMS").read_text().splitlines():
            digest, filename = line.split("  ", 1)
            self.assertEqual(hashlib.sha256((output / filename).read_bytes()).hexdigest(), digest)

    def test_repeat_source_build_is_byte_identical(self):
        first, second = self.base / "first", self.base / "second"
        for output in (first, second):
            result = self.run_builder(output)
            self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual({p.name: p.read_bytes() for p in first.iterdir()}, {p.name: p.read_bytes() for p in second.iterdir()})

    def test_existing_output_is_preserved(self):
        output = self.base / "existing"
        output.mkdir()
        (output / "keep.txt").write_text("unchanged")
        result = self.run_builder(output)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("already exists", result.stderr)
        self.assertEqual((output / "keep.txt").read_text(), "unchanged")

    def test_output_inside_source_is_rejected_before_write(self):
        output = self.source / "release"
        result = self.run_builder(output)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("outside", result.stderr)
        self.assertFalse(output.exists())

    def test_dirty_tracked_source_is_rejected(self):
        (self.source / "README.md").write_text("modified fixture")
        output = self.base / "release"
        result = self.run_builder(output)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("clean", result.stderr)
        self.assertFalse(output.exists())

    def test_tracked_private_key_container_is_rejected(self):
        (self.source / "unsafe.jks").write_text("synthetic key-container filename test")
        subprocess.run(["git", "-C", str(self.source), "add", "unsafe.jks"], check=True, env=self.env)
        subprocess.run(["git", "-C", str(self.source), "-c", "commit.gpgsign=false", "commit", "-qm", "Synthetic unsafe fixture"], check=True, env=self.env)
        result = self.run_builder(self.base / "release")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("prohibited", result.stderr)

    def test_optional_artifact_rejects_zip_traversal(self):
        apk = self.base / "unsafe.apk"
        with zipfile.ZipFile(apk, "w") as z:
            z.writestr("../escaped.txt", "synthetic traversal fixture")
        result = self.run_builder(self.base / "release", "--apk", str(apk))
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("unsafe archive", result.stderr)
        self.assertFalse((self.base / "release").exists())


if __name__ == "__main__":
    unittest.main()
