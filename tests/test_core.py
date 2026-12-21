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


def test_reading_speed_can_split_a_short_cue():
    cue = Cue(1.0, 2.0, "مرحبا بالعالم")
    assert len(fix_cues([cue])) == 1
    parts = fix_cues([cue], max_cps=10)
    assert [part.text.strip(RLM) for part in parts] == ["مرحبا", "بالعالم"]
    assert parts[0].start == cue.start
    assert parts[0].end == parts[1].start
    assert parts[1].end == cue.end


def test_cli_cps_alias(tmp_path):
    from arabic_subtitle_fixer.cli import main

    src = tmp_path / "input.srt"
    src.write_text("1\n00:00:01,000 --> 00:00:02,000\nمرحبا بالعالم\n", encoding="utf-8")
    for flag in ("--cps", "--max-cps"):
        dst = tmp_path / (flag + ".srt")
        assert main([str(src), flag, "10.5", "-o", str(dst)]) == 0
        assert len(parse_srt(dst.read_text(encoding="utf-8"))) == 2


def test_cli_rejects_invalid_cps():
    import pytest
    from arabic_subtitle_fixer.cli import main

    for value in ("0", "-1", "nan", "inf"):
        with pytest.raises(SystemExit) as exc:
            main(["input.srt", "--cps", value])
        assert exc.value.code == 2


def test_srt_roundtrip_and_ass_safe_zone():
    srt = "1\n00:00:00,000 --> 00:00:02,000\nازاي الحال؟\n"
    cues = fix_cues(parse_srt(srt))
    assert "00:00:00,000" in to_srt(cues)
    ass = to_ass(cues)
    assert "PlayResX: 1080" in ass and "PlayResY: 1920" in ass
    assert ",340,-1" in ass  # safe-zone margin + RTL encoding


def test_vtt_input_youtube_style():
    from arabic_subtitle_fixer import parse_subtitles, parse_vtt
    vtt = (
        "WEBVTT\nKind: captions\nLanguage: ar\n\n"
        "NOTE\nExported from YouTube\n\n"
        "cue-1\n00:00.000 --> 00:02.500 align:start position:0%\n"
        "جربت <c>Claude Code</c> امبارح?\n\n"
        "00:01:02.500 --> 00:01:05.000\nازاي الحال, يا صديقي؟\n"
    )
    cues = parse_vtt(vtt)
    assert len(cues) == 2
    assert cues[0].start == 0.0 and cues[0].end == 2.5
    assert "<c>" not in cues[0].text and "Claude Code" in cues[0].text
    assert cues[1].start == 62.5  # HH:MM:SS.mmm form
    # Same fixes apply, and detection works by header and by extension
    fixed = fix_cues(parse_subtitles(vtt))
    assert "؟" in fixed[0].text
    assert parse_subtitles(vtt, filename="captions.vtt") == cues
