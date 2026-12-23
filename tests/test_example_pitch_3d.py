"""Offline tests for examples/pitch_3d.py."""

import importlib.util
import json
import re
from pathlib import Path

import pandas as pd
import pytest

_spec = importlib.util.spec_from_file_location(
    "pitch_3d", Path(__file__).resolve().parent.parent / "examples" / "pitch_3d.py"
)
pitch_3d = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pitch_3d)

# A real pitch (statcast_minors, 2025-06-10), with where Savant says it crossed.
PITCH = {
    "player_name": "Noland, Connor", "pitch_name": "4-Seam Fastball",
    "game_date": "2025-06-10", "release_speed": 90.0, "description": "hit_into_play",
    "release_pos_x": -2.84, "release_pos_y": 53.76, "release_pos_z": 6.34,
    "vx0": 4.883411, "vy0": -130.937416, "vz0": -5.569127,
    "ax": 0.436769, "ay": 26.163258, "az": -20.972576, "sz_top": 3.151, "sz_bot": 1.59,
}
PLATE_X, PLATE_Z = -0.751933, 2.395816


def _data(html):
    return json.loads(re.search(r"^const D = (.*);$", html, re.M).group(1))


def test_path_ends_where_savant_recorded_the_pitch():
    r = pitch_3d.paths(pd.DataFrame([PITCH])).iloc[0]
    end = {c: r[f"{c}0"] + r[f"v{c}"] * r.flight + r[f"a{c}"] * r.flight**2 / 2 for c in "xyz"}
    assert end["y"] == pytest.approx(pitch_3d.Y_PLATE)
    assert end["x"] == pytest.approx(PLATE_X, abs=0.01)
    assert end["z"] == pytest.approx(PLATE_Z, abs=0.01)


def test_html_holds_only_the_asked_pitcher_and_skips_untracked_pitches():
    df = pd.DataFrame([PITCH, {**PITCH, "vx0": None}, {**PITCH, "player_name": "Other, A"}])
    data = _data(pitch_3d.build_html(df, "noland, connor"))
    assert data["untracked"] == 1
    assert data["pitcher"] == "Connor Noland"
    assert data["types"] == ["4-Seam Fastball"]
    assert len(data["pitches"]) == 1
    assert data["pitches"][0][:3] == [0, 90.0, "hit into play"]


def test_text_in_the_data_cannot_end_the_script():
    df = pd.DataFrame([{**PITCH, "description": "</script><b>"}])
    html = pitch_3d.build_html(df, "Noland, Connor")
    assert html.count("</script>") == 1
    assert _data(html)["pitches"][0][2] == "</script><b>"


def test_unknown_pitcher_and_missing_columns_are_errors():
    df = pd.DataFrame([PITCH])
    with pytest.raises(ValueError, match="no tracked pitches"):
        pitch_3d.build_html(df, "Nobody, X")
    with pytest.raises(ValueError, match="vx0"):
        pitch_3d.build_html(df.drop(columns="vx0"), "Noland, Connor")
