"""exclude_titles lets a series avoid reusing the same Pixabay track."""

from tools.audio.pixabay_music import PixabayMusic

TRACKS = [
    {"title": "Space Ambient", "artist": "A", "duration": 120, "url": "u1"},
    {"title": "Cosmic", "artist": "B", "duration": 150, "url": "u2"},
]


def _tool(monkeypatch, tmp_path, tracks):
    t = PixabayMusic()
    monkeypatch.setattr(t, "_search", lambda inputs: list(tracks))
    picked = []

    def fake_download(track, inputs):
        picked.append(track["title"])
        return tmp_path / "x.mp3"

    monkeypatch.setattr(t, "_download", fake_download)
    return t, picked


def test_excluded_title_is_skipped_case_insensitively(monkeypatch, tmp_path):
    t, picked = _tool(monkeypatch, tmp_path, TRACKS)
    r = t.execute({"query": "space", "min_duration": 60, "max_duration": 300, "exclude_titles": ["space ambient "]})
    assert r.success and picked == ["Cosmic"] and r.data["track_title"] == "Cosmic"


def test_all_excluded_fails_without_downloading(monkeypatch, tmp_path):
    t, picked = _tool(monkeypatch, tmp_path, TRACKS)
    r = t.execute({"query": "space", "exclude_titles": ["Space Ambient", "Cosmic"]})
    assert not r.success and "excluded" in r.error and picked == []


def test_no_exclusion_keeps_first_hit(monkeypatch, tmp_path):
    t, picked = _tool(monkeypatch, tmp_path, TRACKS)
    r = t.execute({"query": "space", "min_duration": 60, "max_duration": 300})
    assert r.success and picked == ["Space Ambient"]
