"""Real requests to Baseball Savant.

Skipped unless SAVANT_LIVE=1. The unit tests mock every request, which is
how swing_take returned zero rows for every season through 0.5.0 with a
green suite. These check what Savant actually answers.
"""

from __future__ import annotations

import os
import warnings
from unittest.mock import patch

import pytest

from savant_extras import (
    EmptySavantResponse,
    abs_challenges,
    park_factors,
    park_factors_range,
    statcast_minors,
    swing_take,
    year_to_year,
)

pytestmark = pytest.mark.skipif(
    os.environ.get("SAVANT_LIVE") != "1", reason="set SAVANT_LIVE=1 for live Savant tests"
)


def _no_empty_warning(fn, *a, **kw):
    with warnings.catch_warnings():
        warnings.simplefilter("error", EmptySavantResponse)
        return fn(*a, **kw)


def test_swing_take_returns_batters_and_pitchers():
    bat = _no_empty_warning(swing_take, 2025, player_type="batter")
    pit = _no_empty_warning(swing_take, 2025, player_type="pitcher")
    assert len(bat) > 100 and len(pit) > 100
    assert set(bat["player_id"]) != set(pit["player_id"])
    assert {"runs_heart", "runs_shadow", "runs_chase", "runs_waste"} <= set(bat.columns)


@pytest.mark.parametrize(
    "year,level,ctype,minimum",
    [(2026, "mlb", "batter", 300), (2026, "mlb", "catcher", 50),
     (2025, "aaa", "batter", 300), (2025, "aaa", "catcher", 50)],
)
def test_abs_challenges(year, level, ctype, minimum):
    df = _no_empty_warning(abs_challenges, year, level=level, challenge_type=ctype)
    assert len(df) >= minimum
    assert set(df["level"]) == {level.upper()}
    assert set(df["year"]) == {year}
    assert (df["n_overturns"] + df["n_fails"] == df["n_challenges"]).all()
    assert df["player_id"].notna().all() and df["player_id"].is_unique


def test_abs_challenges_mlb_2025_is_empty():
    # MLB adopted challenges in 2026
    with pytest.warns(EmptySavantResponse):
        assert abs_challenges(2025).empty


def test_statcast_minors_one_day_of_triple_a():
    df = statcast_minors("2025-06-10", "2025-06-10")
    assert len(df) > 1000
    # Triple-A clubs, not major-league ones
    assert {"TOL", "IOW", "DUR"} & set(df["home_team"])
    assert df["arm_angle"].notna().mean() > 0.9
    assert df["bat_speed"].isna().all()


def test_statcast_minors_cache_gives_the_same_frame_offline(tmp_path):
    first = statcast_minors("2025-06-10", "2025-06-10", cache_dir=tmp_path)
    assert len(first) > 1000
    with patch("requests.get", side_effect=AssertionError("cached day refetched")):
        second = statcast_minors("2025-06-10", "2025-06-10", cache_dir=tmp_path)
    import pandas as pd

    pd.testing.assert_frame_equal(first, second)


def test_park_factors_all_clubs_and_coors_on_top():
    # Replaces the dispatch-only park-factors-integration workflow, which
    # still asserted the FanGraphs pf_5yr column dropped in 0.5.0.
    df = _no_empty_warning(park_factors, 2024)
    assert len(df) == 30
    assert df["team"].nunique() == 30
    assert set(df["season"]) == {2024}
    col = df.loc[df["team"] == "COL", "pf_3yr"].iloc[0]
    assert col > 110
    assert col == df["pf_3yr"].max()


def test_park_factors_range_changes_with_season():
    df = park_factors_range(2023, 2024, sleep=1)
    assert len(df) == 60
    assert set(df["season"]) == {2023, 2024}
    by = df.pivot(index="team", columns="season", values="pf_1yr")
    assert (by[2023] != by[2024]).any(), "two seasons returned the same factors"


@pytest.mark.parametrize("player_type", ["batter", "pitcher"])
@pytest.mark.parametrize("year", [2017, 2023, 2025])
def test_year_to_year_lists_players_of_the_year_asked(year, player_type):
    # The guard passes on real answers ...
    df = _no_empty_warning(year_to_year, year, player_type=player_type)
    assert len(df) > 100
    assert df[str(year)].notna().all()


def test_year_to_year_guard_catches_an_ignored_year():
    # ... and fires on the list Savant serves when it does not read year=
    # (measured 2026-12-04: no year, or season=2023, gives the 2025 list).
    import requests

    from savant_extras._http import parse_savant_csv
    from savant_extras.year_to_year import _check_listed_season

    url = ("https://baseballsavant.mlb.com/leaderboard/statcast-year-to-year"
           "?season=2023&group=Batter&type=xwoba&csv=true")
    r = requests.get(url, timeout=60)
    r.raise_for_status()
    df = parse_savant_csv(r.content.decode("utf-8"), url)
    assert len(df) > 100
    with pytest.raises(ValueError, match="qualified in 2023"):
        _check_listed_season(df, 2023, url)



def test_swing_take_qualified_is_top_300_and_min_pitches_is_a_threshold():
    q = _no_empty_warning(swing_take, 2025)
    assert len(q) == 300
    low = _no_empty_warning(swing_take, 2025, min_pitches=10)
    assert len(low) > 500
    assert low["pitches"].min() >= 10
    high = _no_empty_warning(swing_take, 2025, min_pitches=1500)
    assert 0 < len(high) < 300
    assert high["pitches"].min() >= 1500
