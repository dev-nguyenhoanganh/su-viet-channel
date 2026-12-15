#!/usr/bin/env python3
"""Tự dựng bản nháp (rough cut) cho một tập Sử Việt.

Đầu vào lấy từ thư mục tập:
  episodes/tap-XX-slug/kich-ban.md      các phần "## 1." ... và mã [S##], [N:biểu cảm]
  episodes/tap-XX-slug/assets/          ảnh, cảnh động, giọng, narrator (không commit)

Chỉ cần Python 3.9+ (thư viện chuẩn) và ffmpeg/ffprobe. Xem README.md cùng thư mục.

Ví dụ:
  python tools/auto-edit/auto_edit.py episodes/tap-01-dong-bao --plan
  python tools/auto-edit/auto_edit.py episodes/tap-01-dong-bao --preview
  python tools/auto-edit/auto_edit.py episodes/tap-01-dong-bao --resolution 2160
"""

from __future__ import annotations

import argparse
import array
import math
import os
import re
import shutil
import subprocess
import sys
import unicodedata
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

# ---------------------------------------------------------------------------
# Hằng số
# ---------------------------------------------------------------------------

IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp")
VIDEO_EXTS = (".mp4", ".mov", ".webm", ".mkv")
AUDIO_EXTS = (".wav", ".flac", ".mp3", ".m4a", ".aac", ".ogg")

AI_LABEL = "Hình minh hoạ được tạo bằng AI"
AI_LABEL_SECONDS = 5.0
FADE_SECONDS = 0.25
KEN_BURNS_AMOUNT = 0.10  # zoom 100% -> 110%, theo dung-video.md
NARRATOR_HEIGHT = 0.35  # ~35% chiều cao khung
NARRATOR_MARGIN = 0.03
NARRATOR_OFF = {"off", "tat", "an"}

OPEN_SUFFIXES = ("mo", "open")
CLOSED_SUFFIXES = ("ngam", "dong", "closed")
BLINK_NAMES = ("nham-mat", "blink")

SCENE_RE = re.compile(r"\[(S\d{2,3})\]")
TOKEN_RE = re.compile(r"\[(S\d{2,3})\]|\[N:([^\]]+)\]|(\w+)", re.UNICODE)
STAGE_DIRECTION_RE = re.compile(r"\*\([^)]*\)\*")
PART_HEADING_RE = re.compile(r"^##\s+(\d+)\.\s*(.*?)\s*$")
TIME_RANGE_RE = re.compile(r"\s*\(\s*\d+:\d{2}\s*[–-]\s*\d+:\d{2}\s*\)\s*$")


# ---------------------------------------------------------------------------
# Kiểu dữ liệu
# ---------------------------------------------------------------------------


@dataclass
class Marker:
    """Một mốc trong kịch bản: cảnh [S##] hoặc narrator [N:biểu cảm]."""

    kind: str  # "S" hoặc "N"
    value: str  # "S06" hoặc slug biểu cảm, ví dụ "ngac-nhien"
    word_pos: int = 0  # số chữ lời dẫn đứng trước mốc trong phần
    time: Optional[float] = None  # giây tính từ đầu take (nếu lấy từ nhãn Audacity)


@dataclass
class Part:
    number: int
    title: str
    words: int = 0
    markers: List[Marker] = field(default_factory=list)


@dataclass
class Segment:
    """Một đoạn hình liên tục trên dòng thời gian."""

    start: float
    end: float
    scene: Optional[str]
    part: int
    fade_in: bool = False
    fade_out: bool = False

    @property
    def duration(self) -> float:
        return self.end - self.start


@dataclass
class NarratorSpan:
    start: float
    end: float
    expression: str


@dataclass
class Timeline:
    parts: List[Part]
    part_starts: List[float]
    part_durations: List[float]  # gồm cả khoảng nghỉ cuối phần
    segments: List[Segment]
    narrator: List[NarratorSpan]

    @property
    def total(self) -> float:
        if not self.part_starts:
            return 0.0
        return self.part_starts[-1] + self.part_durations[-1]


# ---------------------------------------------------------------------------
# Tiện ích chữ
# ---------------------------------------------------------------------------


def slugify(text: str) -> str:
    """'ngạc nhiên' -> 'ngac-nhien', 'Đồng bào' -> 'dong-bao'."""
    text = text.replace("đ", "d").replace("Đ", "D")
    text = unicodedata.normalize("NFKD", text)
    text = "".join(ch for ch in text if not unicodedata.combining(ch))
    text = re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").lower()
    return text


