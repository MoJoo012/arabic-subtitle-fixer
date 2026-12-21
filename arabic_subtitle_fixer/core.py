"""Core rules: RTL anchoring, Arabic punctuation, CPS splitting, SRT->ASS 9:16."""
from __future__ import annotations

import html
import re
from dataclasses import dataclass

RLM = "\u200f"  # Right-to-Left Mark
ARABIC = re.compile(r"[\u0600-\u06FF]")
PERSIAN_MAP = {"ی": "ي", "ک": "ك", "ۀ": "ة", "ؤ": "ؤ"}
# Egyptian dialect normalization (optional): common ASR spellings -> readable form
EGYPTIAN_MAP = {
    "علشان": "عشان", "عشان كده": "عشان كده", "دلوقتي": "دلوقتي",
    "كده": "كده", "اوي": "أوي", "قوي": "أوي", "ازاي": "إزاي",
    "ايه": "إيه", "كمان": "كمان", "بس": "بس", "مش": "مش",
    "عايز": "عايز", "هيبقى": "هيبقى", "بقى": "بقى",
}


@dataclass
class Cue:
    start: float  # seconds
    end: float
    text: str

    @property
    def duration(self) -> float:
        return max(0.1, self.end - self.start)

    @property
    def cps(self) -> float:
        return len(self.text.replace(RLM, "")) / self.duration


def _has_arabic(s: str) -> bool:
    return bool(ARABIC.search(s))


def fix_text(text: str, *, egyptian: bool = False) -> str:
    """Fix one caption line. Idempotent; pure-English lines untouched."""
    t = text.strip()
    if not _has_arabic(t):
        return t
    t = t.replace(RLM, "")
    for fa, ar in PERSIAN_MAP.items():
        t = t.replace(fa, ar)
    t = t.replace("\u0640", "")  # tatweel
    # Latin punctuation next to Arabic -> Arabic punctuation
    t = re.sub(r"(?<=[\u0600-\u06FF])\?", "؟", t)
    t = re.sub(r"(?<=[\u0600-\u06FF]),", "،", t)
    t = re.sub(r"(?<=[\u0600-\u06FF]);", "؛", t)
    # spacing: no space before punctuation, one after
    t = re.sub(r"\s+([؟،؛.!:])", r"\1", t)
    t = re.sub(r"([؟،؛])\s*", r"\1 ", t).strip()
    t = re.sub(r"[ \t]{2,}", " ", t)
    if egyptian:
        for src, dst in EGYPTIAN_MAP.items():
            t = re.sub(rf"(?<!\S){re.escape(src)}(?!\S)", dst, t)
    # Anchor direction so ؟ . ! and Latin words land on the correct side
    return f"{RLM}{t}{RLM}"


