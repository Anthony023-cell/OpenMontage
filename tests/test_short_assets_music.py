"""short_assets.py collects music titles used by other projects so a series doesn't repeat a track."""

import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _load():
    spec = importlib.util.spec_from_file_location("short_assets", ROOT / "scripts/short_assets.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _props(root, pid, music):
    d = root / "projects" / pid / "artifacts"
    d.mkdir(parents=True)
    (d / "props.json").write_text(json.dumps({"music": music}))


def test_used_titles_from_title_field_and_credit(tmp_path, monkeypatch):
    sa = _load()
    monkeypatch.setattr(sa, "ROOT", tmp_path)
    _props(tmp_path, "a", {"title": "Space Ambient"})
    _props(tmp_path, "b", {"credit": 'MUSIC: "COSMIC" BY APALONBEATS (PIXABAY)'})
    _props(tmp_path, "current", {"title": "Mine"})
    assert sa._used_music_titles("current") == {"space ambient", "cosmic"}


def test_query_variants_start_with_users_query():
    sa = _load()
    v = sa._query_variants("dark ambient")
    assert v[0] == "dark ambient" and len(v) == 4 and len(set(v)) == 4


def test_reuse_music_copies_track_and_reads_credit(tmp_path, monkeypatch):
    sa = _load()
    monkeypatch.setattr(sa, "ROOT", tmp_path)
    _props(tmp_path, "short", {"credit": 'MUSIC: "COSMIC" BY APALONBEATS (PIXABAY)'})
    (tmp_path / "projects/short/public/music").mkdir(parents=True)
    (tmp_path / "projects/short/public/music/ambient.mp3").write_bytes(b"mp3")
    dest = tmp_path / "out.mp3"
    assert sa._reuse_music("short", dest) == {"track_title": "COSMIC", "artist": "APALONBEATS"}
    assert dest.read_bytes() == b"mp3"


def test_credit_format():
    sa = _load()
    assert sa._credit("Piano Ambient", "VelarioMusic") == 'MUSIC: "PIANO AMBIENT" BY VELARIOMUSIC (PIXABAY)'
