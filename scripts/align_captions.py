#!/usr/bin/env python3
"""Word-level captions from per-section narration, using the SCRIPT's exact words.

Whisper mishears words ("tonight and" -> "to night end", "M87" -> "a 87"), so
captions built from raw transcription look sloppy. This script transcribes each
narration file only to get word *timings*, then aligns the script's own words
onto those timings (difflib), interpolating any words Whisper missed.

Usage (from the repo root):

    HF_HUB_DISABLE_XET=1 .venv/bin/python scripts/align_captions.py \
        --script projects/<id>/artifacts/script.json \
        --audio-dir projects/<id>/assets/audio/narration \
        --offsets '{"s1":0.8,"s2":10.5}' \
        --out projects/<id>/assets/captions/captions.json

--audio-dir must contain one file per script section named <section_id>.(wav|mp3).
--offsets maps section id -> timeline start (seconds). If omitted, sections are
laid end to end starting at --lead with --gap seconds between them.

Output is a list of Remotion CaptionOverlay WordCaption objects:
    {"word", "startMs", "endMs", "pageBreakAfter"}
"""

from __future__ import annotations

import argparse
import difflib
import json
import re
import subprocess
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))


def _norm(word: str) -> str:
    return re.sub(r"[^a-z0-9]", "", word.lower())


def _duration(path: Path) -> float:
    out = subprocess.check_output(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)]
    )
    return float(out)


def align_words(script_words: list[str], whisper_words: list[dict]) -> list[tuple[float, float]]:
    """Return (start, end) seconds for each script word, section-local."""
    a = [_norm(w) for w in script_words]
    b = [_norm(w["word"]) for w in whisper_words]
    times: list[tuple[float, float] | None] = [None] * len(script_words)
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(None, a, b, autojunk=False).get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                w = whisper_words[j1 + k]
                times[i1 + k] = (w["start"], w["end"])
        elif tag == "replace" and j2 > j1:
            st, en, n = whisper_words[j1]["start"], whisper_words[j2 - 1]["end"], i2 - i1
            for k in range(n):
                times[i1 + k] = (st + (en - st) * k / n, st + (en - st) * (k + 1) / n)
    for i, t in enumerate(times):
        if t is None:
            prev = next((times[j][1] for j in range(i - 1, -1, -1) if times[j]), 0.0)
            nxt = next((times[j][0] for j in range(i + 1, len(times)) if times[j]), prev + 0.3)
            times[i] = (prev, max(prev + 0.05, nxt))
    return times  # type: ignore[return-value]


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--script", required=True, help="script.json artifact")
    ap.add_argument("--audio-dir", required=True, help="dir with <section_id>.wav|mp3")
    ap.add_argument("--out", required=True, help="output captions.json")
    ap.add_argument("--offsets", help="JSON map section_id -> timeline start seconds")
    ap.add_argument("--lead", type=float, default=0.5, help="start of first section if no --offsets")
    ap.add_argument("--gap", type=float, default=0.22, help="gap between sections if no --offsets")
    ap.add_argument("--model-size", default="base")
    args = ap.parse_args()

    from tools.tool_registry import registry

    registry.discover()
    transcriber = registry._tools["transcriber"]
    script = json.load(open(args.script))
    audio_dir = Path(args.audio_dir)
    offsets = json.loads(args.offsets) if args.offsets else None

    captions: list[dict] = []
    cursor = args.lead
    for sec in script["sections"]:
        sid = sec["id"]
        audio = next((audio_dir / f"{sid}{ext}" for ext in (".wav", ".mp3") if (audio_dir / f"{sid}{ext}").exists()), None)
        if audio is None:
            print(f"error: no audio for section {sid} in {audio_dir}", file=sys.stderr)
            return 1
        start = offsets[sid] if offsets else cursor
        result = transcriber.execute({"input_path": str(audio), "model_size": args.model_size, "language": "en",
                                      "output_dir": str(Path(args.out).parent / sid)})
        if not result.success:
            print(f"error: transcription failed for {sid}: {result.error}", file=sys.stderr)
            return 1
        whisper_words = [w for seg in result.data["segments"] for w in seg.get("words", [])]
        script_words = sec["text"].split()
        for word, (st, en) in zip(script_words, align_words(script_words, whisper_words)):
            captions.append({"word": word, "startMs": round((start + st) * 1000), "endMs": round((start + en) * 1000),
                             "pageBreakAfter": bool(re.search(r"[.?!,]$", word))})
        print(f"{sid}: {len(script_words)} words at {start:.2f}s")
        cursor = start + _duration(audio) + args.gap

    Path(args.out).parent.mkdir(parents=True, exist_ok=True)
    json.dump(captions, open(args.out, "w"), indent=1)
    print(f"wrote {len(captions)} captions -> {args.out}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
