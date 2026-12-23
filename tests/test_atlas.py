"""Integrity and data-boundary tests for the public, file-compatible atlas."""
import json
from collections import Counter
from pathlib import Path
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1] / "study"


def load(name):
    text = (ROOT / (name + ".js")).read_text(encoding="utf-8")
    return json.loads(text.split("=", 1)[1].strip().removesuffix(";"))


class AtlasTests(unittest.TestCase):
    def test_unique_and_related(self):
        series = load("readings")
        notes = [f"{code}:{f}" for code, f, *_ in series["series"]["notes"]]
        candidates = load("candidates")
        keys = [f"{code}:{f}" for code, vals in candidates.items() for f, *_ in vals]
        self.assertEqual((len(candidates), len(keys), len(set(keys))), (121, 45161, 45161))
        self.assertEqual((len(notes), len(set(notes))), (490, 490))
        self.assertTrue(set(notes) <= set(keys))
        self.assertTrue(set(series["featured"]) <= set(notes))
        catalogue = load("catalogue")
        self.assertEqual({k: len(v) for k, v in catalogue.items()}, {"b": 1218, "q": 477, "p": 335})
        cards = catalogue["b"]
        self.assertEqual(sum("old" in r for r in cards), 176)
        self.assertEqual(sum(r["g"] == "文字卡" for r in cards), 1003)
        self.assertEqual(sum(bool(r["s"]) for r in cards), 333)
        self.assertEqual(sum(bool(r["s"]) and r["g"] == "文字卡" for r in cards), 120)
        records = {r["id"]: r for group in catalogue.values() for r in group}
        self.assertEqual(len(records), sum(map(len, catalogue.values())))
        episodes = {f"E{ep:02}F{f}" for ep, f, _ in load("frames")}
        ids = set(records) | episodes | set(notes)
        groups = series["groups"]
        self.assertEqual(Counter(g["t"] for g in groups), dict(x=10, t=10, f=25, l=46, m=24, s=20, r=8))
        self.assertEqual(len(groups), len({g["id"] for g in groups}))
        for g in groups:
            self.assertTrue(g["ids"] and set(g["ids"]) <= ids, g["id"])
        self.assertEqual(len(series["matched"]), 103)
        self.assertEqual(len(set(x[0] for x in series["matched"])), 103)
        for a, b in series["matched"]:
            self.assertIn(a, notes)
            self.assertIn(b, episodes)
            self.assertEqual("E" + a[1:].replace(":", "F"), b)
        self.assertEqual(Counter(tag for r in cards for _, tag in r.get("rel", [])),
                         {"已比对画面": 34, "近似画面待核": 1008})
        for i, r in {**records, **series["ep"]}.items():
            for j, tag in r.get("rel", []):
                other = records.get(j) or series["ep"][j]
                self.assertIn([i, tag], other["rel"])

    def test_public_assets(self):
        self.assertEqual(load("edition"), {"local": False})
        for name in ("readings", "catalogue", "candidates"):
            self.assertNotRegex((ROOT / (name + ".js")).read_text(),
                                r"/Users/|/Volumes/|file://|\.nosync|drive\.google\.com")
        for name in ("index.html", "episodes.html"):
            text = (ROOT / name).read_text()
            self.assertIn('target="_blank" rel="noopener noreferrer"', text)
        for label in "pqn":
            with Image.open(ROOT / f"select-{label}.webp") as img:
                self.assertEqual(img.size, (176 * 24, 99 * 24))
                img.load()
        with Image.open(ROOT / "featured.webp") as img:
            self.assertEqual(img.size, (384 * 8, 216 * 8))
            img.load()
