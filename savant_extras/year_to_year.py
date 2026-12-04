"""
Year-to-year changes leaderboard functions.

Compare a player's stat (xwOBA by default) across seasons.
pybaseball does not support this leaderboard.
"""

from __future__ import annotations


import pandas as pd
import requests

from savant_extras._http import parse_savant_csv

_BASE_URL = (
    "https://baseballsavant.mlb.com/leaderboard/statcast-year-to-year"
    "?year={year}&group={group}&type={stat}&csv=true"
)


_STATS = ("ba", "xba", "obp", "xobp", "slg", "xslg", "iso", "xiso",
          "babip", "woba", "xwoba", "wobacon")


def year_to_year(
    year: int,
    player_type: str = "batter",
    stat: str = "xwoba",
) -> pd.DataFrame:
    """
    Retrieve year-to-year xwOBA changes leaderboard.

    Parameters
    ----------
    year : int
        Chooses which players are listed (those qualified in that season).
        The columns are not limited by it: every season Savant has, from
        2015 to the current one, comes back as a column with a delta column
        between consecutive seasons. Raises ``ValueError`` if the list
        Savant sent was chosen by another season. Measured 2026-12-04,
        ``year=2026`` returns no rows (with an ``EmptySavantResponse``
        warning) although the 2026 column is filled for earlier lists.
    player_type : str, default ``"batter"``
        ``"batter"`` or ``"pitcher"``.
    stat : str, default ``"xwoba"``
        The statistic compared across seasons: one of ``ba``, ``xba``,
        ``obp``, ``xobp``, ``slg``, ``xslg``, ``iso``, ``xiso``, ``babip``,
        ``woba``, ``xwoba``, ``wobacon``. Through 0.5.0 this module sent the
        player side as ``type=``, which is where Savant reads the statistic,
        so every call returned batters and a statistic that was not xwOBA.

    Returns
    -------
    pd.DataFrame
        Columns include name, entity_id, and xwOBA values for each
        season plus delta columns between consecutive years.
    """
    if player_type not in ("batter", "pitcher"):
        raise ValueError(
            f"player_type must be 'batter' or 'pitcher', got {player_type!r}"
        )

    if stat not in _STATS:
        raise ValueError(f"stat must be one of {_STATS}, got {stat!r}")
    url = _BASE_URL.format(year=year, group=player_type.capitalize(), stat=stat)
    response = requests.get(url, timeout=30)
    response.raise_for_status()

    text = response.content.decode("utf-8")
    return _check_listed_season(parse_savant_csv(text, url), year, url)


def _check_listed_season(df: pd.DataFrame, year: int, url: str) -> pd.DataFrame:
    """
    Raise if the players listed were not chosen by ``year``.

    The table has no season column (every season is a column), so
    ``check_season`` cannot see a substitution. What ``year`` does is pick
    the players: each listed player has a value in that season's column, and
    in no earlier one. Measured live 2026-12-04 for 2015-2025, batters and
    pitchers: the earliest fully filled season column always equals ``year``.
    When Savant does not read ``year`` it serves the 2025 list, whose earliest
    fully filled column is 2025, so any other year raises here.
    """
    if df.empty:
        return df
    full = [int(c) for c in df.columns
            if str(c).isdigit() and df[c].notna().all()]
    if not full or min(full) != int(year):
        got = min(full) if full else None
        raise ValueError(
            f"asked for players qualified in {year} but Savant listed the "
            f"players of {got}; the season parameter was ignored: {url}"
        )
    return df
