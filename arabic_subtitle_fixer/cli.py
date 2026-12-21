"""CLI: arabic-subtitle-fixer input.srt|input.vtt [-o out] [--ass] [--egyptian] [--cps N]"""
import argparse
import math
import sys
from pathlib import Path

from .core import fix_cues, parse_subtitles, to_ass, to_srt


def main(argv=None) -> int:
    p = argparse.ArgumentParser(prog="arabic-subtitle-fixer",
        description="Fix Arabic RTL subtitles for Shorts/Reels (SRT/VTT -> SRT/ASS 9:16).")
    p.add_argument("input", help="input .srt or .vtt file (UTF-8)")
    p.add_argument("-o", "--output", help="output file (default: input.fixed.srt/.ass)")
    p.add_argument("--ass", action="store_true",
                   help="export ASS with 9:16 safe-zone positioning")
    p.add_argument("--egyptian", action="store_true",
                   help="normalize common Egyptian dialect spellings")
    p.add_argument("--max-cps", "--cps", type=float, default=17.0, metavar="N",
                   help="reading-speed split threshold, chars/sec (default 17)")
    args = p.parse_args(argv)
    if not math.isfinite(args.max_cps) or args.max_cps <= 0:
        p.error("--cps/--max-cps must be a positive finite number")

    src = Path(args.input)
    cues = parse_subtitles(src.read_text(encoding="utf-8-sig"), filename=src.name)
    if not cues:
        print("No cues found.", file=sys.stderr)
        return 1
    fixed = fix_cues(cues, egyptian=args.egyptian, max_cps=args.max_cps)
    out = Path(args.output) if args.output else src.with_suffix(
        ".fixed.ass" if args.ass else ".fixed.srt")
    out.write_text(to_ass(fixed) if args.ass else to_srt(fixed), encoding="utf-8")
    print(f"{len(cues)} cues -> {len(fixed)} cues  |  {out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
