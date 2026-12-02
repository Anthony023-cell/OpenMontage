#!/usr/bin/env python3
"""Narration + music + captions + props for a narrated 9:16 atelier short, in one command.

After the script and scene plan are approved:

    HF_HUB_DISABLE_XET=1 .venv/bin/python scripts/short_assets.py <project_id> \
        --music-query "mysterious ambient desert" [--voice Brian] [--say Teghaza=Teg-HAH-zah]

Does: ElevenLabs (via fal) per script section into public/narration/ (one resubmit on
a 403), a Pixabay track into public/music/ambient.mp3 (skipping any track another project in
projects/ already uses; --allow-repeat to disable), word captions with the script's
exact words (scripts/align_captions.py), and artifacts/props.json with one scene per
section (lead 0.8 s, gap 0.45 s, tail 2 s), narration offsets and music volume set
~11 dB under the voice. Then scaffold + author Composition.tsx, render stills, and
run scripts/render_short.py.
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def _dur(p: Path) -> float:
    return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)]))


def _lufs(p: Path) -> float:
    err = subprocess.run(["ffmpeg", "-v", "info", "-i", str(p), "-t", "60", "-af", "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    return float(re.findall(r"^\s+I:\s+(-?[\d.]+) LUFS", err, re.M)[-1])


def _used_music_titles(project_id: str) -> set[str]:
    """Music titles already used by other projects (props.json music.title, else the on-screen credit)."""
    used = set()
    for props in (ROOT / "projects").glob("*/artifacts/props.json"):
        if props.parent.parent.name == project_id:
            continue
        try:
            mus = json.load(open(props)).get("music") or {}
        except (OSError, ValueError):
            continue
        title = mus.get("title") or (re.findall(r'"([^"]+)"', mus.get("credit") or "") or [None])[0]
        if title:
            used.add(title.strip().lower())
    return used


def _query_variants(q: str) -> list[str]:
    """The user's query first, then broader neighbours, so an excluded top hit doesn't end the search."""
    return [q] + [f"{q} {w}" for w in ("cinematic", "instrumental", "calm")]


def _reuse_music(src_project: str, dest: Path) -> dict:
    """Copy another project's music track to dest; return its track_title/artist (from props.json)."""
    src = ROOT / "projects" / src_project
    shutil.copyfile(src / "public/music/ambient.mp3", dest)
    prev = json.load(open(src / "artifacts/props.json")).get("music") or {}
    credit = prev.get("credit") or ""
    title = prev.get("title") or (re.findall(r'"([^"]+)"', credit) or [None])[0]
    artist = prev.get("artist") or (re.findall(r'" BY (.+?) \(PIXABAY\)', credit) or [None])[0]
    return {"track_title": title, "artist": artist}


