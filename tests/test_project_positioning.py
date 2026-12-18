"""The public project must distinguish completed research from unreleased distribution."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ProjectPositioningTests(unittest.TestCase):
    def test_readme_leads_with_completed_temporary_root_result(self):
        text = (ROOT / 'README.md').read_text(encoding='utf-8').lower()
        opening = text[:1800]
        self.assertIn('temporary root was successfully demonstrated', opening)
        self.assertIn('sm-s908u', opening)
        self.assertIn('s908usqu8gyj1', opening)
        self.assertIn('public rooting package has not been released', opening)
        self.assertNotIn('working toward', opening)

    def test_readme_has_practical_user_sections(self):
        text = (ROOT / 'README.md').read_text(encoding='utf-8').lower()
        for heading in (
            '## overview', '## supported devices and firmware',
            '## downloads and release status', '## requirements',
            '## installation and usage for released components',
            '## known limitations', '## recovery and troubleshooting',
            '## screenshots', '## credits and licensing',
        ):
            self.assertIn(heading, text)
        self.assertIn('supporting diagnostics', text)
        self.assertIn('not a rooting release', text)

    def test_release_status_separates_demonstration_from_public_package(self):
        text = (ROOT / 'docs' / 'temporary-root-release.md').read_text(encoding='utf-8').lower()
        for required in (
            'temporary root was successfully demonstrated',
            'public rooting-package status: not released',
            'sm-s908u', 's908usqu8gyj1', 'android 16', 'one ui 8',
            'kernel 5.10.236', 'bootloader revision 8', 'locked bootloader',
            'upstream coordination', 'security review', 'reproducible build',
            'source-to-binary', 'exact kernelsu module',
            'no phone testing was performed',
        ):
            self.assertIn(required, text)
        self.assertNotIn('working toward temporary root', text)

    def test_unpublished_artifacts_are_not_advertised_as_downloads(self):
        readme = (ROOT / 'README.md').read_text(encoding='utf-8').lower()
        cli = (ROOT / 'docs' / 'cli.md').read_text(encoding='utf-8').lower()
        android = (ROOT / 'docs' / 'android.md').read_text(encoding='utf-8').lower()
        self.assertIn('v0.1.0-alpha', readme)
        self.assertIn('unpublished draft', readme)
        self.assertIn('no wheel is currently published', cli)
        self.assertNotIn('the supplied experimental apk uses', android)
        self.assertNotIn('distribute only the single selected signed apk', android)

    def test_research_link_tracks_supported_configuration_heading(self):
        readme = (ROOT / 'README.md').read_text(encoding='utf-8').lower()
        research = (ROOT / 'docs' / 'research.md').read_text(encoding='utf-8').lower()
        self.assertIn('## supported devices and firmware', readme)
        self.assertIn('../readme.md#supported-devices-and-firmware', research)
        self.assertNotIn('../readme.md#initial-supported-configuration', research)


if __name__ == '__main__':
    unittest.main()
