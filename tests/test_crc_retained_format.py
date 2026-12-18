"""Synthetic regressions for retained arm64 Image/kallsyms formats only."""
import struct
import unittest
from s22toolkit.crc import compare
from test_crc import fixture


class RetainedFormatTests(unittest.TestCase):
    def test_memory_footprint_larger_than_file_with_in_file_crc_is_accepted(self):
        module, image, symbols = fixture()
        image = bytearray(image)
        struct.pack_into('<Q', image, 16, len(image) + 4096)
        result = compare(module, bytes(image), symbols)
        self.assertEqual(result['counts'], {'match': 1, 'mismatch': 0, 'missing': 0})
        self.assertEqual(result['status'], 'crc_match_only')
        self.assertNotIn('symbols', result)
        self.assertNotIn('image_base', result)

    def test_duplicate_irrelevant_labels_are_ignored(self):
        module, image, symbols = fixture()
        symbols += '1000 t synthetic_local\n1001 t synthetic_local\n'
        result = compare(module, image, symbols)
        self.assertEqual(result['counts'], {'match': 1, 'mismatch': 0, 'missing': 0})

    def test_irrelevant_assembler_labels_are_not_c_identifiers(self):
        module, image, symbols = fixture()
        for label in ('.Lsynthetic+1', '$x.0', 'synthetic::local()', '__synthetic/label'):
            with self.subTest(label=label):
                result = compare(module, image, symbols + '1000 t ' + label + '\n')
                self.assertEqual(result['status'], 'crc_match_only')


class RetainedSafetyCharacterization(unittest.TestCase):
    """Preservation guards; empty export-name subcase also exposed a RED defect."""
    def test_short_memory_footprint_is_rejected(self):
        module, image, symbols = fixture()
        for size in (0, 63):
            image = bytearray(image)
            struct.pack_into('<Q', image, 16, size)
            with self.subTest(size=size), self.assertRaisesRegex(ValueError, 'invalid_image_size'):
                compare(module, bytes(image), symbols)

    def test_mapping_and_export_duplicates_remain_rejected(self):
        module, image, symbols = fixture()
        for line in ('1000 T _text', '1080 R __start___ksymtab',
                     '108c R __stop___ksymtab_gpl', '1100 R __start___kcrctab',
                     '1080 r __ksymtab_synthetic_export'):
            with self.subTest(line=line), self.assertRaisesRegex(ValueError, 'duplicate_symbol'):
                compare(module, image, symbols + line + '\n')

    def test_relevant_export_names_remain_validated(self):
        module, image, symbols = fixture()
        for name in ('__ksymtab_bad-name', '__ksymtab_/bad', '__ksymtab_'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                compare(module, image, symbols + '1080 r ' + name + '\n')

    def test_malformed_rows_still_rejected_even_if_irrelevant(self):
        module, image, symbols = fixture()
        for line in ('not_hex t irrelevant', '1000 t irrelevant extra', '1000 irrelevant',
                     '10000000000000000 t irrelevant', '1000 tt irrelevant'):
            with self.subTest(line=line), self.assertRaisesRegex(ValueError, 'invalid_symbol_listing'):
                compare(module, image, symbols + line + '\n')

    def test_declared_smaller_extent_still_bounds_file_spans(self):
        module, image, symbols = fixture()
        image = bytearray(image)
        struct.pack_into('<Q', image, 16, 128)
        with self.assertRaisesRegex(ValueError, 'invalid_bounds'):
            compare(module, bytes(image), symbols)


class FootprintPhysicalBoundsTests(unittest.TestCase):
    """Negative controls coupled to the newly accepted larger memory footprint."""
    def test_memory_only_crc_span_is_not_read_or_fabricated(self):
        module, image, symbols = fixture()
        image = bytearray(image)
        struct.pack_into('<Q', image, 16, len(image) + 4096)
        symbols = symbols.replace('1100 R __start___kcrctab', '1300 R __start___kcrctab')
        with self.assertRaisesRegex(ValueError, 'invalid_bounds'):
            compare(module, bytes(image), symbols)

    def test_memory_only_export_span_is_not_read(self):
        module, image, symbols = fixture()
        image = bytearray(image)
        struct.pack_into('<Q', image, 16, len(image) + 4096)
        symbols = symbols.replace('1080', '1300').replace('108c', '130c')
        with self.assertRaisesRegex(ValueError, 'invalid_bounds'):
            compare(module, bytes(image), symbols)

    def test_missing_export_stays_unverified_with_large_footprint(self):
        module, image, symbols = fixture()
        image = bytearray(image)
        struct.pack_into('<Q', image, 16, len(image) + 4096)
        symbols = symbols.replace('__ksymtab_synthetic_export', '__ksymtab_absent')
        result = compare(module, bytes(image), symbols)
        self.assertEqual(result['status'], 'unverified')
        self.assertEqual(result['counts'], {'match': 0, 'mismatch': 0, 'missing': 1})