def _credit(title: str | None, artist: str | None) -> str:
    """On-screen music credit in the series format: MUSIC: "TITLE" BY ARTIST (PIXABAY)."""
    return f'MUSIC: "{(title or "UNKNOWN").upper()}" BY {(artist or "UNKNOWN").upper()} (PIXABAY)'


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("project_id")
    ap.add_argument("--music-query", help="Pixabay search (required unless --music-from)")
    ap.add_argument("--voice", default="Brian")
    ap.add_argument("--say", action="append", default=[], help="pronunciation swap WORD=SPOKEN (narration only)")
    ap.add_argument("--music-from", help="reuse another project's music track (e.g. the short this long version extends)")
    ap.add_argument("--music-min", type=int, default=60, help="minimum music length in seconds (default 60)")
    ap.add_argument("--allow-repeat", action="store_true",
                    help="allow a music track already used by another project in projects/ (default: skip it)")
    a = ap.parse_args()
    if not (a.music_query or a.music_from):
        ap.error("--music-query or --music-from is required")

    from tools.tool_registry import registry

    registry.discover()
    P = ROOT / "projects" / a.project_id
    pub = P / "public"
    (pub / "narration").mkdir(parents=True, exist_ok=True)
    (pub / "music").mkdir(parents=True, exist_ok=True)
    script = json.load(open(P / "artifacts/script.json"))
    swaps = dict(s.split("=", 1) for s in a.say)

    tts = registry._tools["fal_elevenlabs_tts"]
    durs: dict[str, float] = {}
    for sec in script["sections"]:
        text = sec["text"]
        for k, v in swaps.items():
            text = text.replace(k, v)
        out = pub / "narration" / f"{sec['id']}.mp3"
        args = {"text": text, "voice": a.voice, "model_id": "eleven-v3", "stability": 0.5, "similarity_boost": 0.8,
                "style": 0.35, "speed": 0.95, "output_path": str(out)}
        r = tts.execute(args)
        if not r.success and "403" in (r.error or ""):
            r = tts.execute(args)  # intermittent proxy 403; refused submits are not billed
        if not r.success:
            print(f"error: narration {sec['id']}: {r.error}", file=sys.stderr)
            return 1
        durs[sec["id"]] = _dur(out)
    json.dump(durs, open(pub / "narration/durations.json", "w"))

    music = pub / "music/ambient.mp3"
    m = None
    if a.music_from:
        m = SimpleNamespace(success=True, data=_reuse_music(a.music_from, music))
        if _dur(music) < a.music_min:
            print(f"warning: reused track is {_dur(music):.0f}s, shorter than --music-min {a.music_min}s", file=sys.stderr)
    used = set() if (a.allow_repeat or a.music_from) else _used_music_titles(a.project_id)
    for q in ([] if a.music_from else _query_variants(a.music_query)):
        m = registry._tools["pixabay_music"].execute({"query": q, "min_duration": a.music_min, "max_duration": max(300, a.music_min + 120),
                                                       "output_path": str(music), "exclude_titles": sorted(used)})
        if m.success:
            break
        print(f"music: {q!r}: {m.error}", file=sys.stderr)
    if not m or not m.success:
        print(f"error: music: no unused track found (used: {sorted(used)}); try another --music-query or --allow-repeat", file=sys.stderr)
        return 1
    voice_lufs = _lufs(pub / "narration" / f"{script['sections'][0]['id']}.mp3")
    vol = round(min(0.5, 10 ** ((voice_lufs - 11 - _lufs(music)) / 20)), 3)

    ids = [s["id"] for s in script["sections"]]
    off, t = {}, 0.8
    for k in ids:
        off[k] = round(t, 2)
        t += durs[k] + 0.45
    caps_path = P / "assets/captions/captions.json"
    subprocess.check_call([sys.executable, str(ROOT / "scripts/align_captions.py"), "--script", str(P / "artifacts/script.json"),
                           "--audio-dir", str(pub / "narration"), "--offsets", json.dumps(off), "--out", str(caps_path)], cwd=ROOT)
    total = round(off[ids[-1]] + durs[ids[-1]] + 2.0, 2)
    scenes = [{"id": f"scene-{i+1}", "start": 0 if i == 0 else round(off[k] - 0.25, 2),
               "end": total if i == len(ids) - 1 else round(off[ids[i + 1]] - 0.25, 2)} for i, k in enumerate(ids)]
    props_path = P / "artifacts/props.json"
    props = json.load(open(props_path)) if props_path.exists() else {}
    props.update({"fps": 30, "durationSeconds": total, "narration": [{"src": f"narration/{k}.mp3", "start": off[k]} for k in ids],
                  "music": {"src": "music/ambient.mp3", "volume": vol, "title": (m.data or {}).get("track_title"),
                            "artist": (m.data or {}).get("artist"),
                            "credit": _credit((m.data or {}).get("track_title"), (m.data or {}).get("artist"))}, "scenes": scenes, "captions": json.load(open(caps_path))})
    json.dump(props, open(props_path, "w"), indent=1)
    d = m.data or {}
    print(f"speech {sum(durs.values()):.1f}s | total {total}s | music \"{d.get('track_title')}\" by {d.get('artist')} vol {vol} | "
          f"narration chars {sum(len(s['text']) for s in script['sections'])} (~${sum(len(s['text']) for s in script['sections'])/1e4:.3f})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
