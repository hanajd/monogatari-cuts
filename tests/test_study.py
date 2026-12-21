"""Offline integrity checks for the study viewer and extraction index."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import unittest

from PIL import Image

ROOT = Path(__file__).resolve().parents[1] / "study"


def data(name):
    source = (ROOT / (name + ".js")).read_text(encoding="utf-8")
    return json.loads(source.split("=", 1)[1].strip().removesuffix(";"))


def rows(name):
    with (ROOT / name).open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter="\t" if name.endswith(".tsv") else ","))


class TestStudy(unittest.TestCase):
    def test_atlas_order(self):
        frames = data("frames")
        keys = [(i, a) for i, a, _ in frames]
        self.assertEqual(keys, sorted(set(keys)))
        self.assertEqual(keys, [(int(r["集"]), int(r["帧号"])) for r in rows("静帧索引.csv")])
        self.assertEqual(frames, [[int(r["集"]), int(r["起帧"]), r["候选手法"]]
                                  for r in rows("静帧手法.tsv")])
        for k in range((len(keys) + 99) // 100):
            with Image.open(ROOT / "atlas" / f"{k:03}.webp") as tile:
                self.assertEqual(tile.size, (2560, 1440))
                tile.verify()
        for ep, _, indices, _ in data("groups"):
            self.assertTrue(indices)
            self.assertTrue(all(keys[k][0] == ep for k in indices))

    def test_ranges(self):
        ranges = data("ranges")
        frames = data("frames")
        for name in ("剪辑手法.tsv", "剪辑索引.csv"):
            self.assertEqual([x[:3] for x in ranges],
                             [[int(r[k]) for k in ("集", "起帧", "止帧不含")] for r in rows(name)])
        for ep, a, b, _, lo, hi in ranges:
            self.assertTrue(0 <= lo < hi <= len(frames))
            self.assertTrue(all(i == ep and a <= n < b for i, n, _ in frames[lo:hi]))

    @unittest.skipUnless(shutil.which("ffprobe"), "ffprobe required")
    def test_samples(self):
        keys = {(i, a) for i, a, _ in data("frames")}
        for ep, a, b, name in data("samples"):
            self.assertIn((ep, a), keys)
            streams = json.loads(subprocess.check_output([
                "ffprobe", "-v", "error", "-show_entries",
                "stream=codec_type,nb_frames,r_frame_rate", "-of", "json",
                ROOT / "samples" / name]))["streams"]
            self.assertEqual(len(streams), 1)
            self.assertEqual(streams[0]["codec_type"], "video")
            self.assertEqual(streams[0]["r_frame_rate"], "24000/1001")
            self.assertEqual(int(streams[0]["nb_frames"]), b - a)
