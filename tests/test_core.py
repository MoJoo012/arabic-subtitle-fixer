from arabic_subtitle_fixer import Cue, fix_cues, fix_text, parse_srt, to_ass, to_srt

RLM = "\u200f"


def test_punctuation_anchored():
    out = fix_text("جربت Claude Code امبارح?")
    assert out.startswith(RLM) and out.endswith(RLM)
    assert "؟" in out and "?" not in out


def test_idempotent_and_english_untouched():
    once = fix_text("ازاي الحال, يا صديقي؟")
    assert fix_text(once) == once
    assert fix_text("Hello world?") == "Hello world?"


def test_persian_letters_and_tatweel():
    assert "ي" in fix_text("یوم جمــيل")


def test_egyptian_normalization():
    assert "إزاي" in fix_text("ازاي الحال", egyptian=True)


def test_fast_cue_splits():
    cue = Cue(0.0, 2.0, " ".join(["كلمة"] * 30))
    out = fix_cues([cue])
    assert len(out) > 1
    assert out[0].start == 0.0 and out[-1].end == 2.0


def test_srt_roundtrip_and_ass_safe_zone():
    srt = "1\n00:00:00,000 --> 00:00:02,000\nازاي الحال؟\n"
    cues = fix_cues(parse_srt(srt))
    assert "00:00:00,000" in to_srt(cues)
    ass = to_ass(cues)
    assert "PlayResX: 1080" in ass and "PlayResY: 1920" in ass
    assert ",340,-1" in ass  # safe-zone margin + RTL encoding
