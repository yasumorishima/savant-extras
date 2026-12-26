# savant-extras

**MLB's official Statcast leaderboards, as clean tables, in one line of Python.**

[![PyPI](https://img.shields.io/pypi/v/savant-extras)](https://pypi.org/project/savant-extras/)
[![Python](https://img.shields.io/pypi/pyversions/savant-extras)](https://pypi.org/project/savant-extras/)
[![Tests](https://github.com/yasumorishima/savant-extras/actions/workflows/test.yml/badge.svg)](https://github.com/yasumorishima/savant-extras/actions/workflows/test.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](https://github.com/yasumorishima/savant-extras/blob/master/LICENSE)

![Calling park_factors(2025) and getting a table of all 30 ballparks back](https://raw.githubusercontent.com/yasumorishima/savant-extras/master/docs/images/demo.gif)

## What is this? (no coding background needed)

[Baseball Savant](https://baseballsavant.mlb.com/) is MLB's official site for Statcast data: bat speed,
how hard pitchers throw, how fast runners are, which ballparks favor hitters. It is built for reading in a
browser, one page at a time. If you want the numbers themselves — to sort them, chart them, compare seasons,
or train a model — you have to download them page by page and clean them up.

`savant-extras` does that for you. Ask for a leaderboard and a season, and you get the table back,
ready to save as a spreadsheet.

![Baseball Savant → savant-extras → a clean table](https://raw.githubusercontent.com/yasumorishima/savant-extras/master/docs/images/how_it_works.png)

It also **checks the answer**. Savant quietly returns *this* season's table when it does not understand a
request, so a script can save the wrong year without noticing. `savant-extras` compares the season it
received with the season you asked for and stops with an error if they differ.

## What can you do with it?

Every chart below was drawn from what this package returned — the code that made them is in
[`docs/`](https://github.com/yasumorishima/savant-extras/tree/master/docs).

**Which ballparks help hitters?** — `park_factors(2025)`

![Park factors for all 30 MLB ballparks in 2025, Coors Field highest](https://raw.githubusercontent.com/yasumorishima/savant-extras/master/docs/images/park_factors_2025.png)

**Did the pitch clock speed up games?** — `pitch_tempo_range(2019, 2025)`

![Median seconds between pitches fell from about 18 to 15.5 when the pitch clock started in 2023](https://raw.githubusercontent.com/yasumorishima/savant-extras/master/docs/images/pitch_clock.png)

**Who swings the fastest?** — `bat_tracking("2025-03-27", "2025-09-28")`

![Top 10 average bat speeds of 2025](https://raw.githubusercontent.com/yasumorishima/savant-extras/master/docs/images/bat_speed_2025.png)

**What does a pitcher's day look like in 3D?** — `statcast_minors("2025-06-10", "2025-06-10")`

![Every pitch Matt Waldron threw on 2025-06-10, released together: the fastballs pull ahead of the knuckleballs on the way to the plate](https://raw.githubusercontent.com/yasumorishima/savant-extras/master/docs/images/pitch_3d.gif)

[`examples/pitch_3d.py`](https://github.com/yasumorishima/savant-extras/blob/master/examples/pitch_3d.py)
turns one pitcher's day in Triple-A into a page you can rotate, zoom and play in slow motion, seen from
the catcher, the mound, the side or above. The page is a single file that opens in any browser:

```bash
pip install savant-extras
git clone https://github.com/yasumorishima/savant-extras
python savant-extras/examples/pitch_3d.py 2025-06-10 "Waldron, Matt"   # writes pitch_3d.html
```

Leave the name out to list everyone who pitched that day.

Major-league pitchers work too: download a day of pitches from Baseball Savant, then pass the file with `--csv`:

```bash
curl -o mlb.csv "https://baseballsavant.mlb.com/statcast_search/csv?all=true&type=details&player_type=pitcher&game_date_gt=2025-09-23&game_date_lt=2025-09-23"
python savant-extras/examples/pitch_3d.py --csv mlb.csv "Ohtani, Shohei"
```

### Never used Python? Try it in your browser in 3 steps

1. Open [Google Colab](https://colab.research.google.com/) (free, nothing to install) and click **New notebook**.
2. Paste this into the cell and press ▶:

   ```python
   !pip install savant-extras
   from savant_extras import park_factors
   df = park_factors(2025)
   df.to_csv("park_factors_2025.csv", index=False)
   df
   ```

3. The table appears below the cell. Open the 📁 Files panel on the left to download
   `park_factors_2025.csv` and open it in Excel or Google Sheets.

Swap `park_factors` for any function in the lists below — `bat_tracking`, `pitch_tempo`, `arm_strength`, …

## Why not just pybaseball?

[pybaseball](https://github.com/jldbc/pybaseball) is great, but many Baseball Savant leaderboards are missing
or limited there. `savant-extras` fills that gap with **20+ leaderboards** — batting, pitching, catching,
baserunning, fielding, park factors, ABS challenges and Triple-A Statcast — each a one-line function call
returning a pandas DataFrame. The full comparison is in [Why savant-extras?](#why-savant-extras) below.

## Installation

```bash
pip install savant-extras
```

## Quick Start

```python
from savant_extras import (
    bat_tracking, pitch_tempo, arm_strength,
    pitch_movement, swing_take, catcher_throwing,
)

# Bat tracking with custom date range (2024+)
df = bat_tracking("2024-04-01", "2024-04-30")

# Pitcher pitch tempo
df = pitch_tempo(2024)

# Outfielder arm strength
df = arm_strength(2024, position="Outfielder")

# Slider movement
df = pitch_movement(2024, pitch_type="SL")

# Batter plate discipline
df = swing_take(2024)

# Catcher pop time & CS rate
df = catcher_throwing(2024)
```

## All Functions

Every leaderboard function returns a `pd.DataFrame`. Most have a `_range()` variant for multi-season queries (adds a `year` column).
"Data from" is the first season Savant returned rows for, probed season by season from 2008 on 2026-12-04; an earlier season returns no rows.

### Batting

| Function | Data from | Description |
|---|---|---|
| `bat_tracking(start_date, end_date)` | 2024+ | Bat speed, attack angle, swing tilt (custom date range) |
| `bat_tracking_monthly(year)` | 2024+ | Monthly bat tracking (Apr–Oct) |
| `bat_tracking_splits(year)` | 2024+ | First-half / second-half splits |
| `batted_ball(year)` | 2008+ | GB/FB/LD rates, pull/oppo splits |
| `home_runs(year, player_type="batter", category="adj_xhr")` | 2016+ | HRs hit (`batter`) or allowed (`pitcher`), xHR, no-doubters |
| `swing_take(year, player_type="batter", min_pitches="q")` | 2008+ | Run values by zone (heart/shadow/chase/waste). `"q"` is the 300 players with the most pitches (not a threshold); an int such as `min_pitches=10` keeps everyone at or above it. Returned no rows through 0.5.0 — fixed in 0.6.0 |
| `year_to_year(year, player_type="batter", stat="xwoba")` | 2015+ | A stat (xwOBA by default) for every season since 2015, for the players qualified in `year`. `year_to_year(2026)` was empty on 2026-12-04; `year_to_year(2025)` already carries a 2026 column |

### ABS challenges & minor leagues

| Function | Data from | Description |
|---|---|---|
| `abs_challenges(year, level="mlb", challenge_type="batter")` | MLB 2026+ / AAA 2025+ | ABS challenge results vs. expected overturn rate, with run values and the MLBAM `player_id` (the site CSV export has neither); `challenge_type` is `batter`, `pitcher` or `catcher` |
| `abs_challenges_range(start, end, ...)` | same | One request per season, concatenated |
| `statcast_minors(start_date, end_date, level="AAA", cache_dir=None)` | AAA 2023+ | Pitch-level Statcast for Triple-A (ball flight and `arm_angle`; no bat tracking in the minors). `cache_dir="..."` keeps finished-season days on disk so a rerun skips the download |

```python
from savant_extras import abs_challenges, statcast_minors

# Who gains the most from challenging, a year before and after MLB adopted ABS
aaa = abs_challenges(2025, level="aaa")
mlb = abs_challenges(2026)

# One week of Triple-A pitches
pitches = statcast_minors("2025-06-01", "2025-06-07")

# Same week again, but keep each day on disk: the second run makes no requests
pitches = statcast_minors("2025-06-01", "2025-06-07", cache_dir="savant_cache")
```

`cache_dir` is off unless you pass it. It stores only days of seasons that are over (before the current year), never an error page, as Savant's CSV under `<cache_dir>/statcast_minors/v1/` (about 2.5 MB per Triple-A day, so roughly 450 MB for a season). For a 2024 week measured on 2026-12-04: 69 s without the cache, 10 s for the run that fills it, 0.2 s for every run after. Delete the folder to download again.

### Pitching

| Function | Data from | Description |
|---|---|---|
| `pitch_tempo(year)` | 2010+ | Pace metrics (median seconds, hot/warm/cold) |
| `pitch_movement(year, pitch_type="FF")` | 2015+ | Horizontal/vertical break for one pitch type |
| `pitcher_arm_angle(year)` | 2020+ | Release point angles and positions |
| `running_game(year)` | 2016+ | Pitcher running game (pickoffs, CS above avg) |
| `timer_infractions(year)` | 2023+ | Pitch clock violations |

### Catching

| Function | Data from | Description |
|---|---|---|
| `catcher_blocking(year)` | 2018+ | Blocks above average, PB/WP prevention |
| `catcher_throwing(year)` | 2016+ | Pop time, exchange time, CS rate, arm strength |
| `catcher_stance(year)` | 2020+ (stance columns; 2008–2019 rows have them empty) | One-knee vs traditional: framing, blocking, throwing |

### Baserunning & Fielding

| Function | Data from | Description |
|---|---|---|
| `arm_strength(year, position="")` | 2020+ | Fielder throw speed; `position` keeps fielders measured there |
| `baserunning(year)` | 2016+ | Total baserunning run value (XB + SB) |
| `basestealing(year)` | 2016+ | Stolen base run value, lead distances |

### Park Factors

| Function | Data from | Description |
|---|---|---|
| `park_factors(season)` | 2015+ | Ballpark run factors per club, 1-year and 3-year windows (Baseball Savant) |
| `park_factors_range(start, end)` | 2015+ | Multi-season park factors concatenated |
| `park_factors_fangraphs(season)` | 2015+ | FanGraphs Guts! park factors - the only source here for `pf_5yr` and `pf_fip` |
| `park_factors_fangraphs_range(start, end)` | 2015+ | Multi-season FanGraphs park factors |

Columns returned: `season`, `team`, `venue_id`, `venue_name`, `n_pa_1yr`, `n_pa_3yr`, `pf_1yr`, `pf_3yr`, `pf_3yr_years`, `pf_hr`, `pf_1b`, `pf_2b`, `pf_3b`, `pf_so`, `pf_bb`, `pf_obp`, `pf_hits`, `pf_woba`, `pf_wobacon`, `pf_xwobacon`, `pf_bacon`, `pf_xbacon`, `pf_hardhit`, `pf_wobatto`.
All factors: 100 = neutral, >100 = hitter-friendly, <100 = pitcher-friendly.
Every column except `pf_1yr` and `n_pa_1yr` comes from the 3-year window; `pf_3yr_years` records which window that was.

All 30 clubs appear in every season, and every factor column is float64 in every season.
Two kinds of NaN come from the 3-year view (measured 2026-09-23 over 2015-2026, 360 rows):

- **8 rows have no 3-year window at all**, because the park has no three-year history:
  2017 ATL, 2018 ATL, 2020 TEX, 2020 TOR, 2021 TEX, 2025 OAK, 2025 TB, 2026 OAK.
  Their `pf_3yr*` columns are NaN while `pf_1yr` is still filled.
- **`pf_xwobacon`, `pf_xbacon` and `pf_hardhit` are NaN for all 30 clubs in 2015 and 2016**
  (60 further rows), because those 3-year windows reach back before Statcast measured
  batted balls. Those three columns have 68 NaN, not 8.

> **Source changed in 0.5.0.** Through 0.4.4 `park_factors()` scraped FanGraphs Guts!, in a package
> whose every other function reads Baseball Savant. It now reads Savant too. The FanGraphs table is
> still here as `park_factors_fangraphs()`, which is the only way to get `pf_5yr` and `pf_fip`.
>
> **Columns kept their names but changed their meaning.** `pf_hr`, `pf_1b`, `pf_2b`, `pf_3b`,
> `pf_so`, `pf_bb` and the runs factor come from Savant's index now, and the two scales disagree:
> COL 2024 is `pf_hr` 109 here and 131 on the FanGraphs scale. Pin `savant-extras<0.5` or call
> `park_factors_fangraphs()` if you need the old numbers.
>
> The old implementation sent a Chrome User-Agent, and that is what FanGraphs challenges: measured
> 2026-09-23 from a residential line, a `Chrome/140` UA gets 403 + `cf-mitigated: challenge` while
> `curl`, no UA, and this package's own UA all get 200. `park_factors_fangraphs()` says who it is
> instead. Datacenter addresses are blocked separately - pybaseball, which sends the honest default
> UA, still got 403 for all 12 seasons on a GitHub runner (2026-09-21), so expect the FanGraphs
> functions to work from a home connection and not from a cloud runner.

```python
from savant_extras import park_factors, park_factors_range

# Single season
df = park_factors(2024)
print(df[df["team"] == "COL"][["team", "pf_3yr", "pf_1yr", "pf_hr"]])
#   team  pf_3yr  pf_1yr  pf_hr
# 7  COL   125.0   121.0  109.0

# Multi-season (e.g. for model training)
df = park_factors_range(2020, 2025)
print(df["season"].nunique())  # 6
```

### Common Parameters

| Parameter | Type | Description |
|---|---|---|
| `player_type` | str | `"batter"` or `"pitcher"` (where applicable) |
| `min_*` | int or str | Minimum qualifier. Pass an int (e.g. `min_pa=100`) or `"q"` for Savant's "Qualified". For `swing_take`, `"q"` means the top 300 by pitches. |
| `position` | str | Position filter (arm_strength): `""`, `"RF"`, `"SS"`, etc. |
| `pitch_type` | str | Pitch type filter (pitch_movement): `"FF"`, `"SL"`, etc. |

### Multi-Season Queries

Most functions have a `_range(start_year, end_year)` variant:

```python
from savant_extras import pitch_tempo_range, arm_strength_range

# Compare pitch tempo pre/post pitch clock
df = pitch_tempo_range(2022, 2024)

# 5 years of arm strength
df = arm_strength_range(2020, 2024)
```

## Demo App

**[MLB Bat Tracking Dashboard](https://yasumorishima-mlb-bat-tracking.streamlit.app/)** — built with savant-extras ([source](https://github.com/yasumorishima/mlb-bat-tracking-dashboard))

## Why savant-extras?

| Leaderboard | pybaseball | savant-extras |
|---|---|---|
| Bat tracking (date range) | Full season only | Custom date ranges |
| Pitch tempo | Not supported | ✅ |
| Arm strength | Not supported | ✅ |
| Batted ball profile | Not supported | ✅ |
| Home runs | Not supported | ✅ |
| Pitch movement | `statcast_pitcher_pitch_movement` | ✅ |
| Swing & take | `statcast_batter_run_value` / `statcast_pitcher_run_value` | ✅ |
| Year-to-year changes | Not supported | ✅ |
| Pitcher arm angle | Not supported | ✅ |
| Running game (pitcher) | Not supported | ✅ |
| Catcher blocking | Not supported | ✅ |
| Catcher throwing | Pop time only (`statcast_catcher_poptime`) | ✅ |
| Catcher stance | Not supported | ✅ |
| Baserunning run value | Not supported | ✅ |
| Basestealing run value | Not supported | ✅ |
| Timer infractions | Not supported | ✅ |
| Park factors (Statcast) | Not supported | ✅ |
| ABS challenges (MLB + AAA) | Not supported | ✅ |
| Minor-league Statcast (AAA) | Not supported (`statcast()` has no minors switch) | ✅ |

## Known Issues

Every release, with what changed and whether to re-fetch data, is in [CHANGELOG.md](https://github.com/yasumorishima/savant-extras/blob/master/CHANGELOG.md).

- **`year_to_year()` before 0.6.2 could not tell when Savant ignored `year`.** Its table has no season column, so the 0.6.0 check did not cover it. Since 0.6.2 it raises `ValueError` if the listed players were not chosen by the `year` asked for (Savant serves the 2025 list when it does not read `year`). 0.6.0 and 0.6.1 send the same `year=` parameter, and Savant read it for every season 2015–2025 when checked on 2026-12-04, so data fetched with them is not known to be wrong.
- **Before 0.6.0, twelve functions returned the wrong season or ignored a filter** - Savant renamed their query parameters and, when it does not recognise one, silently serves the current season. `baserunning`, `basestealing`, `catcher_blocking`, `catcher_throwing`, `running_game`, `pitcher_arm_angle` and `timer_infractions` returned the same table for every year; `catcher_stance` returned league summary rows; `pitch_movement` always returned four-seamers; `home_runs`, `year_to_year` and `arm_strength` ignored their filters. **Re-fetch anything saved with those versions.** 0.6.0 sends the parameters Savant reads and raises `ValueError` when the season it returns is not the one asked for. See the CHANGELOG for the table.
- **`swing_take()` returned no rows through 0.5.0.** This was a bug in this package, not an upstream outage as this section used to say: it sent `type=batter`, and the leaderboard's parameter is `group=Batter` / `group=Pitcher` (case-sensitive). Fixed in 0.6.0.
- **Empty answers now warn.** Savant replies to a request it cannot serve with HTTP 200 and either an HTML page or a CSV header with no rows. Every function used to turn that into an empty DataFrame silently, which is how the `swing_take` bug went unnoticed. They now emit `savant_extras.EmptySavantResponse` (a `UserWarning`) with the URL; filter it with `warnings.simplefilter("ignore", EmptySavantResponse)` if an empty season is expected.

## Cloud Environment Notes

Every function in this package except the two `*_fangraphs` ones reads Baseball Savant, which answers cloud runners (Kaggle, Google Colab, GitHub Actions) the same way it answers a laptop. Before 0.5.0 `park_factors()` read FanGraphs and returned 403 from those environments; that is no longer the case.

`park_factors_fangraphs()` still depends on FanGraphs, which blocks datacenter addresses — measured on a GitHub runner 2026-09-21, where pybaseball got 403 for all 12 seasons despite sending the honest default User-Agent. Run it from a home connection and save the result:

```python
from savant_extras import park_factors_fangraphs_range
df = park_factors_fangraphs_range(2024, 2025)
df.to_csv("park_factors_fg.csv", index=False)
```

If a fetch fails for every season, both `*_range` functions return an empty DataFrame with a warning rather than raising, and a partial failure warns with the seasons it skipped.

In Kaggle and Colab notebooks, install it in the first cell. It needs only pandas, requests and lxml, all
already there; pybaseball is not required:

```python
!pip install savant-extras
```

## License

MIT