def wrap_lines(text: str, max_chars: int = 32) -> list[str]:
    """Wrap into short lines for vertical video (default 32 chars/line)."""
    words, lines, cur = text.replace(RLM, "").split(), [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > max_chars:
            lines.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        lines.append(cur)
    return lines or [""]


def split_cue(cue: Cue, *, max_cps: float = 17.0, max_chars: int = 64) -> list[Cue]:
    """Split a fast/long cue into readable pieces, time shared by length."""
    plain = cue.text.replace(RLM, "")
    # Budget characters for the original time window, keeping whole words.
    limit = min(max_chars, max_cps * cue.duration)
    if len(plain) <= limit:
        return [cue]
    words = plain.split()
    chunks, cur = [], ""
    for w in words:
        if cur and len(cur) + 1 + len(w) > limit:
            chunks.append(cur)
            cur = w
        else:
            cur = f"{cur} {w}".strip()
    if cur:
        chunks.append(cur)
    if len(chunks) < 2:
        return [cue]
    total = sum(len(c) for c in chunks) or 1
    out, t = [], cue.start
    for i, c in enumerate(chunks):
        dur = cue.duration * len(c) / total
        end = cue.end if i == len(chunks) - 1 else t + dur
        out.append(Cue(round(t, 3), round(end, 3), c))
        t = end
    return out


def fix_cues(cues: list[Cue], *, egyptian: bool = False,
             max_cps: float = 17.0, max_chars: int = 64) -> list[Cue]:
    out: list[Cue] = []
    for cue in cues:
        for piece in split_cue(cue, max_cps=max_cps, max_chars=max_chars):
            lines = wrap_lines(piece.text)[:2]
            out.append(Cue(piece.start, piece.end,
                           "\n".join(fix_text(l, egyptian=egyptian) for l in lines)))
    return out


def _ts_srt(sec: float) -> str:
    ms = int(round(sec * 1000))
    h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _parse_ts(ts: str) -> float:
    """Parse SRT (HH:MM:SS,mmm) and WebVTT ([HH:]MM:SS.mmm) timestamps."""
    ts = ts.strip().replace(".", ",")
    parts = ts.split(":")
    if len(parts) == 2:  # WebVTT allows omitting the hours field
        parts = ["0", *parts]
    h, m, rest = parts
    s, ms = rest.split(",")
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")[:3]) / 1000


def parse_srt(content: str) -> list[Cue]:
    cues = []
    for block in re.split(r"\n\s*\n", content.strip()):
        lines = [l for l in block.splitlines() if l.strip()]
        timing = next((l for l in lines if "-->" in l), None)
        if not timing:
            continue
        a, b = timing.split("-->")
        text = " ".join(l for l in lines if "-->" not in l and not l.strip().isdigit())
        cues.append(Cue(_parse_ts(a), _parse_ts(b.split()[0]), text.strip()))
    return cues


_VTT_TAG = re.compile(r"<[^>]+>")


def parse_vtt(content: str) -> list[Cue]:
    """Parse WebVTT (e.g. YouTube auto-caption exports) into cues.

    Handles the WEBVTT header, NOTE/STYLE/REGION blocks, optional cue
    identifiers, cue settings after the end time, and inline tags such
    as <c>...</c> and word-timing tags <00:00:01.000>.
    """
    cues = []
    body = content.lstrip("\ufeff").replace("\r\n", "\n")
    for block in re.split(r"\n\s*\n", body.strip()):
        lines = [l for l in block.splitlines() if l.strip()]
        if not lines or lines[0].startswith(("WEBVTT", "NOTE", "STYLE", "REGION")):
            continue
        timing = next((l for l in lines if "-->" in l), None)
        if not timing:
            continue
        a, b = timing.split("-->")
        text_lines = lines[lines.index(timing) + 1:]
        text = " ".join(text_lines)
        text = html.unescape(_VTT_TAG.sub("", text)).strip()
        if text:
            cues.append(Cue(_parse_ts(a), _parse_ts(b.split()[0]), text))
    return cues


def parse_subtitles(content: str, *, filename: str = "") -> list[Cue]:
    """Parse SRT or WebVTT content, detected by extension or header."""
    if filename.lower().endswith(".vtt") or content.lstrip("\ufeff \t\r\n").startswith("WEBVTT"):
        return parse_vtt(content)
    return parse_srt(content)


def to_srt(cues: list[Cue]) -> str:
    return "\n\n".join(
        f"{i}\n{_ts_srt(c.start)} --> {_ts_srt(c.end)}\n{c.text}"
        for i, c in enumerate(cues, 1)) + "\n"


def _ts_ass(sec: float) -> str:
    cs = int(round(sec * 100))
    h, cs = divmod(cs, 360000); m, cs = divmod(cs, 6000); s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def to_ass(cues: list[Cue], *, width: int = 1080, height: int = 1920,
           font: str = "Noto Kufi Arabic", font_size: int = 64,
           margin_v: int = 340) -> str:
    """ASS with 9:16 safe-zone positioning (above Shorts UI) + RTL encoding."""
    header = f"""[Script Info]
Title: Arabic Subtitle Fixer
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font},{font_size},&H00FFFFFF,&H0000FFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,4,1,2,60,60,{margin_v},-1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events = "\n".join(
        f"Dialogue: 0,{_ts_ass(c.start)},{_ts_ass(c.end)},Default,,0,0,0,,"
        + c.text.replace("\n", "\\N")
        for c in cues)
    return header + events + "\n"
