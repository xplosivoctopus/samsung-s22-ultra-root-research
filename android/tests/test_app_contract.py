"""Static packaging/UI safety contracts; these do not replace device UI tests."""
from pathlib import Path
import unittest
import xml.etree.ElementTree as ET

ROOT=Path(__file__).resolve().parents[1]
NS='{http://schemas.android.com/apk/res/android}'

class AppContractTests(unittest.TestCase):
    def test_manifest_is_permission_free(self):
        path=ROOT/'AndroidManifest.xml'
        self.assertTrue(path.is_file(), 'missing Android app manifest')
        m=ET.parse(path).getroot()
        self.assertEqual('com.xplosivoctopus.s22diagnostics', m.attrib['package'])
        self.assertFalse(m.findall('uses-permission'))
        self.assertFalse(m.findall('application/service'))
        self.assertFalse(m.findall('application/receiver'))
        app=m.find('application')
        self.assertEqual('false', app.attrib[NS+'allowBackup'])
        sdk=m.find('uses-sdk')
        self.assertEqual('26', sdk.attrib[NS+'minSdkVersion'])
        self.assertEqual('36', sdk.attrib[NS+'targetSdkVersion'])

    def test_explicit_check_and_summary_only(self):
        path=ROOT/'src/com/xplosivoctopus/s22diagnostics/MainActivity.java'
        self.assertTrue(path.is_file(), 'missing platform activity')
        text=path.read_text()
        self.assertEqual(1, text.count('identity.check()'))
        self.assertIn('setOnClickListener', text)
        self.assertLess(text.index('setOnClickListener'), text.index('identity.check()'))
        self.assertIn('button.setEnabled(false)', text)
        self.assertIn('SelinuxStatus.read()', text)
        self.assertNotRegex(text, r'\bnative\s+(?:[\w\[\]]+\s+)+\w+\s*\(')
        for forbidden in ('loadLibrary', 'getMessage()', 'openFileOutput', 'android.net', 'Runtime.getRuntime'):
            self.assertNotIn(forbidden, text)

if __name__=='__main__': unittest.main()
