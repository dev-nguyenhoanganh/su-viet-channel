"""Test cho auto_edit.py. Chạy: python -m unittest discover -s tools/auto-edit/tests"""

import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import auto_edit as ae  # noqa: E402

SCRIPT = """# Tập thử
Ký hiệu: `[S##]` không tính vì chưa vào phần nào.

---

## 1. Mở (0:00–0:30)
`[S01]` `[N:ngạc nhiên]`

Một hai ba bốn.

`[S02]` Năm sáu bảy tám.

`[N:cười]` Chín mười.

## 2. Truyền thuyết (0:30–1:00)
### Hồi 1: không tính chữ
`[N:bình thường]` Một hai.

`[S03]` Ba bốn năm sáu bảy tám chín mười.

`[S04]` *(Màn hình cuối: không tính)*

---
**Ghi chú:** phần này không tính, kể cả [S99].
"""


class ParseScriptTest(unittest.TestCase):
    def setUp(self):
        self.parts = ae.parse_script(SCRIPT)

    def test_parts_and_titles(self):
        self.assertEqual([p.number for p in self.parts], [1, 2])
        self.assertEqual([p.title for p in self.parts], ["Mở", "Truyền thuyết"])

    def test_word_counts_skip_markers_headings_and_stage_directions(self):
        self.assertEqual(self.parts[0].words, 10)
        self.assertEqual(self.parts[1].words, 10)

    def test_markers_in_order_with_positions(self):
        got = [(m.kind, m.value, m.word_pos) for m in self.parts[0].markers]
        self.assertEqual(got, [("S", "S01", 0), ("N", "ngac-nhien", 0), ("S", "S02", 4), ("N", "cuoi", 8)])
        got2 = [(m.kind, m.value, m.word_pos) for m in self.parts[1].markers]
        self.assertEqual(got2, [("N", "binh-thuong", 0), ("S", "S03", 2), ("S", "S04", 10)])

    def test_text_after_separator_ignored(self):
        values = [m.value for p in self.parts for m in p.markers]
        self.assertNotIn("S99", values)


class TimelineTest(unittest.TestCase):
    def setUp(self):
        parts = ae.parse_script(SCRIPT)
        self.tl = ae.build_timeline(parts, [10.0, 20.0], gap=0.5)

    def test_total_and_part_starts(self):
        self.assertAlmostEqual(self.tl.total, 31.0)
        self.assertEqual(self.tl.part_starts, [0.0, 10.5])

    def test_segments_follow_word_ratio(self):
        got = [(s.scene, round(s.start, 2), round(s.end, 2)) for s in self.tl.segments]
        self.assertEqual(got, [
            ("S01", 0.0, 4.0),
            ("S02", 4.0, 10.5),
            ("S02", 10.5, 14.5),  # cảnh trước giữ sang phần sau
            ("S03", 14.5, 30.5),
            ("S04", 30.5, 31.0),
        ])

    def test_fades_mark_part_boundaries(self):
        flags = [(s.fade_in, s.fade_out) for s in self.tl.segments]
        self.assertEqual(flags, [(True, False), (False, True), (True, False), (False, False), (False, True)])

    def test_narrator_until_next_scene_or_part_end(self):
        got = [(n.expression, round(n.start, 2), round(n.end, 2)) for n in self.tl.narrator]
        self.assertEqual(got, [("ngac-nhien", 0.0, 4.0), ("cuoi", 8.0, 10.5), ("binh-thuong", 10.5, 14.5)])

    def test_end_hold_extends_last_part_only(self):
        tl = ae.build_timeline(ae.parse_script(SCRIPT), [10.0, 20.0], gap=0.5, tail=10.0)
        self.assertAlmostEqual(tl.total, 41.0)
        self.assertEqual((tl.segments[-1].scene, round(tl.segments[-1].end, 2)), ("S04", 41.0))

    def test_chapters(self):
        self.assertEqual(ae.chapters(self.tl), ["0:00 Mở", "0:10 Truyền thuyết"])


