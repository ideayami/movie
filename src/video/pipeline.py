import asyncio
import math
import re
import subprocess
import time
from pathlib import Path

import edge_tts

MAX_VIDEO_SECONDS = 58.0  # keep a safety margin under the Shorts limit
TAIL_PAD_SECONDS = 0.6    # short silence after the narration ends


def _run(cmd):
    subprocess.run(cmd, check=True)


def probe_duration(path: Path) -> float:
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        check=True, capture_output=True, text=True,
    ).stdout.strip()
    return float(out)


async def _make_voice(text, voice, out_file):
    await edge_tts.Communicate(text, voice).save(str(out_file))


def _make_voice_with_retry(text, voice, out_file, attempts=3):
    last = None
    for attempt in range(1, attempts + 1):
        try:
            asyncio.run(_make_voice(text, voice, out_file))
            return
        except Exception as exc:  # noqa: BLE001
            last = exc
            print(f"edge-tts attempt {attempt}/{attempts} failed: {exc}")
            time.sleep(3 * attempt)
    raise RuntimeError(f"edge-tts failed after {attempts} attempts: {last}") from last


# Cutting right after one of these characters rarely splits a word in Japanese.
BREAK_AFTER = "、はがをにでとのもへやてだ"


def _even_split(sentence: str, max_chars: int) -> list[str]:
    """Equal-ish parts, nudged (+-3 chars) to land just after a particle."""
    n = math.ceil(len(sentence) / max_chars)
    cuts, last = [0], 0
    for i in range(1, n):
        ideal = round(i * len(sentence) / n)
        lo, hi = max(last + 4, ideal - 3), min(len(sentence) - 3, ideal + 3)
        window = [p for p in range(lo, hi + 1) if sentence[p - 1] in BREAK_AFTER]
        cut = min(window, key=lambda p: abs(p - ideal)) if window else ideal
        cuts.append(cut)
        last = cut
    cuts.append(len(sentence))
    return [sentence[a:b] for a, b in zip(cuts, cuts[1:])]


def _split_long(sentence: str, max_chars: int) -> list[str]:
    """Break one long sentence at a comma if possible, else at natural points."""
    if len(sentence) <= max_chars + 2:
        return [sentence]
    idx = sentence.rfind("、", 0, max_chars + 2)
    if idx >= 6:  # keep each piece reasonably long
        return [sentence[:idx + 1]] + _split_long(sentence[idx + 1:], max_chars)
    return _even_split(sentence, max_chars)


def split_captions(narration: str, max_chars: int = 16) -> list[str]:
    """Split narration into short caption chunks (sentence, then comma, then equal parts)."""
    flat = narration.replace("\n", "")
    sentences = [s.strip() for s in re.split(r"(?<=[。！？!?])", flat) if s.strip()]
    chunks: list[str] = []
    for sentence in sentences:
        chunks.extend(_split_long(sentence, max_chars))
    return chunks or [flat]


def _ass_time(sec: float) -> str:
    cs = int(round(sec * 100))
    h, rem = divmod(cs, 360_000)
    m, rem = divmod(rem, 6_000)
    s, cs = divmod(rem, 100)
    return f"{h}:{m:02}:{s:02}.{cs:02}"


# Written as ASS (not SRT) so PlayRes is exactly the video size: FontSize and
# MarginV below are real pixels on the 1080x1920 canvas. (SRT via the
# subtitles filter assumes a 384x288 reference, which made the text huge.)
ASS_HEADER = """[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Noto Sans CJK JP,72,&H00FFFFFF,&H000000FF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,4,1,2,40,40,300,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def build_ass(chunks: list[str], audio_seconds: float) -> str:
    """Time captions by character share of the real narration length."""
    total_chars = sum(len(c) for c in chunks) or 1
    lines, cursor = [ASS_HEADER.rstrip("\n")], 0.0
    for chunk in chunks:
        span = audio_seconds * len(chunk) / total_chars
        text = chunk.replace("{", "(").replace("}", ")")
        lines.append(
            f"Dialogue: 0,{_ass_time(cursor)},{_ass_time(cursor + span)},Default,,0,0,0,,{text}"
        )
        cursor += span
    return "\n".join(lines) + "\n"


def create_short(source_video: Path, script: dict, settings: dict) -> Path:
    work = Path("output")
    work.mkdir(exist_ok=True)
    audio = work / "narration.mp3"
    ass = work / "captions.ass"
    output = work / "short.mp4"

    _make_voice_with_retry(
        script["narration"], settings.get("voice", "ja-JP-NanamiNeural"), audio
    )

    # The real narration length decides the video length and the caption timing.
    audio_seconds = probe_duration(audio)
    total = audio_seconds + TAIL_PAD_SECONDS
    if total > MAX_VIDEO_SECONDS:
        raise RuntimeError(
            f"Narration is {audio_seconds:.1f}s; limit is {MAX_VIDEO_SECONDS - TAIL_PAD_SECONDS:.0f}s. "
            "Lower target_seconds in config/settings.yaml."
        )
    print(f"Narration length: {audio_seconds:.1f}s -> video {total:.1f}s")

    chunks = split_captions(script["narration"], int(settings.get("caption_max_chars", 15)))
    ass.write_text(build_ass(chunks, audio_seconds), encoding="utf-8")

    vf = (
        "[0:v]scale=1080:1920:force_original_aspect_ratio=increase,"
        "crop=1080:1920,boxblur=24:8[bg];"
        "[0:v]scale=1080:1920:force_original_aspect_ratio=decrease[fg];"
        "[bg][fg]overlay=(W-w)/2:(H-h)/2,"
        f"ass={ass.as_posix()}[outv]"
    )
    cmd = [
        "ffmpeg", "-y", "-stream_loop", "-1", "-i", str(source_video),
        "-i", str(audio),
        "-filter_complex", vf,
        "-map", "[outv]", "-map", "1:a:0",
        "-t", f"{total:.2f}",
        "-c:v", "libx264", "-preset", "veryfast", "-crf", "24",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-movflags", "+faststart",
        str(output),
    ]
    _run(cmd)
    if not output.exists() or output.stat().st_size < 50_000:
        raise RuntimeError("FFmpeg output was not created correctly.")
    return output
