"""Draw every tracked pitch one pitcher threw, in 3D, as a single HTML file you can rotate.

    pip install savant-extras
    python examples/pitch_3d.py 2025-06-10 "Waldron, Matt"

That asks Baseball Savant for the day's Triple-A pitches and writes
``pitch_3d.html``; open it in any browser. Leave the name out to list who
pitched that day. Major-league pitches work too: save them from any Statcast
export with the same columns and pass ``--csv file.csv``.

The path of a pitch is not stored in Statcast, but its position, velocity and
acceleration are: vx0..az describe the ball when it is 50 ft from the plate, and
position follows from constant acceleration. That is Statcast's own nine-parameter
fit, so a knuckleball's small late flutter is smoothed out of these curves.
"""

import argparse
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

TEMPLATE = Path(__file__).with_name("pitch_3d_template.html")
Y0 = 50.0  # ft from the plate where vx0..az are given
Y_PLATE = 17 / 24  # middle of home plate, ft
NEEDED = ["player_name", "pitch_name", "game_date", "release_speed",
          "release_pos_x", "release_pos_y", "release_pos_z",
          "vx0", "vy0", "vz0", "ax", "ay", "az", "sz_top", "sz_bot"]


def time_at(y, vy0, ay):
    """Seconds after the ball is 50 ft out at which it is ``y`` ft from the plate."""
    return (-vy0 - np.sqrt(vy0**2 - 2 * ay * (Y0 - y))) / ay


def paths(df):
    """One row per pitch: position as x = x0 + vx*t + ax*t**2/2, with t = 0 at release."""
    t0 = time_at(df["release_pos_y"], df["vy0"], df["ay"])
    out = pd.DataFrame({"flight": time_at(Y_PLATE, df["vy0"], df["ay"]) - t0})
    for c in "xyz":
        out[f"{c}0"] = df[f"release_pos_{c}"]
        out[f"v{c}"] = df[f"v{c}0"] + df[f"a{c}"] * t0
        out[f"a{c}"] = df[f"a{c}"]
    return out


def check_columns(df):
    missing = [c for c in NEEDED if c not in df.columns]
    if missing:
        raise ValueError(f"missing Statcast columns: {', '.join(missing)}")


def build_html(df, pitcher):
    check_columns(df)
    df = df[df["player_name"].str.lower() == pitcher.lower()]
    thrown = len(df)
    df = df.dropna(subset=NEEDED)
    p = paths(df).round(4)
    ok = np.isfinite(p).all(axis=1)
    df, p = df[ok], p[ok]
    if df.empty:
        raise ValueError(f"no tracked pitches by {pitcher!r}; leave the name out to list the pitchers")
    pitcher = df["player_name"].iloc[0]
    order = list(df["pitch_name"].value_counts().index)
    result = df["description"] if "description" in df else pd.Series("", index=df.index)
    result = result.fillna("").astype(str).str.replace("_", " ")
    days = sorted(df["game_date"].astype(str).str[:10].unique())
    data = {
        "pitcher": " ".join(reversed(pitcher.split(", "))),
        "date": days[0] if len(days) == 1 else f"{days[0]} to {days[-1]}",
        "zone": [round(float(df["sz_bot"].mean()), 3), round(float(df["sz_top"].mean()), 3)],
        "untracked": thrown - len(df),
        "types": order,
        "pitches": [
            [order.index(n), round(float(mph), 1), r, *map(float, row)]
            for n, mph, r, row in zip(df["pitch_name"], df["release_speed"], result,
                                      p.itertuples(index=False, name=None))
        ],
    }
    # "<" is escaped so that no text in the data can end the script element
    blob = json.dumps(data, ensure_ascii=False).replace("<", "\\u003c")
    return TEMPLATE.read_text(encoding="utf-8").replace("/*DATA*/null", blob)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("date", nargs="?", help="day of Triple-A games, YYYY-MM-DD")
    ap.add_argument("pitcher", nargs="?", help='as Savant writes it: "Last, First"')
    ap.add_argument("--csv", help="read this Statcast CSV instead of asking Savant")
    ap.add_argument("-o", "--out", default="pitch_3d.html")
    args = ap.parse_args(argv)
    if args.csv:
        df = pd.read_csv(args.csv)
        pitcher = args.pitcher or args.date
        if args.pitcher and args.date:
            df = df[df["game_date"].astype(str).str[:10] == args.date]
    elif args.date:
        from savant_extras import statcast_minors

        df = statcast_minors(args.date, args.date)
        pitcher = args.pitcher
    else:
        ap.error("give a date, or --csv")
    if df.empty:
        sys.exit("no pitches found")
    try:
        check_columns(df)
        if not pitcher:
            print(df["player_name"].value_counts().to_string())
            return
        html = build_html(df, pitcher)
    except ValueError as e:
        sys.exit(str(e))
    Path(args.out).write_text(html, encoding="utf-8")
    print("wrote", args.out)


if __name__ == "__main__":
    main()
