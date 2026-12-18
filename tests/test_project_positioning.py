"""The public project must describe temporary root as the product goal."""
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]


class ProjectPositioningTests(unittest.TestCase):
    def test_readme_leads_with_temporary_root_goal(self):
        text = (ROOT / 'README.md').read_text(encoding='utf-8')
        opening = text[:2200].lower()
        self.assertIn('temporary root', opening)
        self.assertIn('previously unrooted', opening)
        self.assertIn('primary objective', opening)
        self.assertIn('supporting tools', opening)
        self.assertNotIn('# galaxy s22 ultra root research toolkit', text.lower())

    def test_readme_does_not_misrepresent_current_release(self):
        text = (ROOT / 'README.md').read_text(encoding='utf-8').lower()
        self.assertIn('does not yet provide a public root-acquisition package', text)
        self.assertIn('v0.1.0-alpha remains an unpublished draft', text)
        self.assertIn('docs/temporary-root-release.md', text)

    def test_release_status_has_exact_scope_and_gates(self):
        text = (ROOT / 'docs' / 'temporary-root-release.md').read_text(encoding='utf-8').lower()
        for required in (
            'sm-s908u', 's908usqu8gyj1', 'android 16', 'one ui 8',
            'kernel 5.10.236', 'bootloader revision 8', 'locked bootloader',
            'previously unrooted', 'kernelsu next', 'return to the original unrooted state',
            'upstream coordination', 'security review', 'reproducible build',
            'source-to-binary', 'byte-identical', 'historical successful artifacts',
            'exact kernelsu module', 'not satisfied',
            'no phone testing was performed',
        ):
            self.assertIn(required, text)
        self.assertNotIn('carrier unlock', text)
        self.assertNotIn('persistent root', text)

    def test_research_link_tracks_supported_configuration_heading(self):
        readme = (ROOT / 'README.md').read_text(encoding='utf-8').lower()
        research = (ROOT / 'docs' / 'research.md').read_text(encoding='utf-8').lower()
        self.assertIn('## initial supported configuration', readme)
        self.assertIn('../readme.md#initial-supported-configuration', research)
        self.assertNotIn('../readme.md#tested-device', research)

    def test_toolkit_is_retained_but_secondary(self):
        text = (ROOT / 'README.md').read_text(encoding='utf-8').lower()
        goal = text.index('primary objective')
        supporting = text.index('supporting tools')
        self.assertLess(goal, supporting)
        self.assertIn('existing-root diagnostics do not satisfy', text)


if __name__ == '__main__':
    unittest.main()
