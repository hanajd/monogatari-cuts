"""Regression tests using synthetic scores and disposable render directories."""
from fractions import Fraction
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image, ImageChops, ImageColor

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))
import cut
import retime

FPS = "24000/1001"
BLANK = dict(kind="blank", palette="ink", frames=2)
CARD = dict(kind="h", palette="ink", frames=3, text="月", zh="月光")


class ScoreTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def score(self, name, shots, fps=FPS):
        path = self.root / name
        path.write_text(json.dumps(dict(fps=fps, shots=shots)), encoding="utf-8")
        return path

    def test_round_cumulative_boundaries_across_rates(self):
        single = dict(BLANK, frames=1)
        files = [self.score("a.json", [single] * 3),
                 self.score("b.json", [single] * 2, "30000/1001")]
        target = Fraction(30000, 1001)
        for seconds, ends in [(None, [1, 2, 4, 5, 6]),
                              (Fraction(1001, 3000), [2, 4, 7, 8, 10])]:
            with self.subTest(seconds=seconds):
                rate, shots = cut.load(files, target, seconds)
                self.assertEqual(rate, target)
                starts = [0] + ends[:-1]
                self.assertEqual([(s["start"], s["stop"], s["frames"]) for s in shots],
                                 [(a, b, b - a) for a, b in zip(starts, ends)])
        with self.assertRaises(ValueError):
            cut.load(files, target, Fraction(1, 30))  # Five shots into one frame.

    def test_retime_only_changes_timing(self):
        source = dict(title="A", fps=24, shots=[CARD.copy(), BLANK.copy()])
        rows = [dict(fps=FPS, frames="4"), dict(fps=FPS, frames="7")]
        self.assertEqual(retime.apply(source, rows),
                         dict(title="A", fps=FPS,
                              shots=[dict(CARD, frames=4), dict(BLANK, frames=7)]))
        self.assertEqual(source, dict(title="A", fps=24, shots=[CARD, BLANK]))
        with self.assertRaises(ValueError):
            retime.apply(source, rows[:1])

    def test_invalid_scores(self):
        for fps, shots in [(0, [CARD]), (121, [CARD]), (24, [])]:
            with self.subTest(fps=fps), self.assertRaises(ValueError):
                cut.load([self.score("bad.json", shots, fps)])
        for change in [dict(frames=0), dict(frames=True), dict(frames=1.5),
                       dict(kind="missing"), dict(palette="missing"), dict(text=""),
                       dict(text="A||B"), dict(zh="A|B|C"), dict(size=0),
                       dict(kind="split", text="AA|B"), dict(kind="cross", text="A"),
                       dict(tracking=-1), dict(ruby="a"), dict(typo=True)]:
            with self.subTest(change=change), self.assertRaises(ValueError):
                cut.load([self.score("bad.json", [BLANK, dict(CARD, **change)])])

    def test_wordless_shots_forbid_text_and_emit_no_cues(self):
        shots = [dict(BLANK, kind=k) for k in sorted(cut.SILENT)]
        for shot in shots:
            for field in ("text", "zh", "ruby", "note"):
                with self.subTest(kind=shot["kind"], field=field), self.assertRaises(ValueError):
                    cut.validate({**shot, field: "A"})
        rate, cards = cut.load([self.score("silent.json", shots)])
        self.assertEqual(cut.subtitles(cards, rate), "")

    def test_subtitle_modes(self):
        fonts = require_fonts(self)
        # Adjacent equal translations still need separate cues at the cut.
        score = self.score("cards.json", [CARD, CARD])
        cues = ("1\n00:00:00,000 --> 00:00:00,125\n月光\n\n"
                "2\n00:00:00,125 --> 00:00:00,250\n月光\n\n")
        for mode in ("default", "off", "srt", "legacy", "burn"):
            with self.subTest(mode=mode):
                out = self.root / mode
                flags = {"default": [], "legacy": ["--no-burn"]}.get(mode, ["--subtitles", mode])
                subprocess.run([sys.executable, str(SCRIPTS / "cut.py"), str(score),
                                "--stills-only", "--width", "320", "-o", str(out), *flags],
                               check=True, stdout=subprocess.PIPE)
                srt = out / "zh.srt"
                if mode in ("default", "off"):
                    self.assertFalse(srt.exists())
                else:
                    self.assertEqual(srt.read_text(encoding="utf-8"), cues)
                for serial in (1, 2):
                    card = dict(CARD, serial=serial)
                    if mode != "burn":
                        del card["zh"]
                    expected = cut.picture(card, fonts, burn=mode == "burn")
                    with Image.open(out / "cards" / f"{serial:03}.png") as actual:
                        self.assertEqual(actual.size, (320, 180))
                        diff = ImageChops.difference(actual, cut.resize(expected, 320))
                        self.assertIsNone(diff.getbbox())

    def test_subtitle_flags_are_mutually_exclusive(self):
        score = self.score("cards.json", [CARD])
        result = subprocess.run([sys.executable, str(SCRIPTS / "cut.py"), str(score),
                                 "--stills-only", "-o", str(self.root / "conflict"),
                                 "--subtitles", "burn", "--no-burn"], capture_output=True)
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"--no-burn", result.stderr)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"),
                         "Video integration requires FFmpeg and ffprobe")
    def test_encoded_cut_stops_caption_on_first_blank_frame(self):
        require_fonts(self)
        score = self.score("video.json", [dict(CARD, zh="月光|星光"), BLANK,
                                         dict(BLANK, kind="train", frames=3),
                                         dict(CARD, frames=1, zh="星")])
        out = self.root / "render"
        command = [sys.executable, str(SCRIPTS / "cut.py"), str(score),
                   "--subtitles", "burn", "--width", "320", "-o", str(out)]
        subprocess.run(command, check=True, stdout=subprocess.PIPE)
        self.assertEqual((out / "zh.srt").read_text(encoding="utf-8"),
                         "1\n00:00:00,000 --> 00:00:00,125\n月光\n星光\n\n"
                         "2\n00:00:00,334 --> 00:00:00,375\n星\n\n")

        movie = str(out / "film.mp4")
        info = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
            "stream=avg_frame_rate,width,height", "-of", "json", movie]))
        self.assertEqual(info["streams"], [dict(avg_frame_rate=FPS, width=320, height=180)])
        raw = subprocess.check_output(["ffmpeg", "-v", "error", "-i", movie,
                                       "-f", "rawvideo", "-pix_fmt", "gray", "pipe:1"])
        stride = 320 * 180
        self.assertEqual(len(raw), 9 * stride)
        frames = [Image.frombytes("L", (320, 180), raw[i:i + stride])
                  for i in range(0, len(raw), stride)]

        # Inspect only the caption band. The main title is above it.
        band = (0, 148, 320, 178)
        before, after = [frame.crop(band) for frame in frames[2:4]]
        self.assertGreater(ImageChops.difference(before, after).getextrema()[1], 40)
        for frame in frames[3:5]:
            low, high = frame.getextrema()
            self.assertLess(high - low, 12)  # Allow minor H.264 rounding.
        self.assertGreater(frames[8].crop(band).getextrema()[1], 64)
        # The moving insert must not reuse the static proof image.
        self.assertGreater(ImageChops.difference(frames[5], frames[7]).getextrema()[1], 100)


