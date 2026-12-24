"""Check the public supplement independently of the offline candidate sheets."""
import json
import unittest
from collections import Counter
from pathlib import Path

from PIL import Image

STUDY = Path(__file__).resolve().parents[1] / "study"


def load(name):
    text = (STUDY / f"{name}.js").read_text(encoding="utf-8")
    return json.loads(text.split("=", 1)[1].strip().removesuffix(";"))


class SupplementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = load("readings")
        cls.data = load("supplement")
        cls.notes = {f"{r[0]}:{r[1]}": r for r in cls.data["notes"]}

    def test_source_frames(self):
        sources = self.data["entries"]
        self.assertFalse(sources.keys() & self.base["series"]["entries"].keys())
        self.assertEqual(len(sources), 34)
        self.assertEqual(sum(v[3] for v in sources.values()), 2084112)
        self.assertEqual(len(self.data["notes"]), len(self.notes))
        self.assertEqual(len(self.notes), 300)
        self.assertEqual(len(set(row[4] for row in self.notes.values())), 300)
        self.assertEqual(Counter(row[0][0] for row in self.notes.values()),
                         dict(A=77, H=21, L=21, Y=20, D=25, W=23, X=24, M=89))
        self.assertEqual(self.data["candidates"].keys(), sources.keys())
        for code, values in sources.items():
            self.assertIn(code[0], self.data["names"])
            public = self.data["candidates"][code]
            self.assertTrue(public)
            self.assertEqual(values[5:7], [len(public)] * 2)
            self.assertEqual([(f, t) for f, t, _ in public],
                             [(f, t) for k, f, t, *_ in self.notes.values() if k == code])
        for k, f, ms, key, title, what, how, start, end, lo, hi in self.notes.values():
            self.assertTrue(0 <= start <= f < end <= sources[k][3])
            self.assertTrue(0 <= lo <= ms < hi <= sources[k][2] + 1)
            self.assertIn(key, self.base["series"]["methods"])
            self.assertTrue(all([title, what, how]))
        for code, chapters in self.data["chapters"].items():
            times = [r[2] for r in self.notes.values() if r[0] == code]
            for i, (start, label) in enumerate(chapters):
                stop = chapters[i + 1][0] if i + 1 < len(chapters) else sources[code][2]
                self.assertTrue(any(start <= t < stop for t in times), label)

    def test_strip_positions_and_links(self):
        windows = self.data["windows"]
        self.assertEqual(len(windows), 16)
        self.assertEqual(len(set(self.data["picks"])), 4)
        self.assertTrue(set(self.data["picks"]) <= windows.keys())
        for i, (key, seq) in enumerate(windows.items()):
            start, stop = self.notes[key][7:9]
            self.assertEqual(seq["offset"], i * 4)
            frames = [f for f, _ in seq["ticks"]]
            self.assertEqual(frames, sorted(set(frames)))
            self.assertEqual(len(frames), 4)
            self.assertTrue(all(start <= f < stop and text for f, text in seq["ticks"]))
        ids = set(self.notes) | {f"{k}:{f}" for k, f, *_ in self.base["series"]["notes"]}
        groups = self.data["groups"]
        self.assertEqual([g["id"] for g in groups], [f"x{i}" for i in range(11, 21)])
        self.assertFalse({g["id"] for g in groups} & {g["id"] for g in self.base["groups"]})
        for g in groups:
            self.assertEqual(len(set(g["ids"])), 4)
            self.assertTrue(set(g["ids"]) <= ids)
            self.assertTrue(set(g["ids"]) & self.notes.keys())

    def test_public_files(self):
        html = (STUDY / "index.html").read_text()
        self.assertLess(html.index('src="supplement.js'), html.index('src="viewer.js'))
        self.assertIn('target="_blank" rel="noopener noreferrer"', html)
        self.assertNotRegex((STUDY / "supplement.js").read_text(),
                            r"/Users/|/Volumes/|/private/|file://|\.nosync|https?://|\.mp4")
        folder = STUDY / "supplement"
        sizes = {f"{i:02}.webp": (1920, 1080) for i in range(9)}
        sizes["change.webp"] = (2560, 1440)
        self.assertEqual({p.name for p in folder.iterdir() if not p.name.startswith(".")}, sizes.keys())
        for name, size in sizes.items():
            with Image.open(folder / name) as im:
                self.assertEqual(im.size, size)
                im.load()
