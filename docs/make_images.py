"""Regenerate the README images in docs/images/ from live Baseball Savant data.

Run by hand (not in CI):  pip install matplotlib pillow && python docs/make_images.py
Every chart is drawn from what this package returns at run time; nothing is typed in.
"""
from __future__ import annotations

import datetime as dt
import io
import os
import textwrap
import warnings

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch  # noqa: E402
from PIL import Image, ImageDraw, ImageFont  # noqa: E402

from savant_extras import bat_tracking, park_factors, pitch_tempo_range  # noqa: E402

OUT = os.path.join(os.path.dirname(__file__), "images")
TODAY = dt.date.today().isoformat()

# Reference palette (light mode): one accent, gray for context.
SURFACE = "#ffffff"
TEXT = "#191919"
TEXT2 = "#666666"
GRID = "#e6e6e6"
ACCENT = "#257de0"
ACCENT2 = "#f47230"
MUTED = "#b8c9de"

plt.rcParams.update({
    "font.family": "Inter",
    "font.size": 12,
    "text.color": TEXT,
    "axes.labelcolor": TEXT2,
    "xtick.color": TEXT2,
    "ytick.color": TEXT2,
    "axes.edgecolor": GRID,
    "figure.facecolor": SURFACE,
    "axes.facecolor": SURFACE,
})


def _finish(fig, ax, title, subtitle, source, name):
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    fig.text(0.03, 0.965, title, fontsize=17, weight="bold", va="top")
    fig.text(0.03, 0.905, subtitle, fontsize=12, color=TEXT2, va="top")
    fig.text(0.03, 0.015, source, fontsize=9.5, color=TEXT2)
    fig.savefig(os.path.join(OUT, name), dpi=144)
    plt.close(fig)
    print("wrote", name)


def chart_park_factors():
    df = park_factors(2025).sort_values("pf_1yr")
    fig, ax = plt.subplots(figsize=(9, 8.2))
    fig.subplots_adjust(left=0.1, right=0.95, top=0.84, bottom=0.12)
    colors = [ACCENT2 if t == "COL" else ACCENT for t in df["team"]]
    ax.barh(df["team"], df["pf_1yr"] - 100, left=100, color=colors, height=0.72)
    ax.axvline(100, color=TEXT2, lw=1)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.tick_params(axis="y", length=0, labelsize=10)
    ax.set_xlabel("Park factor (100 = average ballpark)")
    col = df[df["team"] == "COL"].iloc[0]
    ax.annotate(f"Coors Field (Denver, 1 mile high): {col.pf_1yr:.0f}",
                xy=(col.pf_1yr, "COL"), xytext=(-8, 0), textcoords="offset points",
                ha="right", va="center", fontsize=10.5, color=SURFACE, weight="bold")
    ax.text(101, -1.6, "more runs  →", color=TEXT2, fontsize=10, va="center")
    ax.text(99, -1.6, "←  fewer runs", color=TEXT2, fontsize=10, va="center", ha="right")
    ax.set_ylim(-2.3, len(df) - 0.4)
    _finish(fig, ax, "Which ballparks help hitters? (2025)",
            "park_factors(2025) — one line of Python, all 30 MLB parks",
            f"Data: Baseball Savant via savant-extras, fetched {TODAY}. Runs factor, 1-year window (pf_1yr).",
            "park_factors_2025.png")


