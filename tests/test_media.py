import hashlib
import tempfile
import unittest
from pathlib import Path

from scripts.check_media import check, verify_archives


class MediaTests(unittest.TestCase):
    def test_missing_empty_and_filtered(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            for kind in ('剪辑','静帧'):
                (d/(kind+'索引.csv')).write_text('集,路径\n1,a\n2,b\n',encoding='utf-8-sig')
            (d/'a').touch()
            self.assertEqual(check(d,1,d), ['a','a'])
            (d/'a').write_bytes(b'frame')
            self.assertFalse(check(d,1,d))
            self.assertEqual(check(d,None,d), ['b','b'])

    def test_archive_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = Path(tmp)
            target = d/'a.zip'
            digest = hashlib.sha256(b'good').hexdigest()
            manifest = d/'SHA256SUMS.txt'
            manifest.write_text(digest+'  a.zip\n')
            self.assertEqual(verify_archives(d), ['a.zip'])
            target.write_bytes(b'good')
            self.assertFalse(verify_archives(d))
            target.write_bytes(b'broken')
            self.assertEqual(verify_archives(d), ['a.zip'])
            manifest.write_text(digest+'  ../outside.zip\n')
            with self.assertRaises(ValueError):
                verify_archives(d)