def format_clock(seconds: float) -> str:
    seconds = max(0, int(round(seconds)))
    minutes, sec = divmod(seconds, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{sec:02d}"
    return f"{minutes}:{sec:02d}"


def format_ass_time(seconds: float) -> str:
    seconds = max(0.0, seconds)
    cs = int(round(seconds * 100))
    hours, rem = divmod(cs, 360000)
    minutes, rem = divmod(rem, 6000)
    secs, cs = divmod(rem, 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{cs:02d}"


# ---------------------------------------------------------------------------
# Đọc kịch bản
# ---------------------------------------------------------------------------


def parse_script(text: str) -> List[Part]:
    """Tách kịch bản thành các phần "## N. Tên" kèm mốc cảnh và narrator.

    - Dòng "### ..." (tiêu đề hồi) không tính chữ.
    - Dòng "---" hoặc tiêu đề "## " không đánh số kết thúc phần đang đọc.
    - Chỉ dẫn sân khấu dạng *( ... )* không tính chữ.
    """
    parts: List[Part] = []
    current: Optional[Part] = None
    for raw in text.splitlines():
        line = raw.strip()
        heading = PART_HEADING_RE.match(line)
        if heading:
            title = TIME_RANGE_RE.sub("", heading.group(2)).strip()
            current = Part(number=int(heading.group(1)), title=title)
            parts.append(current)
            continue
        if line.startswith("## ") or line == "---":
            current = None
            continue
        if current is None or line.startswith("#"):
            continue
        line = STAGE_DIRECTION_RE.sub(" ", line).replace("`", " ")
        for match in TOKEN_RE.finditer(line):
            scene, narrator, word = match.groups()
            if scene:
                current.markers.append(Marker("S", scene, current.words))
            elif narrator is not None:
                current.markers.append(Marker("N", slugify(narrator), current.words))
            elif word:
                current.words += 1
    return parts


def parse_audacity_labels(text: str) -> List[Marker]:
    """Đọc file nhãn Audacity (Xuất nhãn): 'bắt_đầu<TAB>kết_thúc<TAB>nhãn'.

    Nhãn hợp lệ: 'S06', 'N:cười', 'N:off'.
    """
    markers: List[Marker] = []
    for raw in text.splitlines():
        if not raw.strip() or raw.lstrip().startswith("\\"):
            continue  # dòng '\' là dải tần số của Audacity, bỏ qua
        cols = raw.split("\t")
        if len(cols) < 3:
            cols = raw.split(None, 2)
        if len(cols) < 3:
            continue
        try:
            start = float(cols[0].replace(",", "."))
        except ValueError:
            continue
        label = cols[2].strip()
        if SCENE_RE.fullmatch(f"[{label.upper()}]"):
            markers.append(Marker("S", label.upper(), time=start))
        elif label.upper().startswith("N:"):
            markers.append(Marker("N", slugify(label[2:]), time=start))
    markers.sort(key=lambda m: m.time or 0.0)
    return markers


# ---------------------------------------------------------------------------
# Dựng dòng thời gian
# ---------------------------------------------------------------------------


def build_timeline(
    parts: Sequence[Part],
    take_durations: Sequence[float],
    gap: float,
    labels: Optional[Dict[int, List[Marker]]] = None,
    tail: float = 0.0,
) -> Timeline:
    """Chuyển mốc kịch bản thành các đoạn hình và đoạn narrator theo giây.

    Thời điểm của mốc = thời lượng take × (số chữ trước mốc / tổng số chữ phần),
    trừ khi phần đó có file nhãn Audacity.
    Narrator hiện từ mốc [N:...] đến mốc [S##] kế tiếp hoặc hết phần.
    `tail` là số giây giữ thêm ở cuối video cho màn hình kết (end screen).
    """
    labels = labels or {}
    segments: List[Segment] = []
    narrator: List[NarratorSpan] = []
    part_starts: List[float] = []
    part_durations: List[float] = []
    cursor = 0.0
    scene: Optional[str] = None

    for index, (part, take) in enumerate(zip(parts, take_durations)):
        length = take + gap + (tail if index == len(parts) - 1 else 0.0)
        part_starts.append(cursor)
        part_durations.append(length)

        if part.number in labels:
            events = [(m.time or 0.0, m) for m in labels[part.number]]
        else:
            total = part.words or 1
            events = [(take * m.word_pos / total, m) for m in part.markers]

        seg_start = 0.0
        narr_start: Optional[float] = None
        narr_expr = ""
        part_segments: List[Segment] = []

        def close_narrator(at: float) -> None:
            nonlocal narr_start
            if narr_start is not None and at - narr_start > 1e-6:
                narrator.append(NarratorSpan(cursor + narr_start, cursor + at, narr_expr))
            narr_start = None

        for t, marker in events:
            t = min(max(t, 0.0), length)
            if marker.kind == "S":
                if t - seg_start > 1e-6:
                    part_segments.append(Segment(cursor + seg_start, cursor + t, scene, part.number))
                seg_start = t
                scene = marker.value
                close_narrator(t)
            else:
                close_narrator(t)
                if marker.value not in NARRATOR_OFF:
                    narr_start = t
                    narr_expr = marker.value
        if length - seg_start > 1e-6:
            part_segments.append(Segment(cursor + seg_start, cursor + length, scene, part.number))
        close_narrator(length)

        if part_segments:
            part_segments[0].fade_in = True
            part_segments[-1].fade_out = True
        segments.extend(part_segments)
        cursor += length

    return Timeline(list(parts), part_starts, part_durations, segments, narrator)


def chapters(timeline: Timeline) -> List[str]:
    return [f"{format_clock(start)} {part.title}" for part, start in zip(timeline.parts, timeline.part_starts)]


# ---------------------------------------------------------------------------
# Nhép miệng
# ---------------------------------------------------------------------------


def mouth_states(levels: Sequence[float]) -> List[bool]:
    """True = miệng mở. Ngưỡng thích nghi theo độ ồn nền và độ lớn giọng."""
    if not levels:
        return []
    ordered = sorted(levels)
    floor = ordered[int(0.2 * (len(ordered) - 1))]
    loud = ordered[int(0.9 * (len(ordered) - 1))]
    if loud - floor < 1e-9:
        return [False] * len(levels)
    threshold = floor + 0.3 * (loud - floor)
    states = [lvl > threshold for lvl in levels]
    # Bỏ nháy 1 khung: mở-đóng-mở -> mở; đóng-mở-đóng -> đóng.
    for i in range(1, len(states) - 1):
        if states[i - 1] == states[i + 1] != states[i]:
            states[i] = states[i - 1]
    return states


def run_lengths(items: Sequence[str]) -> List[Tuple[str, int]]:
    out: List[Tuple[str, int]] = []
    for item in items:
        if out and out[-1][0] == item:
            out[-1] = (item, out[-1][1] + 1)
        else:
            out.append((item, 1))
    return out


# ---------------------------------------------------------------------------
# Tìm asset
# ---------------------------------------------------------------------------


def find_file(folder: Path, stem: str, exts: Sequence[str]) -> Optional[Path]:
    if not folder.is_dir():
        return None
    wanted = stem.lower()
    for path in sorted(folder.iterdir()):
        if path.is_file() and path.stem.lower() == wanted and path.suffix.lower() in exts:
            return path
    return None


@dataclass
class SceneAsset:
    kind: str  # "motion" | "still" | "graphic" | "missing" | "black"
    path: Optional[Path] = None


def find_scene(assets: Path, scene: Optional[str]) -> SceneAsset:
    if scene is None:
        return SceneAsset("black")
    for kind, sub, exts in (
        ("motion", "motion", VIDEO_EXTS),
        ("graphic", "graphics", IMAGE_EXTS),
        ("still", "scenes", IMAGE_EXTS),
    ):
        path = find_file(assets / sub, scene, exts)
        if path:
            return SceneAsset(kind, path)
    return SceneAsset("missing")


def find_take(assets: Path, number: int) -> Optional[Path]:
    for folder in (assets / "voice", assets):
        path = find_file(folder, f"take-{number}", AUDIO_EXTS)
        if path:
            return path
    return None


def find_narrator(assets: Path, expression: str) -> Optional[Tuple[Path, Path]]:
    """Trả về (ảnh miệng mở, ảnh miệng ngậm) cho một biểu cảm."""
    folder = assets / "narrator"
    for expr in (expression, "binh-thuong"):
        open_img = next((p for s in OPEN_SUFFIXES if (p := find_file(folder, f"{expr}-{s}", IMAGE_EXTS))), None)
        closed_img = next((p for s in CLOSED_SUFFIXES if (p := find_file(folder, f"{expr}-{s}", IMAGE_EXTS))), None)
        single = find_file(folder, expr, IMAGE_EXTS)
        if open_img or closed_img or single:
            open_img = open_img or single or closed_img
            closed_img = closed_img or single or open_img
            return open_img, closed_img  # type: ignore[return-value]
    return None


def find_blink(assets: Path) -> Optional[Path]:
    for name in BLINK_NAMES:
        path = find_file(assets / "narrator", name, IMAGE_EXTS)
        if path:
            return path
    return None


def find_first(folder: Path, exts: Sequence[str]) -> Optional[Path]:
    if not folder.is_dir():
        return None
    files = [p for p in sorted(folder.iterdir()) if p.is_file() and p.suffix.lower() in exts]
    return files[0] if files else None


def find_subtitles(assets: Path) -> Optional[Path]:
    for folder in (assets / "subtitles", assets):
        path = find_file(folder, "phu-de", (".srt",))
        if path:
            return path
    return None


# ---------------------------------------------------------------------------
# ffmpeg
# ---------------------------------------------------------------------------


class ToolError(RuntimeError):
    pass


def ffmpeg_bin(name: str) -> str:
    env = os.environ.get(name.upper())
    path = env or shutil.which(name)
    if not path:
        raise ToolError(
            f"Không tìm thấy {name}. Cài ffmpeg (miễn phí) rồi mở lại terminal. "
            "Windows: winget install Gyan.FFmpeg · macOS: brew install ffmpeg"
        )
    return path


def run(cmd: Sequence[str], cwd: Optional[Path] = None) -> subprocess.CompletedProcess:
    proc = subprocess.run(list(cmd), cwd=cwd, capture_output=True)
    if proc.returncode != 0:
        tail = proc.stderr.decode("utf-8", "replace").strip().splitlines()[-15:]
        raise ToolError("Lệnh ffmpeg lỗi:\n  " + " ".join(map(str, cmd)) + "\n" + "\n".join(tail))
    return proc


def probe_duration(path: Path) -> float:
    proc = run([
        ffmpeg_bin("ffprobe"), "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", str(path),
    ])
    try:
        return float(proc.stdout.decode().strip())
    except ValueError as exc:
        raise ToolError(f"Không đọc được thời lượng của {path}") from exc


def concat_line(path: Path) -> str:
    return "file '" + path.resolve().as_posix().replace("'", "'\\''") + "'"


# ---------------------------------------------------------------------------
# Render
# ---------------------------------------------------------------------------


@dataclass
class RenderSettings:
    width: int
    height: int
    fps: int
    kb_scale: int
    preset: str
    crf: int
    final_crf: int
    font: str
    gap: float
    tail: float
    burn_subs: bool
    music: bool
    music_db: float
    loudnorm: bool
    jobs: int


def ken_burns_filter(index: int, frames: int, s: RenderSettings) -> str:
    n = max(frames - 1, 1)
    a = KEN_BURNS_AMOUNT
    center_x = "iw/2-(iw/zoom/2)"
    center_y = "ih/2-(ih/zoom/2)"
    variants = [
        (f"1+{a}*on/{n}", center_x, center_y),  # zoom vào
        (f"1+{a}-{a}*on/{n}", center_x, center_y),  # zoom ra
        (f"1+{a}", f"(iw-iw/zoom)*on/{n}", center_y),  # lia sang phải
        (f"1+{a}", f"(iw-iw/zoom)*(1-on/{n})", center_y),  # lia sang trái
    ]
    z, x, y = variants[index % len(variants)]
    big_w, big_h = s.width * s.kb_scale, s.height * s.kb_scale
    return (
        f"scale={big_w}:{big_h}:force_original_aspect_ratio=increase,crop={big_w}:{big_h},setsar=1,"
        f"zoompan=z='{z}':x='{x}':y='{y}':d={frames}:s={s.width}x{s.height}:fps={s.fps}"
    )


def cover_filter(s: RenderSettings) -> str:
    return (
        f"scale={s.width}:{s.height}:force_original_aspect_ratio=increase,"
        f"crop={s.width}:{s.height},setsar=1"
    )


def render_segment(index: int, seg: Segment, frames: int, asset: SceneAsset, out: Path, s: RenderSettings) -> None:
    dur = frames / s.fps
    ff = ffmpeg_bin("ffmpeg")
    if asset.kind == "still":
        inputs = ["-framerate", str(s.fps), "-i", str(asset.path)]
        chain = ken_burns_filter(index, frames, s)
    elif asset.kind == "graphic":
        inputs = ["-loop", "1", "-framerate", str(s.fps), "-i", str(asset.path)]
        chain = cover_filter(s)
    elif asset.kind == "motion":
        inputs = ["-i", str(asset.path)]
        chain = f"{cover_filter(s)},fps={s.fps},tpad=stop_mode=clone:stop_duration={dur + 1:.3f}"
    else:
        color = "0x000000" if asset.kind == "black" else "0x1d1a16"
        inputs = ["-f", "lavfi", "-i", f"color=c={color}:s={s.width}x{s.height}:r={s.fps}"]
        chain = "setsar=1"
    fade = min(FADE_SECONDS, dur / 3)
    if seg.fade_in:
        chain += f",fade=t=in:st=0:d={fade:.3f}"
    if seg.fade_out:
        chain += f",fade=t=out:st={max(dur - fade, 0):.3f}:d={fade:.3f}"
    chain += ",format=yuv420p"
    run([
        ff, "-hide_banner", "-loglevel", "error", "-y", *inputs,
        "-vf", chain, "-frames:v", str(frames), "-r", str(s.fps), "-an",
        "-c:v", "libx264", "-preset", s.preset, "-crf", str(s.crf), "-pix_fmt", "yuv420p",
        str(out),
    ])


def build_voice(takes: Sequence[Path], gap: float, tail: float, out: Path) -> None:
    ff = ffmpeg_bin("ffmpeg")
    cmd: List[str] = [ff, "-hide_banner", "-loglevel", "error", "-y"]
    for take in takes:
        cmd += ["-i", str(take)]
    last = len(takes) - 1
    chains = [
        f"[{i}:a]aresample=48000,aformat=sample_fmts=fltp:channel_layouts=stereo,"
        f"apad=pad_dur={gap + (tail if i == last else 0.0):.3f}[a{i}]"
        for i in range(len(takes))
    ]
    joined = "".join(f"[a{i}]" for i in range(len(takes)))
    graph = ";".join(chains) + f";{joined}concat=n={len(takes)}:v=0:a=1[out]"
    run(cmd + ["-filter_complex", graph, "-map", "[out]", "-c:a", "pcm_s16le", str(out)])


def voice_levels(voice: Path, fps: int, total_frames: int) -> List[float]:
    """RMS của giọng cho từng khung hình (mono 8 kHz)."""
    rate = 8000
    proc = run([
        ffmpeg_bin("ffmpeg"), "-hide_banner", "-loglevel", "error", "-i", str(voice),
        "-ac", "1", "-ar", str(rate), "-f", "s16le", "-",
    ])
    samples = array.array("h")
    samples.frombytes(proc.stdout[: len(proc.stdout) // 2 * 2])
    if sys.byteorder == "big":
        samples.byteswap()
    per_frame = rate / fps
    levels: List[float] = []
    for f in range(total_frames):
        a, b = int(f * per_frame), int((f + 1) * per_frame)
        chunk = samples[a:b]
        if not chunk:
            levels.append(0.0)
            continue
        levels.append(math.sqrt(sum(x * x for x in chunk) / len(chunk)))
    return levels


def prepare_narrator_image(src: Path, out: Path, box: int) -> None:
    run([
        ffmpeg_bin("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-i", str(src),
        "-vf", f"scale={box}:{box}:force_original_aspect_ratio=decrease,format=rgba,"
               f"pad={box}:{box}:(ow-iw)/2:oh-ih:color=black@0",
        "-frames:v", "1", str(out),
    ])


def build_narrator_track(
    timeline: Timeline, assets: Path, voice: Path, work: Path, s: RenderSettings, total_frames: int
) -> Optional[Path]:
    """Tạo danh sách ảnh narrator theo khung (concat demuxer) để overlay."""
    if not timeline.narrator:
        return None
    box = int(round(s.height * NARRATOR_HEIGHT))
    cache: Dict[Path, Path] = {}

    def prepared(src: Path) -> Path:
        if src not in cache:
            dst = work / f"narrator-{len(cache):02d}.png"
            prepare_narrator_image(src, dst, box)
            cache[src] = dst
        return cache[src]

    blank = work / "narrator-blank.png"
    run([
        ffmpeg_bin("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y",
        "-f", "lavfi", "-i", f"color=c=black@0.0:s={box}x{box},format=rgba", "-frames:v", "1", str(blank),
    ])
    blink_src = find_blink(assets)
    blink = prepared(blink_src) if blink_src else None

    frames = [str(blank)] * total_frames
    levels = voice_levels(voice, s.fps, total_frames)
    mouth = mouth_states(levels)
    missing: List[str] = []
    for span in timeline.narrator:
        pair = find_narrator(assets, span.expression)
        if not pair:
            missing.append(span.expression)
            continue
        open_img, closed_img = prepared(pair[0]), prepared(pair[1])
        a, b = int(round(span.start * s.fps)), min(int(round(span.end * s.fps)), total_frames)
        next_blink = a + int(1.5 * s.fps)
        f = a
        while f < b:
            if blink and f >= next_blink and not mouth[f]:
                for k in range(f, min(f + max(3, s.fps // 8), b)):
                    frames[k] = str(blink)
                f = min(f + max(3, s.fps // 8), b)
                next_blink = f + int((3.2 + (f % 7) * 0.3) * s.fps)
                continue
            frames[f] = str(open_img if mouth[f] else closed_img)
            f += 1
    if missing:
        print(f"  ! Thiếu ảnh narrator cho: {', '.join(sorted(set(missing)))} (bỏ qua đoạn đó)")
    if all(fr == str(blank) for fr in frames):
        return None

    listing = work / "narrator.txt"
    lines = ["ffconcat version 1.0"]
    for image, count in run_lengths(frames):
        lines.append(concat_line(Path(image)))
        lines.append(f"duration {count / s.fps:.6f}")
    lines.append(concat_line(Path(frames[-1])))
    listing.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return listing


def parse_srt(text: str) -> List[Tuple[float, float, str]]:
    cues = []
    time_re = re.compile(r"(\d+):(\d+):(\d+)[,.](\d+)\s*-->\s*(\d+):(\d+):(\d+)[,.](\d+)")
    for block in re.split(r"\n\s*\n", text.replace("\r", "").strip()):
        lines = block.split("\n")
        for i, line in enumerate(lines):
            m = time_re.search(line)
            if m:
                g = [int(x) for x in m.groups()]
                start = g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000
                end = g[4] * 3600 + g[5] * 60 + g[6] + g[7] / 1000
                body = "\\N".join(l.strip() for l in lines[i + 1 :] if l.strip())
                cues.append((start, end, body))
                break
    return cues


def ass_text(text: str) -> str:
    return text.replace("{", "(").replace("}", ")")


def write_overlay_ass(
    timeline: Timeline, assets: Path, out: Path, s: RenderSettings, missing: Sequence[Segment]
) -> None:
    w, h = s.width, s.height
    label_size = max(12, int(h * 0.026))
    sub_size = max(14, int(h * 0.05))
    margin = int(h * 0.03)
    lines = [
        "[Script Info]",
        "ScriptType: v4.00+",
        f"PlayResX: {w}",
        f"PlayResY: {h}",
        "WrapStyle: 0",
        "ScaledBorderAndShadow: yes",
        "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
        "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, "
        "Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Label,{s.font},{label_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,"
        f"{max(1, label_size // 12)},0,1,{margin},{margin},{margin},1",
        f"Style: Sub,{s.font},{sub_size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,0,0,0,0,100,100,0,0,1,"
        f"{max(2, sub_size // 12)},0,2,{margin * 3},{margin * 3},{int(h * 0.08)},1",
        f"Style: Missing,{s.font},{sub_size},&H0066CCFF,&H00FFFFFF,&H00000000,&H80000000,1,0,0,0,100,100,0,0,1,"
        f"2,0,5,{margin},{margin},{margin},1",
        "",
        "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text",
        f"Dialogue: 1,{format_ass_time(0)},{format_ass_time(min(AI_LABEL_SECONDS, timeline.total))},"
        f"Label,,0,0,0,,{AI_LABEL}",
    ]
    for seg in missing:
        lines.append(
            f"Dialogue: 0,{format_ass_time(seg.start)},{format_ass_time(seg.end)},Missing,,0,0,0,,"
            f"{seg.scene} · chưa có ảnh"
        )
    if s.burn_subs:
        srt = find_subtitles(assets)
        if srt:
            for start, end, body in parse_srt(srt.read_text(encoding="utf-8-sig")):
                lines.append(
                    f"Dialogue: 0,{format_ass_time(start)},{format_ass_time(end)},Sub,,0,0,0,,{ass_text(body)}"
                )
        else:
            print("  ! --burn-subs: không thấy phu-de.srt trong assets/ hoặc assets/subtitles/")
    out.write_text("\n".join(lines) + "\n", encoding="utf-8")


def render(episode: Path, assets: Path, output: Path, s: RenderSettings, keep_work: bool) -> None:
    parts, takes, labels = load_episode(episode, assets, require_takes=True)
    durations = [probe_duration(t) for t in takes]  # type: ignore[arg-type]
    timeline = build_timeline(parts, durations, s.gap, labels, s.tail)
    total_frames = int(round(timeline.total * s.fps))

    work = output.parent / ".work"
    work.mkdir(parents=True, exist_ok=True)
    output.parent.mkdir(parents=True, exist_ok=True)

    print(f"1/4 Ghép giọng {len(takes)} take ({format_clock(timeline.total)})")
    voice = work / "voice-mix.wav"
    build_voice(takes, s.gap, s.tail, voice)  # type: ignore[arg-type]

    print(f"2/4 Dựng {len(timeline.segments)} đoạn hình")
    jobs = []
    missing: List[Segment] = []
    clip_paths: List[Path] = []
    for i, seg in enumerate(timeline.segments):
        a, b = int(round(seg.start * s.fps)), int(round(seg.end * s.fps))
        if b <= a:
            continue
        asset = find_scene(assets, seg.scene)
        if asset.kind == "missing":
            missing.append(seg)
        clip = work / f"clip-{i:03d}.mp4"
        clip_paths.append(clip)
        jobs.append((i, seg, b - a, asset, clip))

    def do(job):
        i, seg, frames, asset, clip = job
        render_segment(i, seg, frames, asset, clip, s)
        return f"   {seg.scene or '(đen)'} · {asset.kind} · {frames / s.fps:.1f}s"

    with ThreadPoolExecutor(max_workers=s.jobs) as pool:
        for line in pool.map(do, jobs):
            print(line)

    base = work / "base.mp4"
    listing = work / "clips.txt"
    listing.write_text("\n".join(concat_line(p) for p in clip_paths) + "\n", encoding="utf-8")
    run([ffmpeg_bin("ffmpeg"), "-hide_banner", "-loglevel", "error", "-y", "-f", "concat", "-safe", "0",
         "-i", str(listing), "-c", "copy", str(base)])

    print("3/4 Narrator nhép miệng, nhãn AI, phụ đề")
    narrator_list = build_narrator_track(timeline, assets, voice, work, s, total_frames)
    write_overlay_ass(timeline, assets, work / "overlay.ass", s, missing)

    print("4/4 Xuất video")
    music = find_first(assets / "music", AUDIO_EXTS) if s.music else None
    cmd: List[str] = [ffmpeg_bin("ffmpeg"), "-hide_banner", "-loglevel", "error", "-stats", "-y",
                      "-i", str(base.resolve())]
    idx = 1
    nar_idx = voice_idx = music_idx = None
    if narrator_list:
        cmd += ["-f", "concat", "-safe", "0", "-i", str(narrator_list.resolve())]
        nar_idx, idx = idx, idx + 1
    cmd += ["-i", str(voice.resolve())]
    voice_idx, idx = idx, idx + 1
    if music:
        cmd += ["-stream_loop", "-1", "-i", str(music.resolve())]
        music_idx, idx = idx, idx + 1

    total = timeline.total
    graph: List[str] = []
    video = "[0:v]"
    if nar_idx is not None:
        m = int(s.height * NARRATOR_MARGIN)
        graph.append(f"[{nar_idx}:v]fps={s.fps},format=rgba[nar]")
        graph.append(f"{video}[nar]overlay=W-w-{m}:H-h-{m}:eof_action=pass:format=auto[vn]")
        video = "[vn]"
    graph.append(f"{video}ass=overlay.ass,format=yuv420p[vout]")
    audio = f"[{voice_idx}:a]"
    if music_idx is not None:
        graph.append(
            f"[{music_idx}:a]aresample=48000,aformat=channel_layouts=stereo,volume={s.music_db}dB,"
            f"atrim=0:{total:.3f},afade=t=in:d=2,afade=t=out:st={max(total - 3, 0):.3f}:d=3[mus]"
        )
        graph.append(f"{audio}[mus]amix=inputs=2:duration=first:normalize=0[mix]")
        audio = "[mix]"
    if s.loudnorm:
        graph.append(f"{audio}loudnorm=I=-14:TP=-1.5:LRA=11,aresample=48000[aout]")
        audio = "[aout]"
    cmd += [
        "-filter_complex", ";".join(graph), "-map", "[vout]", "-map", audio,
        "-t", f"{total:.3f}", "-r", str(s.fps),
        "-c:v", "libx264", "-preset", s.preset, "-crf", str(s.final_crf), "-profile:v", "high",
        "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "320k", "-ar", "48000",
        "-movflags", "+faststart", str(output.resolve()),
    ]
    run(cmd, cwd=work)

    chapter_lines = chapters(timeline)
    (output.parent / "chapters.txt").write_text("\n".join(chapter_lines) + "\n", encoding="utf-8")
    shutil.copyfile(voice, output.parent / "voice-mix.wav")
    if not keep_work:
        shutil.rmtree(work, ignore_errors=True)

    print(f"\nXong: {output}")
    print("Mục lục cho mo-ta-youtube.md (cũng lưu ở chapters.txt):")
    for line in chapter_lines:
        print(f"  {line}")
    if missing:
        print(f"\nCòn {len(missing)} đoạn chưa có ảnh (hiện chữ cam trên nền tối): "
              + ", ".join(sorted({seg.scene or '?' for seg in missing})))


# ---------------------------------------------------------------------------
# Kế hoạch (không cần ffmpeg nếu chưa có giọng)
# ---------------------------------------------------------------------------


def load_episode(episode: Path, assets: Path, require_takes: bool):
    script = episode / "kich-ban.md"
    if not script.is_file():
        raise ToolError(f"Không thấy {script}")
    parts = parse_script(script.read_text(encoding="utf-8"))
    if not parts:
        raise ToolError("Kịch bản không có phần nào dạng '## 1. Tên phần'")
    takes = [find_take(assets, p.number) for p in parts]
    if require_takes:
        lacking = [f"take-{p.number}" for p, t in zip(parts, takes) if t is None]
        if lacking:
            raise ToolError(
                "Thiếu file giọng: " + ", ".join(lacking)
                + f". Đặt vào {assets / 'voice'} (wav/mp3/m4a/flac)."
            )
    labels: Dict[int, List[Marker]] = {}
    for p in parts:
        label_file = find_file(assets / "labels", f"take-{p.number}", (".txt",))
        if label_file:
            labels[p.number] = parse_audacity_labels(label_file.read_text(encoding="utf-8-sig"))
    return parts, takes, labels


def plan(episode: Path, assets: Path, gap: float, tail: float, wpm: float) -> None:
    parts, takes, labels = load_episode(episode, assets, require_takes=False)
    durations: List[float] = []
    estimated = False
    for part, take in zip(parts, takes):
        if take is not None and shutil.which(os.environ.get("FFPROBE", "ffprobe")):
            durations.append(probe_duration(take))
        else:
            durations.append(part.words / wpm * 60)
            estimated = True
    timeline = build_timeline(parts, durations, gap, labels, tail)

    print(f"Tập: {episode.name} · {sum(p.words for p in parts)} chữ lời dẫn · "
          f"dài khoảng {format_clock(timeline.total)}"
          + (f" (ước theo {wpm:.0f} chữ/phút vì chưa đủ take)" if estimated else ""))
    print()
    current_part = None
    for seg in timeline.segments:
        if seg.part != current_part:
            current_part = seg.part
            part = next(p for p in parts if p.number == seg.part)
            source = "nhãn Audacity" if seg.part in labels else "tỉ lệ số chữ"
            take = takes[parts.index(part)]
            print(f"Phần {part.number}: {part.title} · take-{part.number}: "
                  f"{take.name if take else 'CHƯA CÓ'} · mốc theo {source}")
        asset = find_scene(assets, seg.scene)
        narr = [n.expression for n in timeline.narrator if n.start < seg.end and n.end > seg.start]
        narr_text = f" · narrator: {', '.join(dict.fromkeys(narr))}" if narr else ""
        print(f"  {format_clock(seg.start):>6}  {seg.scene or '(đen)':<5} {seg.duration:5.1f}s  "
              f"{asset.kind}{narr_text}")

    print("\nMục lục dự kiến:")
    for line in chapters(timeline):
        print(f"  {line}")

    needed_scenes = sorted({seg.scene for seg in timeline.segments if seg.scene})
    missing_scenes = [sc for sc in needed_scenes if find_scene(assets, sc).kind == "missing"]
    expressions = sorted({n.expression for n in timeline.narrator})
    missing_narr = [e for e in expressions if not find_narrator(assets, e)]
    missing_takes = [f"take-{p.number}" for p, t in zip(parts, takes) if t is None]
    print("\nCòn thiếu:")
    print(f"  Giọng ({assets / 'voice'}): {', '.join(missing_takes) or 'đủ'}")
    print(f"  Ảnh/cảnh ({assets / 'scenes'} | motion | graphics): {', '.join(missing_scenes) or 'đủ'}")
    print(f"  Narrator ({assets / 'narrator'}): "
          + (", ".join(f"{e}-mo.png + {e}-ngam.png" for e in missing_narr) or "đủ")
          + ("" if find_blink(assets) else " · nham-mat.png (tuỳ chọn)"))
    print(f"  Nhạc nền ({assets / 'music'}, tuỳ chọn): {'có' if find_first(assets / 'music', AUDIO_EXTS) else 'chưa có'}")


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------


def main(argv: Optional[Sequence[str]] = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")  # type: ignore[attr-defined]
        except (AttributeError, ValueError):
            pass

    parser = argparse.ArgumentParser(description="Tự dựng bản nháp video cho một tập Sử Việt.")
    parser.add_argument("episode", type=Path, help="Thư mục tập, ví dụ episodes/tap-01-dong-bao")
    parser.add_argument("--assets", type=Path, help="Thư mục asset (mặc định: <tập>/assets)")
    parser.add_argument("--out", type=Path, help="File xuất (mặc định: assets/export/<tập>-rough.mp4)")
    parser.add_argument("--plan", action="store_true", help="Chỉ in dòng thời gian và asset còn thiếu")
    parser.add_argument("--preview", action="store_true", help="Bản xem nhanh 640x360, dựng rất nhanh")
    parser.add_argument("--resolution", type=int, default=1080, choices=(720, 1080, 1440, 2160),
                        help="Chiều cao khung hình (mặc định 1080; 2160 = 4K)")
    parser.add_argument("--fps", type=int, default=30)
    parser.add_argument("--gap", type=float, default=0.5, help="Giây nghỉ giữa các phần (mặc định 0.5)")
    parser.add_argument("--end-hold", type=float, default=10,
                        help="Giây giữ thêm ở cuối cho màn hình kết của YouTube (mặc định 10)")
    parser.add_argument("--wpm", type=float, default=155, help="Chữ/phút để ước thời lượng khi chưa có giọng")
    parser.add_argument("--burn-subs", action="store_true", help="In phụ đề phu-de.srt lên hình")
    parser.add_argument("--no-music", action="store_true", help="Không chèn nhạc nền")
    parser.add_argument("--music-db", type=float, default=-26, help="Âm lượng nhạc nền (dB, mặc định -26)")
    parser.add_argument("--no-loudnorm", action="store_true", help="Không chuẩn hoá âm lượng về -14 LUFS")
    parser.add_argument("--font", default="Arial", help="Font cho nhãn AI và phụ đề (cần có dấu tiếng Việt)")
    parser.add_argument("--jobs", type=int, default=max(1, min(4, (os.cpu_count() or 2) // 2)),
                        help="Số đoạn dựng song song")
    parser.add_argument("--keep-work", action="store_true", help="Giữ thư mục tạm .work để kiểm tra")
    args = parser.parse_args(argv)

    episode = args.episode
    assets = args.assets or episode / "assets"
    try:
        if args.plan:
            plan(episode, assets, args.gap, args.end_hold, args.wpm)
            return 0
        height = 360 if args.preview else args.resolution
        width = int(round(height * 16 / 9 / 2)) * 2
        settings = RenderSettings(
            width=width, height=height, fps=args.fps,
            kb_scale=1 if args.preview else 2,
            preset="ultrafast" if args.preview else "medium",
            crf=28 if args.preview else 14,
            final_crf=28 if args.preview else 17,
            font=args.font, gap=args.gap, tail=args.end_hold, burn_subs=args.burn_subs,
            music=not args.no_music, music_db=args.music_db,
            loudnorm=not args.no_loudnorm, jobs=max(1, args.jobs),
        )
        suffix = "preview" if args.preview else "rough"
        output = args.out or assets / "export" / f"{episode.resolve().name}-{suffix}.mp4"
        render(episode, assets, output, settings, args.keep_work)
        return 0
    except ToolError as exc:
        print(f"Lỗi: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
