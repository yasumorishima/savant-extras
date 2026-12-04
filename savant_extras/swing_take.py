"""
Swing & take run value leaderboard functions.

Run values by zone (heart, shadow, chase, waste).
pybaseball reads the same leaderboard as ``statcast_batter_run_value`` /
``statcast_pitcher_run_value``.

.. note::
   Through 0.5.0 this module asked for ``type=batter``, which Savant answers
   with a header and no rows, so ``swing_take`` returned an empty frame for
   every season. The parameter is ``group`` and its values are
   case-sensitive (``Batter`` / ``Pitcher``; ``group=batter`` is empty too).
"""

from __future__ import annotations

import time

import pandas as pd
import requests

from savant_extras._http import check_season, parse_savant_csv

_BASE_URL = (
    "https://baseballsavant.mlb.com/leaderboard/swing-take"
    "?year={year}&group={group}&min={min_pitches}&csv=true"
)


def _check_min(min_pitches):
    # Savant answers an unknown value with an HTML page (measured 2026-12-04),
    # so reject it here with a clear message instead.
    if min_pitches == "q":
        return min_pitches
    if isinstance(min_pitches, bool) or not isinstance(min_pitches, int) or min_pitches < 0:
        raise ValueError(
            f"min_pitches must be 'q' or a non-negative int, got {min_pitches!r}"
        )
    return min_pitches


def swing_take(
    year: int,
    player_type: str = "batter",
    min_pitches: int | str = "q",
) -> pd.DataFrame:
    """
    Retrieve swing & take run value leaderboard for a season.

    Parameters
    ----------
    year : int
        Season year.
    player_type : str, default ``"batter"``
        ``"batter"`` or ``"pitcher"``.
    min_pitches : int or ``"q"``, default ``"q"``
        Savant's "Min. Pitches" menu, sent as ``min=``. ``"q"`` ("Qualified")
        is not a threshold: it is the **300 players with the most pitches**,
        exactly 300 rows in every season checked (2017-2026, batters and
        pitchers, measured 2026-12-04). An int keeps everyone with at least
        that many pitches: for 2025 batters, ``10`` gives 662 rows and
        ``1500`` gives 221. Use ``1`` for everyone.

    Returns
    -------
    pd.DataFrame
        Columns include runs_all, runs_heart, runs_shadow,
        runs_chase, runs_waste, etc.
    """
    if player_type not in ("batter", "pitcher"):
        raise ValueError(
            f"player_type must be 'batter' or 'pitcher', got {player_type!r}"
        )

    url = _BASE_URL.format(year=year, group=player_type.capitalize(),
                           min_pitches=_check_min(min_pitches))
    response = requests.get(url, timeout=30)
    response.raise_for_status()

    text = response.content.decode("utf-8")
    return check_season(parse_savant_csv(text, url), year, url)


def swing_take_range(
    start_year: int,
    end_year: int,
    player_type: str = "batter",
    min_pitches: int | str = "q",
) -> pd.DataFrame:
    """
    Retrieve swing & take data for multiple seasons. Adds a ``year`` column.
    ``min_pitches`` is passed to every season (see :func:`swing_take`).
    """
    frames = []
    for i, year in enumerate(range(start_year, end_year + 1)):
        if i > 0:
            time.sleep(1)
        df = swing_take(year, player_type=player_type, min_pitches=min_pitches)
        if not df.empty:
            df["year"] = year
            frames.append(df)
    if not frames:
        return pd.DataFrame()
    return pd.concat(frames, ignore_index=True)