class LabelsTest(unittest.TestCase):
    def test_audacity_labels_override_word_ratio(self):
        labels = ae.parse_audacity_labels("0.000000\t0.000000\tS01\n\\\t200\t4000\n2,5\t2,5\tN:cười\n6.0\t6.0\tS02\n")
        self.assertEqual([(m.kind, m.value, m.time) for m in labels],
                         [("S", "S01", 0.0), ("N", "cuoi", 2.5), ("S", "S02", 6.0)])
        parts = ae.parse_script(SCRIPT)[:1]
        tl = ae.build_timeline(parts, [10.0], gap=0.0, labels={1: labels})
        self.assertEqual([(s.scene, s.start, s.end) for s in tl.segments], [("S01", 0.0, 6.0), ("S02", 6.0, 10.0)])
        self.assertEqual([(n.expression, n.start, n.end) for n in tl.narrator], [("cuoi", 2.5, 6.0)])

    def test_narrator_off_label(self):
        labels = ae.parse_audacity_labels("0\t0\tN:cười\n3\t3\tN:off\n")
        tl = ae.build_timeline(ae.parse_script(SCRIPT)[:1], [10.0], gap=0.0, labels={1: labels})
        self.assertEqual([(n.start, n.end) for n in tl.narrator], [(0.0, 3.0)])


class HelpersTest(unittest.TestCase):
    def test_slugify(self):
        self.assertEqual(ae.slugify("ngạc nhiên"), "ngac-nhien")
        self.assertEqual(ae.slugify("Bình thường"), "binh-thuong")
        self.assertEqual(ae.slugify("Đồng bào"), "dong-bao")

    def test_mouth_states_threshold_and_blips(self):
        levels = [0, 0, 0, 900, 1000, 0, 1000, 900, 0, 0, 1000, 0, 0]
        states = ae.mouth_states(levels)
        self.assertEqual(states[:3], [False, False, False])
        self.assertTrue(states[5], "khoảng lặng 1 khung giữa hai lần mở được lấp")
        self.assertFalse(states[10], "tiếng nháy 1 khung bị bỏ")

    def test_run_lengths(self):
        self.assertEqual(ae.run_lengths(["a", "a", "b", "a"]), [("a", 2), ("b", 1), ("a", 1)])

    def test_parse_srt(self):
        cues = ae.parse_srt("1\n00:00:01,000 --> 00:00:02,500\nXin chào\nbạn\n\n2\n00:00:03,000 --> 00:00:04,000\nHai\n")
        self.assertEqual(cues, [(1.0, 2.5, "Xin chào\\Nbạn"), (3.0, 4.0, "Hai")])

    def test_format_times(self):
        self.assertEqual(ae.format_clock(75.4), "1:15")
        self.assertEqual(ae.format_ass_time(3661.256), "1:01:01.26")


@unittest.skipUnless(shutil.which("ffmpeg") and shutil.which("ffprobe"), "cần ffmpeg")
class RenderSmokeTest(unittest.TestCase):
    """Dựng thử bản preview từ asset giả để chắc lệnh ffmpeg chạy được."""

    def ff(self, *args):
        subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *args], check=True)

    def test_preview_render(self):
        with tempfile.TemporaryDirectory() as tmp:
            ep = Path(tmp) / "tap-99-thu"
            assets = ep / "assets"
            for sub in ("voice", "scenes", "motion", "narrator", "music"):
                (assets / sub).mkdir(parents=True)
            (ep / "kich-ban.md").write_text(SCRIPT, encoding="utf-8")
            for n, dur in ((1, 3), (2, 4)):
                self.ff("-f", "lavfi", "-i", f"sine=frequency=220:duration={dur}", str(assets / "voice" / f"take-{n}.wav"))
            for scene, color in (("S01", "red"), ("S03", "blue")):
                self.ff("-f", "lavfi", "-i", f"color=c={color}:s=800x600", "-frames:v", "1", str(assets / "scenes" / f"{scene}.png"))
            self.ff("-f", "lavfi", "-i", "testsrc=s=320x240:d=1:r=25", str(assets / "motion" / "S02.mp4"))
            for name in ("ngac-nhien-mo", "ngac-nhien-ngam", "binh-thuong-mo", "binh-thuong-ngam", "nham-mat"):
                self.ff("-f", "lavfi", "-i", "color=c=yellow:s=200x260", "-frames:v", "1", str(assets / "narrator" / f"{name}.png"))
            self.ff("-f", "lavfi", "-i", "sine=frequency=440:duration=2", str(assets / "music" / "nhac.mp3"))

            code = ae.main([str(ep), "--preview", "--burn-subs", "--jobs", "2", "--end-hold", "2"])
            self.assertEqual(code, 0)
            out = assets / "export" / "tap-99-thu-preview.mp4"
            self.assertTrue(out.is_file())
            self.assertAlmostEqual(ae.probe_duration(out), 10.0, delta=0.2)
            self.assertIn("0:00 Mở", (assets / "export" / "chapters.txt").read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