def require_fonts(test):
    try:
        return cut.Fonts()
    except ValueError as error:
        test.skipTest(str(error))


class PictureTests(unittest.TestCase):
    def test_all_static_layouts_and_burn_switch(self):
        fonts = require_fonts(self)
        samples = {"h": "月|星", "v": "「月」", "step": "月|星", "word": "月",
                   "aside": "星", "title": "月", "build": "星", "file": "月|星",
                   "mask": "月_星", "cross": "星月星|日月日", "split": "月|星"}
        self.assertEqual(set(samples) | {"blank"}, cut.LAYOUTS)
        blank = cut.picture(dict(BLANK, serial=1), fonts, True)
        self.assertEqual(blank.size, (1920, 1080))
        self.assertEqual(blank.getcolors(), [(1920 * 1080, ImageColor.getrgb(cut.palette("ink")["bg"]))])
        for kind, text in samples.items():
            with self.subTest(kind=kind):
                shot = dict(CARD, kind=kind, text=text)
                cut.validate(shot)
                shot["serial"] = 1
                clean = cut.picture(shot, fonts, False)
                self.assertIsNotNone(ImageChops.difference(blank, clean).getbbox())
                burned = cut.picture(shot, fonts, True)
                # Burning can move the main text as well as add a caption.
                diff = ImageChops.difference(clean, burned)
                self.assertIsNotNone(diff.crop((0, 900, 1920, 1080)).getbbox())
                if kind not in ("h", "v", "step", "word"):
                    self.assertGreater(diff.getbbox()[1], 900)

    def test_unburned_translation_reserves_no_space(self):
        fonts = require_fonts(self)
        for kind, text in (("h", "月|星"), ("v", "月星" * 4), ("word", "月")):
            with self.subTest(kind=kind):
                card = dict(kind=kind, text=text, palette="ink", frames=3, serial=1)
                clean = cut.picture(card, fonts, burn=False)
                translated = cut.picture(dict(card, zh="月光|星光"), fonts, burn=False)
                self.assertEqual(translated, clean)

    def test_motion_changes_without_captions(self):
        self.assertEqual(cut.MOTION, {"clock", "watch", "punch", "train"})
        for kind in sorted(cut.MOTION):
            with self.subTest(kind=kind):
                shot = dict(BLANK, kind=kind)
                start = cut.picture(shot, None, False, t=0)
                end = cut.picture(shot, None, False, t=1)
                self.assertIsNotNone(ImageChops.difference(start, end).getbbox())
                self.assertEqual(start, cut.picture(shot, None, True, t=0))


if __name__ == "__main__":
    unittest.main()
