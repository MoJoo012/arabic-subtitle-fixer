# Arabic Subtitle Fixer · مصلّح الترجمة العربية

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.9%2B-blue.svg)]()
[![PRs Welcome](https://img.shields.io/badge/PRs-welcome-brightgreen.svg)]()

**Arabic captions break in every editor**: the ؟ jumps to the wrong side,
English words scramble the line, letters disconnect, and long lines fly past
faster than anyone can read. This tiny free tool fixes an `.srt` in one command
and exports a Shorts-ready `.ass` positioned inside the 9:16 safe zone.

الترجمة العربية بتتكسر في كل برامج المونتاج: علامة الاستفهام بتروح الناحية
الغلط، والكلمات الإنجليزية بتلخبط السطر، والسطور الطويلة بتعدي أسرع من القراءة.
الأداة دي بتصلّح ملف الترجمة بأمر واحد وتصدّره جاهزًا للشورتس والريلز.

## What it does · بيعمل إيه

- ⚓ **RTL anchoring** — invisible Right-to-Left Marks so punctuation and
  Latin words (Claude, YouTube…) sit on the correct side
- ؟ **Arabic punctuation** — `? , ;` next to Arabic become `؟ ، ؛`
- ي **Persian look-alikes** — `ی ک` become `ي ك`, tatweel removed
- ⏱️ **Reading-speed splitting** — cues faster than 17 chars/sec are split
  into readable pieces, time shared proportionally. Set the threshold with
  `--cps` (alias for `--max-cps`). A lower value makes smaller chunks without
  extending the original cue or changing the video's timing.
- 📱 **9:16 safe-zone ASS** — `SRT → ASS` at 1080×1920, captions lifted
  above the Shorts/Reels UI, RTL encoding (`-1`) for libass/ffmpeg
- 🇪🇬 **Egyptian dialect mode** (optional) — normalizes common ASR spellings
  like ازاي → إزاي, اوي → أوي
- 🔁 **Idempotent** — running it twice changes nothing; English lines untouched
- 🔒 **100% local** — no upload, no account, no API key, zero dependencies

## Usage · الاستخدام

```bash
python -m arabic_subtitle_fixer.cli examples/broken.srt          # -> broken.fixed.srt
python -m arabic_subtitle_fixer.cli examples/broken.vtt          # WebVTT (YouTube captions) -> broken.fixed.srt
python -m arabic_subtitle_fixer.cli examples/broken.srt --ass    # -> broken.fixed.ass (9:16)
python -m arabic_subtitle_fixer.cli in.srt --egyptian -o out.srt
python -m arabic_subtitle_fixer.cli in.srt --cps 12 -o shorter.srt
```

Burn the ASS into a Short with ffmpeg:

```bash
ffmpeg -i in.mp4 -vf "ass=broken.fixed.ass" -c:a copy out.mp4
```

## Example · مثال

Before: `جربت Claude Code امبارح?`
After: `‏جربت Claude Code امبارح؟‏` — question mark on the correct side,
English in place, line anchored right-to-left.

## Tests

```bash
python -m pytest tests/ -q
```

## Contributing · المساهمة

Dialect packs (Levantine, Gulf, Maghrebi) and karaoke word
highlighting are wanted — see Issues. PRs welcome!

## License

MIT — free forever.
