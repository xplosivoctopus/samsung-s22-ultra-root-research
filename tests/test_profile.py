"""Wholly synthetic observations; never live capture evidence."""
import unittest
import importlib.util

class ProfileTests(unittest.TestCase):
    def api(self):
        self.assertIsNotNone(importlib.util.find_spec('s22toolkit'), 'missing required package')
        from s22toolkit.profile import assess, normalize, bootloader_revision
        return assess, normalize, bootloader_revision

    def test_exact_historical_configuration_only(self):
        assess, _, _ = self.api()
        p = dict(model='SM-S908U', region='US', csc='CHA', firmware='S908USQU8GYJ1', android='16', one_ui='8', kernel='5.10.236', flash_locked='1', device_state='locked')
        self.assertEqual(assess(p)['status'], 'historical_profile_match')
        for key in p:
            q = dict(p); q.pop(key)
            self.assertEqual(assess(q)['status'], 'unverified', key)
        p['model'] = 'SM-S908U1'
        self.assertEqual(assess(p)['status'], 'unverified')

    def test_import_rejects_sensitive_unknown_and_malformed_values(self):
        _, normalize, _ = self.api()
        for value in ({'serial':'PRIVATE'}, {'model':'private/path'}, {'kernel':{}}, {'android':16}, []):
            with self.assertRaises(ValueError): normalize(value)
        self.assertEqual(normalize({'model':'SM-S908U'}), {'model':'SM-S908U'})

    def test_revision_conservative_not_fingerprint_identity(self):
        assess, _, rev = self.api()
        self.assertEqual(rev('S908USQU8GYJ1'), 8)
        for x in ('S908USQUAGYJ1', 'S908USQU8', '', 'junk8'):
            self.assertIsNone(rev(x))
        self.assertEqual(assess({})['status'], 'unverified')
