"""Check the reference data, template structure and original PNG provenance offline."""
from fractions import Fraction
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import catalog
import cut
import library
import retime


class ReferenceTests(unittest.TestCase):
    def test_reference_library(self):
        clips, shots = library.videos()
        self.assertEqual(len(clips), 16)
        self.assertEqual(sum(map(len, shots.values())), 477)
        self.assertEqual(sum(seq[-1][1] for seq in shots.values()), 5907)
        stills = library.stills()
        self.assertEqual(sum(s["is_card"] == "1" for s in stills.values()), 152)
        self.assertEqual(len({stills[i]["layout"] for i in library.SAMPLES}), 11)
        for num in library.SAMPLES:
            path = library.ROOT / "assets" / "stills" / f"{num}.png"
            library.check_still(stills[num], path.read_bytes())
        with self.assertRaises(ValueError):
            library.check_still(stills[num], path.read_bytes()[:-1] + b"X")

    def test_templates(self):
        db = retime.profiles()
        for ep in range(2, 14):
            rows = db[f"EP{ep:02d}"]
            spec = retime.template(rows)
            cards = spec["shots"]
            self.assertEqual(len(cards), 42 if ep == 2 else 25)
            self.assertEqual(Fraction(spec["fps"]), Fraction(24000, 1001))
            self.assertEqual([c["frames"] for c in cards], [int(r["frames"]) for r in rows])
            self.assertEqual([c["kind"] for c in cards[:16]], ["h", "v"] * 8)
            self.assertEqual([c["kind"] for c in cards[-3:]], ["h", "blank", "title"])
            for card in cards:
                cut.validate(card)
        with self.assertRaises(ValueError):
            retime.template(db["EP01"])

    def test_relative_catalog(self):
        data = catalog.catalog(library.ROOT / "out" / "deep" / "proof")
        self.assertEqual(data["clips"]["EP03"]["url"], "../../../assets/clips/EP03.mp4")
        self.assertEqual(sum(bool(s["url"]) for s in data["stills"]), len(library.SAMPLES))
        with TemporaryDirectory() as tmp:
            outside = catalog.catalog(Path(tmp))
            self.assertFalse(any(c["url"] for c in outside["clips"].values()))
