"""Small structural checks for the repository's concrete CI contract."""
from pathlib import Path
import re
import unittest

WORKFLOW = Path(__file__).resolve().parents[1] / '.github' / 'workflows' / 'ci.yml'


class WorkflowContractTests(unittest.TestCase):
    def test_python_and_android_are_separate_jobs(self):
        text = WORKFLOW.read_text(encoding='utf-8').split('\njobs:\n', 1)[1]
        jobs = re.findall(r'^  ([a-z][a-z0-9_-]*):\s*$', text, re.MULTILINE)
        self.assertEqual(jobs, ['python', 'android'])
        self.assertNotRegex(text, r'--help[ \t]+android:')

    def test_actions_are_pinned_and_no_artifacts_are_uploaded(self):
        text = WORKFLOW.read_text(encoding='utf-8')
        actions = re.findall(r'^\s+- uses: (\S+)\s*$', text, re.MULTILINE)
        self.assertTrue(actions)
        for action in actions:
            self.assertRegex(action, r'^actions/[a-z-]+@[0-9a-f]{40}$')
        self.assertIn('contents: read', text)
        self.assertNotIn('upload-artifact', text)
        self.assertNotIn('secrets.', text)


    def test_android_uses_declared_preinstalled_sdk_image(self):
        android = WORKFLOW.read_text(encoding='utf-8').split('  android:\n', 1)[1]
        self.assertIn('runs-on: ubuntu-24.04', android)
        self.assertIn('test -f "$ANDROID_HOME/platforms/android-36/android.jar"', android)
        self.assertIn('test -d "$ANDROID_HOME/build-tools/36.0.0"', android)
        self.assertNotIn('sdkmanager ', android)


if __name__ == '__main__':
    unittest.main()
