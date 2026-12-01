"""Regenerate the charts of this deck from the CSVs in figs/data/.

All but one of them were PowerPoint chart objects; figs/scripts/extract_data.py
pulled their cached numbers out of the original .pptx once, and those CSVs
are the source of truth now:

    s03_power.csv          slide 3   average power: two supercomputers vs. a city
    s06_efficiency.csv     slide 6   Rmax/Rpeak per watt, Nov '21 top systems
    s07_accelerators.csv   slide 7   efficiency of every system, by accelerator
    s08_accelerated.csv    slides 8+9  accelerated systems per Top500 list
    s26_avx_turbo.csv      slide 26  turbo frequency vs. active cores
    s46_fma_energy.csv     slide 46  energy per FMA operation on POWER7

s16_cooling.csv is the exception: slide 16 showed the survey result as a
picture of a chart. Its seven values are printed on the bars, so they were
typed in by hand and the chart is redrawn like the others -- as horizontal
bars, since the long category names do not fit under seven columns at a
legible size.

Slide 3 puts the logos of the five sites above their bars. They come from
img/ (committed bitmaps); in the dark variant each sits on a small light card,
like the .fig-card screenshots, since the logos assume a white page.

Every chart is written twice: the dark variant into figs/out/ and the light
one into figs/out/light/ (see shared/figs/figtheme.py). Slides 8 and 9 show
the same chart, once with one line and once with three, so they are saved
with save_aligned() and line up exactly.
"""
import csv
import datetime
import os
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.dates as mdates
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.offsetbox import AnnotationBbox, OffsetImage
from PIL import Image

from figtheme import save_aligned, themes  # shared/figs, put on PYTHONPATH by build_figs.py

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
IMG = os.path.normpath(os.path.join(HERE, "..", "..", "img"))
OUT = os.path.normpath(os.path.join(HERE, "..", "out"))

CARD = "#f4f6f8"   # the .fig-card background of shared/uibk.scss


def load(name):
    with open(os.path.join(DATA, name), encoding="utf8") as fh:
        return list(csv.DictReader(fh))


def save(fig, path, dpi=None):
    fig.tight_layout()
    fig.savefig(path, format="svg", transparent=True, bbox_inches="tight",
                **({"dpi": dpi} if dpi else {}))
    plt.close(fig)
    print("wrote", os.path.join(os.path.basename(os.path.dirname(path)),
                                os.path.basename(path)))


def legend_below(ax, ncol, y=-0.16, **kw):
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, y), ncol=ncol,
              handlelength=1.4, columnspacing=1.4, **kw)


# --- slide 3 ----------------------------------------------------------------
LOGOS = [  # (file in img/, width on the chart in points)
    ("s03_logo_elcapitan.jpg", 40),
    ("s03_aurora.png", 62),
    ("s03_logo_innsbruck.png", 50),
    ("s03_logo_uibk.png", 54),
    ("s03_logo_univie.jpg", 54),
]
LABELS3 = ["El Capitan", "Aurora", "Innsbruck", "Uni\nInnsbruck", "Uni\nVienna"]


def logo(name, width_pt):
    """A logo scaled to width_pt, downsampled so the SVG stays small."""
    im = Image.open(os.path.join(IMG, name)).convert("RGBA")
    px = int(width_pt * 4)                      # ~4 px per point is plenty
    if im.size[0] > px:
        im = im.resize((px, round(im.size[1] * px / im.size[0])), Image.LANCZOS)
    return OffsetImage(np.asarray(im), zoom=width_pt / float(im.size[0]))


def chart_power(t, path):
    rows = load("s03_power.csv")
    vals = [float(r["average_power_mw"]) for r in rows]
    x = np.arange(len(vals))
    fig, ax = plt.subplots(figsize=(5.4, 4.6))
    ax.bar(x, vals, color=t.blu, width=0.5)
    ax.set_xticks(x, LABELS3, linespacing=1.0)
    ax.tick_params(axis="x", colors=t.fg, length=0)
    ax.set_ylabel("average power [MW]")
    ax.set_ylim(0, 80)
    t.style_axes(ax)
    for xi, v, (name, w) in zip(x, vals, LOGOS):
        ab = AnnotationBbox(logo(name, w), (xi, v), xybox=(0, 8),
                            xycoords="data", boxcoords="offset points",
                            box_alignment=(0.5, 0), annotation_clip=False,
                            frameon=t.name == "dark", pad=0.3,
                            bboxprops=dict(boxstyle="round,pad=0.3", fc=CARD,
                                           ec="none"))
        ax.add_artist(ab)
    save(fig, path, dpi=200)


