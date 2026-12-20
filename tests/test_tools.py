"""Run from the package root with python -B -m unittest discover -s tests -v.
SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""
import csv
from fractions import Fraction
from io import StringIO
import json
import re
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
sys.path.insert(0, str(SCRIPTS))
import beat_grid
import timeline_check
import render_preview
import delivery_check


def cli(name, *args, code=0):
    result = subprocess.run([sys.executable, "-B", str(SCRIPTS / (name + ".py")),
                             *map(str, args)], capture_output=True, timeout=30)
    if result.returncode != code or b"Traceback" in result.stderr:
        raise AssertionError((name, result.returncode, result.stderr, result.stdout))
    return result.stdout.decode("utf-8")


class GridTests(unittest.TestCase):
    def test_long_fractional_rate(self):
        rate = Fraction(30000, 1001)
        rows = list(beat_grid.grid(119, rate, 600))
        for i, row in enumerate(rows):
            exact = Fraction(60 * i, 119) * rate
            self.assertLessEqual(abs(row[4] - exact), Fraction(1, 2))
        self.assertGreater(len(rows), 1100)

    def test_pre_roll(self):
        rows = list(beat_grid.grid(120, 24, 1, Fraction(-1, 2), 3, 2))
        self.assertEqual([r[4] for r in rows], [0, 6, 12, 18])
        self.assertEqual(rows[0][:3], (1, 2, 1))

    def test_ties_and_tail(self):
        self.assertEqual(next(beat_grid.grid(60, 25, 1, "0.02"))[4], 1)
        self.assertEqual(list(beat_grid.grid(60, 25, 1, "0.99")), [])

    def test_grid_cli(self):
        raw = cli("beat_grid", "--bpm", 100, "--fps", "24000/1001", "--duration", "1.2")
        self.assertEqual([r["frame"] for r in csv.DictReader(StringIO(raw))], ["0", "14"])
        for rate in ["0", "1/0", "NaN", "-5", "0.1"]:
            cli("beat_grid", "--bpm", 100, "--fps", rate, "--duration", 2, code=2)


class TimelineTests(unittest.TestCase):
    @staticmethod
    def track(rows, **opts):
        data = "id,start_frame,end_frame,focus\n" + rows
        return timeline_check.inspect_timeline(StringIO(data), **opts)

    def test_warning(self):
        r = self.track("a,0,1,星\nb,1,10,雨", frames=10, min_frames=2)
        self.assertFalse(r["errors"])
        self.assertEqual(len(r["warnings"]), 1)

    def test_broken_rows(self):
        for row in ["", "a,1,4,x", "a,0,-1,x", "a,0,0,x", "a,0,3,",
                    "a,0,2,x,y", "a,0,2,x\nb,1,4,y", "a,0,2,x\na,2,3,y"]:
            with self.subTest(row=row):
                self.assertTrue(self.track(row)["errors"])

    def test_template(self):
        columns = (ROOT / "templates" / "shot-list.csv").read_text(encoding="utf-8").strip()
        with TemporaryDirectory(dir=ROOT, prefix=".pv-test-") as folder:
            csv_path = Path(folder) / "shot list.csv"
            csv_path.write_text(columns + '\nA,0,20,"A,B",0,move,Hi,hold,X,ok\n',
                                encoding="utf-8-sig")
            self.assertEqual(json.loads(cli("timeline_check", csv_path))["end_frame"], 20)
            cli("timeline_check", csv_path, "--frames", 19, code=1)
            csv_path.write_text("no,schema\n", encoding="utf-8")
            cli("timeline_check", csv_path, code=2)


class GuideTests(unittest.TestCase):
    def test_paper_timeline(self):
        tables = []
        for prefix, table in [("02", "music-map"), ("03", "shot-list")]:
            ref = next((ROOT / "references").glob(prefix + "-*.md"))
            block = re.search(r"```csv\n(.*?)```", ref.read_text(encoding="utf-8"), re.S)[1]
            header = (ROOT / "templates" / (table + ".csv")).read_text(encoding="utf-8")
            self.assertEqual(block.splitlines()[0], header.strip())
            reader = csv.DictReader(StringIO(block))
            rows = list(reader)
            self.assertTrue(all(None not in r and None not in r.values() for r in rows))
            tables.append(rows)
        self.assertEqual(len(tables[0]), len(tables[1]))
        self.assertFalse(timeline_check.inspect_timeline(StringIO(block), frames=250)["errors"])
        cues = {r[4] for r in beat_grid.grid(100, 25, 10, "0.20")}
        for music, shot in zip(*tables):
            self.assertEqual(Fraction(music["start_s"]) * 25, int(shot["start_frame"]))
            self.assertEqual(Fraction(music["end_s"]) * 25, int(shot["end_frame"]))
            self.assertEqual(Fraction(music["anchor_s"]), Fraction(shot["cue_s"]))
            self.assertIn(Fraction(shot["cue_s"]) * 25, cues)

    def test_documented_beats(self):
        rows = list(beat_grid.grid(112, 30, 8, "0.25"))
        self.assertEqual((rows[0][4], rows[12][4]), (8, 200))
        self.assertAlmostEqual(float(rows[12][-1]), -11.90476, places=3)

    def test_grid_refuses_overwrite(self):
        with TemporaryDirectory(dir=ROOT, prefix=".pv-test-") as folder:
            path = Path(folder) / "grid.csv"
            args = ["--bpm", 100, "--fps", 25, "--duration", 10, "--offset", "0.20",
                    "--out", path]
            cli("beat_grid", *args)
            initial = path.read_bytes()
            self.assertIn(b"4,1,1,7.400000000,185,", initial)
            cli("beat_grid", *args, code=2)
            self.assertEqual(initial, path.read_bytes())


class MediaTests(unittest.TestCase):
    @staticmethod
    def options():
        return SimpleNamespace(fps=Fraction(25), frames=3, silent=False, size=None,
                               video_codec=None, audio_codec=None, sample_rate=None,
                               tolerance_ms=50, pix_fmt=None)

    def test_opposite_endpoint_offsets(self):
        data = {"streams": [
            {"codec_type": "video", "avg_frame_rate": "25", "duration": "0.12",
             "start_time": "0"},
            {"codec_type": "audio", "duration": "0.24", "start_time": "-0.06"}]}
        report = delivery_check.inspect_master(data, self.options())
        self.assertEqual(report["audio_minus_video_start_ms"], -60)
        self.assertEqual(report["audio_minus_video_end_ms"], 60)
        self.assertEqual(len(report["errors"]), 2)

    def test_bad_middle_timestamp(self):
        frames = [{"best_effort_timestamp_time": t} for t in ["1", "1.048", "1.08"]]
        report = {"errors": []}
        with patch.object(delivery_check, "probe", return_value={"frames": frames}):
            delivery_check.cadence("unused", report, self.options())
        self.assertEqual(len(report["errors"]), 1)
        self.assertIn("frame 1", report["errors"][0])

    def test_parser(self):
        self.assertIsNone(delivery_check.number("0/0"))
        self.assertEqual(render_preview.seconds("0.25"), Fraction(1, 4))
        cli("render_preview", "a", "b", "--start", "nan", code=2)
        cli("delivery_check", "absent.mp4", code=2)

    @unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "needs FFmpeg")
    def test_round_trip(self):
        with TemporaryDirectory(dir=ROOT, prefix=".pv-test-") as folder:
            src, cut, mute, bad = (Path(folder) / name for name in
                                   ["空 白.mp4", "cut.mp4", "silent.mp4", "bad.mp4"])
            # Disposable neutral frames and digital silence. No external fixtures.
            subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-n", "-f", "lavfi",
                            "-i", "color=gray:s=160x90:r=25:d=1", "-f", "lavfi",
                            "-i", "anullsrc=r=48000:cl=stereo:d=1", "-c:v", "libx264",
                            "-pix_fmt", "yuv420p", "-c:a", "aac", str(src)],
                           check=True, timeout=30)
            master = json.loads(cli("delivery_check", src, "--fps", 25, "--frames", 25,
                                    "--size", "160x90", "--audio-codec", "aac",
                                    "--sample-rate", 48000, "--video-codec", "h264",
                                    "--pix-fmt", "yuv420p", "--decode"))
            self.assertEqual(master["decode"], "passed")
            self.assertEqual(master["decoded_frames"], 25)
            self.assertFalse(master["errors"])
            cli("delivery_check", src, "--fps", 25, "--frames", 24, code=1)
            cli("delivery_check", src, "--fps", 24, "--size", "320x180", code=1)
            cli("render_preview", src, cut, "--start", "0.2", "--duration", "0.4",
                "--width", 128)
            result = json.loads(cli("delivery_check", cut, "--size", "128x72",
                                    "--fps", 25, "--frames", 10))
            self.assertEqual(result["audio_tracks"], 1)
            before = cut.read_bytes()
            cli("render_preview", src, cut, code=2)
            self.assertEqual(cut.read_bytes(), before)
            cli("render_preview", src, mute, "--silent")
            cli("delivery_check", mute, code=1)
            cli("delivery_check", mute, "--silent", "--decode")
            cli("render_preview", src, bad, "--start", "5", code=2)
            self.assertFalse(bad.exists())


if __name__ == "__main__":
    unittest.main()
