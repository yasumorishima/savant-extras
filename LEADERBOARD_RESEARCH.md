# Baseball Savant リーダーボード 調査メモ

最終更新: 2026-12-04（v0.7.0、クラウドセッションで実測）

このメモは **現在のコードを正** とします。2026-02-23（v0.3.0）版は当時のパラメータ（`type=batter`、`pos=` など）を書いており、
Savant がそれらを読まなくなっていたことが 0.6.0 の大きな修正の原因でした（CHANGELOG 0.6.0 参照）。古い版は git 履歴にあります。

## 各関数が送っている URL（コードから生成）

下のブロックは `savant_extras/*/_BASE_URL` をそのまま写したものです。
`tests/test_research_doc.py` が一致を確かめるので、コードを変えてこのメモを直し忘れるとテストが落ちます。

<!-- urls:start -->
```
abs_challenges
  https://baseballsavant.mlb.com/leaderboard/abs-challenges?season%5B%5D={year}&level={level}&challengeType={challenge_type}&gameType%5B%5D={game_type}&minChal={min_challenges}
arm_strength
  https://baseballsavant.mlb.com/leaderboard/arm-strength?type=player&year={year}&team=&minThrows={min_throws}&csv=true
baserunning
  https://baseballsavant.mlb.com/leaderboard/baserunning-run-value?game_type=Regular&season_start={year}&season_end={year}&n={min_opportunities}&csv=true
basestealing
  https://baseballsavant.mlb.com/leaderboard/basestealing-run-value?game_type=Regular&season_start={year}&season_end={year}&n={min_attempts}&csv=true
bat_tracking
  https://baseballsavant.mlb.com/leaderboard/bat-tracking/swing-path-attack-angle?dateStart={start_date}&dateEnd={end_date}&gameType=Regular&minSwings={min_swings}&minGroupSwings=1&seasonStart={season_start}&seasonEnd={season_end}&type={player_type}&csv=true
batted_ball
  https://baseballsavant.mlb.com/leaderboard/batted-ball?year={year}&type={player_type}&min={min_bbe}&csv=true
catcher_blocking
  https://baseballsavant.mlb.com/leaderboard/catcher-blocking?game_type=Regular&season_start={year}&season_end={year}&n={min_pitches}&csv=true
catcher_stance
  https://baseballsavant.mlb.com/leaderboard/catcher-stance?type=catcher&gameType=Regular&seasonStart={year}&seasonEnd={year}&minPitches={min_pitches}&minResults=1&csv=true
catcher_throwing
  https://baseballsavant.mlb.com/leaderboard/catcher-throwing?game_type=Regular&season_start={year}&season_end={year}&n={min_attempts}&csv=true
home_runs
  https://baseballsavant.mlb.com/leaderboard/home-runs?year={year}&player_type={group}&cat={category}&min={min_hr}&csv=true
park_factors
  https://baseballsavant.mlb.com/leaderboard/statcast-park-factors?type=year&year={year}&batSide=&stat=index_wOBA&condition=All&rolling={rolling}&parks=mlb
park_factors_fangraphs
  https://www.fangraphs.com/guts.aspx?type=pf&teamid=0&season={year}
pitch_movement
  https://baseballsavant.mlb.com/leaderboard/pitch-movement?year={year}&team=&pitch_type={pitch_type}&csv=true
pitch_tempo
  https://baseballsavant.mlb.com/leaderboard/pitch-tempo?type={type}&season_start={year}&season_end={year}&n={min_pitches}&game_type={game_type}&split=no&with_team_only=1&csv=true
pitcher_arm_angle
  https://baseballsavant.mlb.com/leaderboard/pitcher-arm-angles?season={year}&team=&csv=true
running_game
  https://baseballsavant.mlb.com/leaderboard/pitcher-running-game?game_type=Regular&season_start={year}&season_end={year}&n={min_pa}&csv=true
statcast_minors
  https://baseballsavant.mlb.com/statcast_search/csv?all=true&type=details&minors=true&hfGT={game_type}%7C&hfSea={season}%7C&hfLevel={level}%7C&player_type={player_type}&game_date_gt={day}&game_date_lt={day}
swing_take
  https://baseballsavant.mlb.com/leaderboard/swing-take?year={year}&group={group}&min={min_pitches}&csv=true
timer_infractions
  https://baseballsavant.mlb.com/leaderboard/pitch-timer-infractions?season={year}&csv=true
year_to_year
  https://baseballsavant.mlb.com/leaderboard/statcast-year-to-year?year={year}&group={group}&type={stat}&csv=true
```
<!-- urls:end -->

## 実測で分かっている挙動

| 事柄 | 内容 | 測定 |
|---|---|---|
| 知らないパラメータ | 無視して HTTP 200 で **今季（または既定季）の表** を返す。0.5.0 まで 12 関数が誤ったデータを返した原因 | 2026-09-27 |
| 年度の確認 | 年度列がある表は `check_season()`、列がない `year_to_year` は「全員に値がある最初の年 == year」で確認 | 2026-09-27 / 2026-12-04 |
| 空の答え | HTML か見出しだけの CSV を 200 で返す → `EmptySavantResponse` で警告 | 2026-09-27 |
| `swing_take` の `min=` | `q`（Qualified）は閾値ではなく **投球数上位 300 人**（2017–2026 の打者・投手すべてで 300 行）。整数は閾値（2025 打者: 10→662 行、1500→221 行）。`abc` などは HTML が返る | 2026-12-04 |
| `year_to_year` の `year` | 載せる選手を決めるだけで、列は 2015 年以降の全シーズン。`year` なし・`season=` は 2025 年の一覧。`year=2026` は 0 行 | 2026-12-04 |
| マイナー | Statcast 検索は `minors=true&hfLevel=AAA%7C` が必要。`minors=true` がないと `hfLevel` は無視され MLB のデータが返る | 2026-09-27 |
| FanGraphs | データセンターの IP（GitHub runner・クラウド）からは 403。ブラウザの User-Agent を送ると逆に弾かれる | 2026-09-21 / 09-23 |
| 文字コード | BOM 付き UTF-8 のことがある（`pd.read_csv` が処理） | 2026-02-23 |
| 間隔 | `_range` 関数は 1 シーズンごとに sleep（Savant への配慮。並列取得はしない） | — |

## CSV を返さないページ（未実装）

2026-12-04 に `csv=true` を付けて再確認しました。

| ページ | 結果 |
|---|---|
| `/leaderboard/rolling` | HTML |
| `/leaderboard/hot-stove` | HTML |
| `/leaderboard/weighted-score` | HTML |
| `/leaderboard/custom` | CSV だが 3 列（名前・ID・年）だけ |

Statcast Park Factors は 2026-02-23 版では「JSON 埋め込みで不可」でしたが、0.5.0 からページ内の JSON を読んで `park_factors()` として実装済みです。

## pybaseball にあるもの（ここでは実装しない）

| リーダーボード | pybaseball の関数 |
|---|---|
| Expected Statistics | `statcast_batter_expected_stats()` / `statcast_pitcher_expected_stats()` |
| Percentile Rankings | `statcast_batter_percentile_ranks()` / `statcast_pitcher_percentile_ranks()` |
| Sprint Speed | `statcast_sprint_speed()` |
| Catcher Framing | `statcast_catcher_framing()` |