# --- slide 6 ----------------------------------------------------------------
def chart_efficiency(t, path):
    rows = load("s06_efficiency.csv")
    names = [r["system"] for r in rows]
    rmax = [float(r["rmax_per_power"]) for r in rows]
    rpeak = [float(r["rpeak_per_power"]) for r in rows]
    x = np.arange(len(rows))
    w = 0.36
    fig, ax = plt.subplots(figsize=(5.6, 4.9))
    ax.bar(x - w / 2, rmax, w, color=t.blu, label="Rmax/Power")
    ax.bar(x + w / 2, rpeak, w, color=t.orange, label="Rpeak/Power")
    ax.axhline(10, color=t.fg, linewidth=1.6, linestyle=(0, (5, 3)), zorder=3)
    ax.set_xticks(x, names, rotation=40, ha="right", rotation_mode="anchor")
    ax.set_ylabel("Power Efficiency [GFLOPS/Watt]")
    ax.set_ylim(0, 48)
    ax.set_yticks(range(0, 46, 5))
    ax.set_title("Rmax and Rpeak power efficiency", color=t.fg, pad=10)
    t.style_axes(ax)

    # the accelerators behind the efficient systems, as in the original
    def note(text, xy_text, bars):
        ax.text(*xy_text, text, ha="center", va="bottom", color=t.fg,
                linespacing=1.0)
        for i in bars:
            ax.plot([xy_text[0], i + w / 2], [xy_text[1] - 0.6, rpeak[i] + 0.8],
                    color=t.fg, linewidth=1.0, solid_capstyle="round")
    idx = {n: i for i, n in enumerate(names)}
    note("Nvidia V100", (1.6, 30.5), [idx["Summit"], idx["Sierra"]])
    note("Nvidia A100", (5.6, 44.0), [idx["Perlmutter"], idx["Selene"],
                                      idx["Juwels Booster"]])
    note("Nvidia\nV100", (8.5, 31.0), [idx["HPC5"]])
    legend_below(ax, 2, y=-0.44)
    save(fig, path)


# --- slide 7 ----------------------------------------------------------------
def wrap(name, width=9):
    """Category names on up to three lines, also breaking after a hyphen
    ("Matrix-2000"), which textwrap only does before a letter."""
    return textwrap.fill(name.replace("-", "- "), width,
                         break_long_words=False).replace("- ", "-")


def chart_accelerators(t, path):
    rows = load("s07_accelerators.csv")
    cats = []
    for r in rows:
        if r["accelerator"] not in cats:
            cats.append(r["accelerator"])
    x = [cats.index(r["accelerator"]) for r in rows]
    y = [float(r["gflops_per_watt"]) for r in rows]
    fig, ax = plt.subplots(figsize=(11.0, 4.7))
    # one marker per system; translucent, so stacked systems read darker
    ax.scatter(x, y, s=70, color=t.blu, alpha=0.7, edgecolors="none",
               zorder=3)
    ax.set_xticks(range(len(cats)),
                  [wrap(c) for c in cats], linespacing=1.0)
    ax.tick_params(axis="x", colors=t.fg, length=0)
    ax.set_xlim(-0.6, len(cats) - 0.4)
    ax.set_ylim(0, 40)
    ax.set_ylabel("GFLOPS/Watt")
    t.style_axes(ax)
    save(fig, path)


# --- slides 8 + 9 -----------------------------------------------------------
def brace(ax, x0, x1, y, h, color, n=301, beta=60.0):
    """A horizontal curly brace from x0 to x1 (data coords), sitting on y with
    its tip pointing up to y + h: two sigmoids per half, one for the curl at
    the end and one for the tip in the middle."""
    u = np.linspace(0, 0.5, n // 2 + 1)
    half = 1 / (1 + np.exp(-beta * u)) + 1 / (1 + np.exp(-beta * (u - 0.5)))
    shape = np.concatenate((half, half[-2::-1]))
    shape = (shape - shape.min()) / (shape.max() - shape.min())
    ax.plot(np.linspace(x0, x1, len(shape)), y + h * shape, color=color,
            linewidth=1.6, solid_capstyle="round")


def chart_accelerated(t, lines):
    rows = load("s08_accelerated.csv")
    dates = [datetime.date.fromisoformat(r["list"]) for r in rows]
    styles = {"general": ("general", t.blu), "nvidia": ("nvidia", t.green),
              "not_nvidia": ("not nvidia", t.orange)}
    fig, ax = plt.subplots(figsize=(5.8, 4.6))
    for key in lines:
        label, col = styles[key]
        ax.plot(dates, [int(r[key]) for r in rows], "-o", color=col,
                linewidth=2.2, markersize=4, label=label)
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=11, interval=1))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("Nov-%y"))
    ax.tick_params(axis="x", rotation=90)
    ax.set_xlim(datetime.date(2010, 8, 1), datetime.date(2025, 2, 1))
    ax.set_ylim(0, 250)
    ax.set_title("No. of accelerated systems in Top500", color=t.fg, pad=10)
    t.style_axes(ax)
    # Intel cancels the Xeon Phi line
    num = mdates.date2num
    brace(ax, num(datetime.date(2014, 8, 1)), num(datetime.date(2016, 8, 1)),
          118, 24, t.fg)
    ax.text(num(datetime.date(2015, 8, 1)), 150, "Intel Xeon Phi cancelled",
            ha="center", va="bottom", color=t.fg)
    legend_below(ax, 3, y=-0.25)
    return fig