def chart_pitch_clock():
    df = pitch_tempo_range(2019, 2025)
    by = df.groupby("year")["median_seconds_empty"].median()
    fig, ax = plt.subplots(figsize=(9, 5.2))
    fig.subplots_adjust(left=0.09, right=0.95, top=0.78, bottom=0.15)
    ax.axvspan(2022.5, by.index.max() + 0.5, color="#eef4fc", zorder=0)
    ax.plot(by.index, by.values, color=ACCENT, lw=2.5, marker="o", ms=8, zorder=3)
    for y, v in by.items():
        ax.text(y, v + 0.22, f"{v:.1f}s", ha="center", fontsize=10.5, color=TEXT)
    ax.text(2022.65, by.min() - 0.9, "Pitch clock starts (2023)", color=ACCENT, fontsize=11, weight="bold")
    ax.set_ylim(by.min() - 1.4, by.max() + 1.0)
    ax.set_xticks(by.index)
    ax.grid(axis="y", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    ax.set_ylabel("Seconds between pitches")
    ax.tick_params(length=0)
    _finish(fig, ax, "The pitch clock made games faster",
            "pitch_tempo_range(2019, 2025) — median pitcher, bases empty",
            f"Data: Baseball Savant via savant-extras, fetched {TODAY}. Median of each pitcher's median_seconds_empty.",
            "pitch_clock.png")


def chart_bat_speed():
    df = bat_tracking("2025-03-27", "2025-09-28")
    top = df.nlargest(10, "avg_bat_speed").iloc[::-1]
    med = df["avg_bat_speed"].median()
    names = [" ".join(reversed(n.split(", "))) for n in top["name"]]
    fig, ax = plt.subplots(figsize=(9, 5.6))
    fig.subplots_adjust(left=0.22, right=0.95, top=0.8, bottom=0.16)
    ax.barh(names, top["avg_bat_speed"], color=ACCENT, height=0.68)
    ax.axvline(med, color=ACCENT2, lw=2, ls="--")
    ax.text(med - 0.15, 9.75, f"MLB median {med:.1f}", color=ACCENT2, fontsize=10.5, ha="right",
            va="center", weight="bold")
    for i, v in enumerate(top["avg_bat_speed"]):
        ax.text(v + 0.1, i, f"{v:.1f}", va="center", fontsize=10.5)
    ax.set_xlim(70, top["avg_bat_speed"].max() + 1.2)
    ax.set_xlabel("Average bat speed (mph)")
    ax.tick_params(length=0)
    ax.grid(axis="x", color=GRID, lw=0.8)
    ax.set_axisbelow(True)
    _finish(fig, ax, "Fastest bats of 2025",
            f'bat_tracking("2025-03-27", "2025-09-28") — top 10 of {len(df)} qualified hitters',
            f"Data: Baseball Savant via savant-extras, fetched {TODAY}. Any date range works, not just full seasons.",
            "bat_speed_2025.png")
    return df


def diagram_how_it_works():
    fig, ax = plt.subplots(figsize=(11, 3.6))
    fig.subplots_adjust(0, 0, 1, 1)
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 3.6)
    ax.axis("off")
    boxes = [
        (0.3, "Baseball Savant", "MLB's official stats site:\nhundreds of leaderboards,\nbuilt for browsing", "#eef4fc", ACCENT),
        (4.0, "savant-extras", "one line of Python\nasks for the season,\nchecks the answer", "#fff1ea", ACCENT2),
        (7.7, "A clean table", "open in Excel, chart it,\nfeed a model —\nsame columns every time", "#eaf7f1", "#008a17"),
    ]
    for x, head, body, fill, edge in boxes:
        ax.add_patch(FancyBboxPatch((x, 0.45), 3.0, 2.7, boxstyle="round,pad=0.02,rounding_size=0.18",
                                    fc=fill, ec=edge, lw=2))
        ax.text(x + 1.5, 2.65, head, ha="center", va="center", fontsize=17, weight="bold", color=TEXT)
        ax.text(x + 1.5, 1.45, body, ha="center", va="center", fontsize=12.5, color=TEXT2, linespacing=1.5)
    for x in (3.35, 7.05):
        ax.add_patch(FancyArrowPatch((x, 1.8), (x + 0.6, 1.8), arrowstyle="-|>", mutation_scale=26,
                                     lw=2.5, color=TEXT2))
    fig.savefig(os.path.join(OUT, "how_it_works.png"), dpi=144)
    plt.close(fig)
    print("wrote how_it_works.png")


# ---------- terminal GIF: the real call and its real output ----------

def _font(size, bold=False):
    path = "/usr/share/fonts/truetype/dejavu/DejaVuSansMono%s.ttf" % ("-Bold" if bold else "")
    return ImageFont.truetype(path, size)


def gif_demo():
    df = park_factors(2025)
    show = df.sort_values("pf_1yr", ascending=False)[["season", "team", "venue_name", "pf_1yr", "pf_hr"]].head(5)
    with pd.option_context("display.width", 200):
        table = show.to_string(index=False)
    shape = f"{df.shape}"

    script = [
        (">>> ", "from savant_extras import park_factors", "cmd"),
        (">>> ", "df = park_factors(2025)", "cmd"),
        (">>> ", "df.shape", "cmd"),
        ("", shape, "out"),
        (">>> ", 'df.sort_values("pf_1yr", ascending=False).head()', "cmd"),
    ] + [("", line, "out") for line in table.splitlines()]

    W, H, PAD, LH = 1000, 560, 28, 30
    font, bold = _font(18), _font(18, True)
    bg, fg, prompt_c, out_c, bar = "#1e1f22", "#e8e8e8", "#7fb4f0", "#a8d5a2", "#2b2d31"

    frames, durations = [], []

    def render(lines, cursor=None):
        img = Image.new("RGB", (W, H), bg)
        d = ImageDraw.Draw(img)
        d.rectangle([0, 0, W, 36], fill=bar)
        for i, c in enumerate(("#ff5f57", "#febc2e", "#28c840")):
            d.ellipse([16 + i * 24, 11, 30 + i * 24, 25], fill=c)
        d.text((W // 2, 18), "python — real output of park_factors(2025)", font=_font(14), fill="#9c9c9c", anchor="mm")
        y = 36 + PAD - 8
        visible = lines[-15:]
        for prompt, text, kind in visible:
            x = PAD
            if prompt:
                d.text((x, y), prompt, font=bold, fill=prompt_c)
                x += d.textlength(prompt, font=bold)
            d.text((x, y), text, font=font, fill=fg if kind == "cmd" else out_c)
            y += LH
        if cursor is not None:
            d.rectangle([cursor[0], cursor[1] + 2, cursor[0] + 10, cursor[1] + 22], fill=fg)
        return img

    shown = []
    for prompt, text, kind in script:
        if kind == "cmd":
            for k in range(0, len(text) + 1, 2):
                cur = shown + [(prompt, text[:k], kind)]
                img = render(cur)
                frames.append(img)
                durations.append(45)
            shown.append((prompt, text, kind))
            frames.append(render(shown))
            durations.append(450)
        else:
            shown.append((prompt, text, kind))
            frames.append(render(shown))
            durations.append(120)
    durations[-1] = 4500
    frames[0].save(os.path.join(OUT, "demo.gif"), save_all=True, append_images=frames[1:],
                   duration=durations, loop=0, optimize=True)
    print("wrote demo.gif", len(frames), "frames")


if __name__ == "__main__":
    warnings.simplefilter("ignore")
    os.makedirs(OUT, exist_ok=True)
    diagram_how_it_works()
    chart_park_factors()
    chart_pitch_clock()
    chart_bat_speed()
    gif_demo()
