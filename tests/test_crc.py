"""Synthetic ELF/Image and symbol addresses only; no target data."""
import importlib.util
from pathlib import Path
import struct
import unittest


def fixture():
    names=b'\0.shstrtab\0.modinfo\0__versions\0'
    info=b'license=MIT\0vermagic=synthetic\0'
    versions=struct.pack('<Q',0x12345678)+b'synthetic_export\0'.ljust(56,b'\0')
    data=bytearray(320+len(names)+len(info)+len(versions))
    data[:6]=b'\x7fELF\x02\x01'; data[6]=1
    struct.pack_into('<HHI',data,16,1,183,1)
    struct.pack_into('<Q',data,40,64)
    struct.pack_into('<HHHHHH',data,52,64,0,0,64,4,1)
    offset=320
    for i,(name,blob,kind) in enumerate(((1,names,3),(11,info,1),(20,versions,1)),1):
        struct.pack_into('<IIQQQQIIQQ',data,64+i*64,name,kind,0,0,offset,len(blob),0,0,1,0)
        data[offset:offset+len(blob)]=blob; offset+=len(blob)
    image=bytearray(512); image[56:60]=b'ARMd'; struct.pack_into('<Q',image,16,len(image)); struct.pack_into('<I',image,256,0x12345678)
    symbols='1000 T _text\n1080 R __start___ksymtab\n108c R __stop___ksymtab\n1100 R __start___kcrctab\n1080 r __ksymtab_synthetic_export\n108c R __start___ksymtab_gpl\n108c R __stop___ksymtab_gpl\n1104 R __start___kcrctab_gpl\n'
    return bytes(data), bytes(image), symbols

class LegacyCharacterization(unittest.TestCase):
    def test_retained_section_and_record_algorithm(self):
        path=Path(__file__).resolve().parents[1]/'tools/compare_module_crc.py'
        spec=importlib.util.spec_from_file_location('legacy_crc',path); mod=importlib.util.module_from_spec(spec); spec.loader.exec_module(mod)
        self.assertEqual(len(mod.section(fixture()[0],'__versions')),64)

class HardenedCRCTests(unittest.TestCase):
    def api(self):
        self.assertIsNotNone(importlib.util.find_spec('s22toolkit.crc'), 'missing hardened CRC API')
        from s22toolkit.crc import compare, section
        return compare,section
    def test_matching_counts_without_addresses_or_full_symbol_table(self):
        compare,_=self.api(); r=compare(*fixture())
        self.assertEqual(r['counts'],dict(match=1,mismatch=0,missing=0))
        self.assertEqual(r['status'],'crc_match_only')
        self.assertNotIn('image_base',r); self.assertNotIn('symbols',r)
    def test_missing_and_mismatch_not_compatible(self):
        compare,_=self.api(); m,i,s=fixture()
        self.assertEqual(compare(m,i,s.replace('__ksymtab_synthetic_export','__ksymtab_absent'))['status'],'unverified')
        i=bytearray(i); struct.pack_into('<I',i,256,1)
        self.assertEqual(compare(m,bytes(i),s)['status'],'mismatch')
    def test_elf_bounds_indexes_names_and_records(self):
        compare,_=self.api(); m,i,s=fixture()
        cases=[m[:40]]
        for offset,fmt,value in ((40,'<Q',len(m)+1),(58,'<H',1),(62,'<H',9),(64+64,'<I',999),(64+3*64+32,'<Q',63),(18,'<H',62)):
            q=bytearray(m); struct.pack_into(fmt,q,offset,value); cases.append(bytes(q))
        for q in cases:
            with self.subTest(size=len(q)):
                with self.assertRaises(ValueError): compare(q,i,s)
    def test_mapping_rejects_ambiguous_or_outside_image(self):
        compare,_=self.api(); m,i,s=fixture()
        for q in (s+'1001 T _text\n',s.replace('1100 R','2000 R'),s.replace('108c R __stop___ksymtab\n','1070 R __stop___ksymtab\n'),s.replace('1080 r','1081 r')):
            with self.subTest(symbols=q):
                with self.assertRaises(ValueError): compare(m,i,q)
        with self.assertRaises(ValueError): compare(m,b'bad',s)