# --- slide 16 ---------------------------------------------------------------
def chart_cooling(t, path):
    rows = load("s16_cooling.csv")
    names = [textwrap.fill(r["technology"], 24) for r in rows]
    vals = [float(r["fraction_percent"]) for r in rows]
    y = np.arange(len(rows))[::-1]
    fig, ax = plt.subplots(figsize=(5.4, 4.2))
    ax.barh(y, vals, color=t.blu, height=0.6)
    for yi, v in zip(y, vals):
        ax.text(v + 0.8, yi, "%d %%" % v, va="center", color=t.fg,
                fontweight="bold")
    ax.set_yticks(y, names, linespacing=1.0)
    ax.tick_params(axis="y", colors=t.fg, length=0)
    ax.set_xlim(0, 46)
    ax.set_xlabel("Fraction [%]")
    t.style_axes(ax, grid="x")
    save(fig, path)


# --- slide 26 ---------------------------------------------------------------
def chart_turbo(t, path):
    rows = load("s26_avx_turbo.csv")
    x = np.arange(len(rows))
    w = 0.26
    fig, ax = plt.subplots(figsize=(11.0, 4.6))
    for k, (key, label, col) in enumerate([("no_avx", "No AVX", t.blu),
                                           ("avx2", "AVX-2", t.orange),
                                           ("avx512", "AVX-512", t.green)]):
        ax.bar(x + (k - 1) * w, [float(r[key]) for r in rows], w,
               color=col, label=label)
    ax.set_xticks(x, [r["cores"] for r in rows])
    ax.set_xlim(-0.6, len(rows) - 0.4)
    ax.set_ylim(0, 4)
    ax.set_xlabel("Core count")
    ax.set_ylabel("Core clock frequency [GHz]")
    t.style_axes(ax)
    legend_below(ax, 3, y=-0.2)
    save(fig, path)


# --- slide 46 ---------------------------------------------------------------
def chart_fma(t, path):
    rows = load("s46_fma_energy.csv")
    series = [("fp", "FP", t.blu), ("vec_fp", "vec FP", t.orange),
              ("int", "INT", t.brown), ("vec_int", "vec INT", t.green)]
    x = np.arange(len(rows))
    w = 0.19
    fig, ax = plt.subplots(figsize=(5.6, 4.6))
    for k, (key, label, col) in enumerate(series):
        vals = [float(r[key]) for r in rows]
        bars = ax.bar(x + (k - 1.5) * w, vals, w * 0.85, color=col, label=label)
        for b, v in zip(bars, vals):
            ax.text(b.get_x() + b.get_width() / 2, v + 0.012, "%.2f" % v,
                    ha="center", va="bottom", color=t.fg, fontsize=12)
    ax.set_xticks(x, [r["metric"] for r in rows])
    ax.tick_params(axis="x", colors=t.fg, length=0)
    ax.set_ylim(0, 0.8)
    ax.set_title("Energy consumption in nJ for\nIBM POWER7 FMA operations",
                 color=t.fg, pad=10)
    t.style_axes(ax)
    legend_below(ax, 4, y=-0.1)
    save(fig, path)


def main():
    for t in themes(OUT):
        t.apply()
        chart_power(t, t.out("s03_power.svg"))
        chart_efficiency(t, t.out("s06_efficiency.svg"))
        chart_accelerators(t, t.out("s07_accelerators.svg"))
        # one chart shown twice, first with one line, then with all three
        save_aligned([
            (chart_accelerated(t, ["general"]), t.out("s08_accelerated.svg")),
            (chart_accelerated(t, ["general", "nvidia", "not_nvidia"]),
             t.out("s09_accelerated.svg"))])
        chart_cooling(t, t.out("s16_cooling.svg"))
        chart_turbo(t, t.out("s26_avx_turbo.svg"))
        chart_fma(t, t.out("s46_fma_energy.svg"))


if __name__ == "__main__":
    main()
