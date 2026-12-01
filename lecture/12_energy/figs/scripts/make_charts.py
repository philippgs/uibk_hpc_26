"""Regenerate the charts of this deck from the CSVs in figs/data/.

The deck has two originals (see extract_data.py): the lecture,
12_energy.pptx, and a later talk, sustainability.pptx, whose slides 8-17 and
20 replaced and extended the start of the lecture. Nearly all charts were
PowerPoint chart objects; figs/scripts/extract_data.py pulled their cached
numbers out of the originals once, and those CSVs are the source of truth now.
Their numbers are the slide numbers in the original they come from:

    sust09_power.csv          average power: LineShine vs. a city etc.
    sust10_ai_datacentres.csv LineShine vs. AI data centres
    sust11_llm_release.csv    LLM energy per prompt vs. release date   } same y
    sust12_llm_performance.csv  ... vs. benchmark score, with frontier } axis
    sust13_world_datacentres.csv  data centres' share of world electricity
    sust14_us_share.csv       ... of US electricity
    sust15_ireland.csv,
    sust15_virginia.csv       two hot spots, one two-panel chart
    sust16_search.csv         energy per request, AI vs. classic search
    s06_efficiency.csv        Rmax/Rpeak per watt, Nov '21 top systems
    s07_green500_2026_11.csv  efficiency of every system on the Nov 2026
                              Green500, grouped by accelerator (from
                              top500.org, not from the original)
    s08_accelerated.csv       accelerated systems per Top500 list (slides 8+9)
    s26_avx_turbo.csv         turbo frequency vs. active cores
    s46_fma_energy.csv        energy per FMA operation on POWER7

s04_exaflop_projection.csv is not from the originals either. Slide 4 showed a
2021 HPCwire figure (power of the TOP500 and Green500 #1, extrapolated
linearly to one exaflop); this redraws it up to the latest list. Per list it
holds the TOP500 #1's Rmax and power and the Green500 #1's efficiency, as
printed on https://top500.org/lists/top500/YYYY/MM/ and
https://top500.org/lists/green500/YYYY/MM/ (the older Green500 tables give
MFLOPS/W; converted to GFLOPS/W). top500.org has no Green500 lists before
June 2013, so that series starts there.

s16_cooling.csv is the exception: slide 16 showed the survey result as a
picture of a chart. Its seven values are printed on the bars, so they were
typed in by hand and the chart is redrawn like the others -- as horizontal
bars, since the long category names do not fit under seven columns at a
legible size.

The power comparison puts the logos/photos of the five sites above their
bars, and slide 10 the photo of the largest AI site above its neighbours.
They come from img/ (committed bitmaps); in the dark variant each logo sits
on a small light card, like the .fig-card screenshots, since the logos
assume a white page.

Every chart is written twice: the dark variant into figs/out/ and the light
one into figs/out/light/ (see shared/figs/figtheme.py). Charts shown in turn
are saved with save_aligned() and line up exactly: slides 8 and 9 (one chart,
first one line, then three) and sustainability 11 and 12 (two charts with
the same y axis).
"""
import csv
import datetime
import os
import re
import textwrap

import matplotlib
matplotlib.use("Agg")
import matplotlib.colors
import matplotlib.ticker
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


# --- sustainability slide 9 (replaces slide 3) -----------------------------
LOGOS = [  # (file in img/, width on the chart in points), one per bar
    ("sust08_lineshine.jpg", 54),
    ("s03_aurora.png", 56),
    ("s03_logo_innsbruck.png", 50),
    ("s03_logo_uibk.png", 54),
    ("s03_logo_univie.jpg", 54),
]
LABELS9 = ["LineShine", "Aurora", "Innsbruck", "Uni\nInnsbruck", "Uni\nVienna"]


def logo(name, width_pt):
    """A logo scaled to width_pt, downsampled so the SVG stays small."""
    im = Image.open(os.path.join(IMG, name)).convert("RGBA")
    px = int(width_pt * 4)                      # ~4 px per point is plenty
    if im.size[0] > px:
        im = im.resize((px, round(im.size[1] * px / im.size[0])), Image.LANCZOS)
    return OffsetImage(np.asarray(im), zoom=width_pt / float(im.size[0]))


def chart_power(t, path):
    rows = load("sust09_power.csv")
    vals = [float(r["average_power_mw"]) for r in rows]
    x = np.arange(len(vals))
    fig, ax = plt.subplots(figsize=(5.4, 4.6))
    ax.bar(x, vals, color=t.blu, width=0.5)
    ax.set_xticks(x, LABELS9, linespacing=1.0)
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


# --- sustainability slides 10-16 --------------------------------------------
# Colours of the originals mapped onto the theme palette: navy bars -> blu,
# orange -> orange; the LLM vendors' own colours (red, blue, teal, purple)
# -> orange, blu, green, brown; the three teal "best so far" tiers -> cyan,
# faded towards the slide background in three steps, like the original's
# light to dark teal. The fainter "up to high end" part of a projection is
# orange lightened towards white (transparency would turn it brown on the
# black slide).
VENDORS = [("Anthropic", "orange"), ("OpenAI", "blu"), ("Google", "green"),
           ("Open-weight models", "brown")]
TIERS = [("Tier <20: best so far", 0.5), ("Tier 20–35: best so far", 0.25),
         ("Tier 35+: best so far", 0.0)]      # faded towards the page
HIGH_END = 0.45  # white mixed into the "up to high end" part of a projection


def mix(colour, other, amount):
    """colour mixed with `amount` parts of `other` (0 = unchanged)."""
    c, o = matplotlib.colors.to_rgb(colour), matplotlib.colors.to_rgb(other)
    return tuple(x + (y - x) * amount for x, y in zip(c, o))


def lighter(colour, amount):
    return mix(colour, "#FFFFFF", amount)


def faded(t, colour, amount):
    """colour faded towards the slide: black in the dark theme, white in the
    light one, so the faintest tier is the least prominent in both."""
    return mix(colour, "#000000" if t.name == "dark" else "#FFFFFF", amount)


def ink(t):
    """Text on a filled bar: dark on the dark theme's light bars, white on
    the light theme's dark ones."""
    return "#10243A" if t.name == "dark" else "#FFFFFF"


def plain(v, _=None):
    """A log axis tick as a plain number (0.01, 0.1, 1, 10)."""
    return "%g" % v


def thousands(v, _=None):
    return "{:,.0f}".format(v)


def arrow(ax, t, start, end):
    ax.annotate("", xy=end, xytext=start,
                arrowprops=dict(arrowstyle="-|>", color=t.fg, lw=1.8,
                                mutation_scale=16, shrinkA=0, shrinkB=0))


def chart_ai_datacentres(t, path):
    """Slide 10: LineShine among AI data centres, with the Stargate site."""
    rows = load("sust10_ai_datacentres.csv")
    x = np.arange(len(rows))
    vals = [float(r["power_mw"]) for r in rows]
    fig, ax = plt.subplots(figsize=(11.0, 4.6))   # wide: seven long names
    ax.bar(x, vals, width=0.34,
           color=[t.orange if r["highlight"] else t.blu for r in rows])
    ax.set_xticks(x, [textwrap.fill(r["system"], 15, break_long_words=False)
                      for r in rows],
                  linespacing=1.0)
    ax.tick_params(axis="x", colors=t.fg, length=0)
    ax.set_xlim(-0.6, len(rows) - 0.4)
    ax.set_ylim(0, 2500)
    ax.set_ylabel("Power (MW)")
    t.style_axes(ax)
    # the photo of the largest site, pointing at its bar
    ax.add_artist(AnnotationBbox(logo("sust10_ai_datacentre.jpg", 180),
                                 (3.55, 2020), frameon=False,
                                 annotation_clip=False))
    ax.text(3.55, 1390, "(28x Innsbruck, in case you were wondering)",
            ha="center", va="center", color=t.fg, fontsize=14)
    arrow(ax, t, (4.55, 2170), (5.78, 1985))
    save(fig, path, dpi=200)


def log_energy_axis(ax):
    ax.set_yscale("log")
    ax.set_ylim(0.01, 1)
    ax.set_yticks([0.01, 0.1, 1], ["0.01", "0.10", "1.00"])
    ax.yaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.set_ylabel("Energy per prompt (Wh, log scale)")


def vendor_points(ax, t, rows, xkey, xconv):
    for name, role in VENDORS:
        pts = [r for r in rows if r["series"] == name]
        ax.scatter([xconv(r[xkey]) for r in pts],
                   [float(r["wh_per_prompt"]) for r in pts],
                   s=55, color=getattr(t, role), edgecolors="none", zorder=3,
                   label=name)


def chart_llm_release(t):
    """Slide 11: energy per prompt over release date, with the best model so
    far in three performance tiers as step lines."""
    rows = load("sust11_llm_release.csv")
    day = datetime.date.fromisoformat
    fig, ax = plt.subplots(figsize=(9.6, 4.3))
    vendor_points(ax, t, rows, "release", day)
    for name, fade in TIERS:
        pts = [r for r in rows if r["series"] == name]
        ax.plot([day(r["release"]) for r in pts],
                [float(r["wh_per_prompt"]) for r in pts],
                color=faded(t, t.cyan, fade), linewidth=2.4, zorder=2,
                label=name)
    log_energy_axis(ax)
    ax.set_xlim(datetime.date(2024, 1, 1), datetime.date(2027, 1, 1))
    ax.xaxis.set_major_locator(mdates.MonthLocator(bymonth=(1, 7)))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.set_xlabel("Release date")
    t.style_axes(ax, grid="both")
    legend_below(ax, 4, y=-0.2)
    return fig


LABEL_AT = {  # data label side -> (offset in points, alignment)
    "t": ((0, 7), dict(ha="center", va="bottom")),
    "b": ((0, -7), dict(ha="center", va="top")),
    "r": ((7, 0), dict(ha="left", va="center")),
    "l": ((-7, 0), dict(ha="right", va="center")),
}


def chart_llm_performance(t):
    """Slide 12: energy per prompt over benchmark score, with the labelled
    efficiency frontier."""
    rows = load("sust12_llm_performance.csv")
    fig, ax = plt.subplots(figsize=(9.6, 4.3))
    vendor_points(ax, t, rows, "intelligence_index", float)
    front = [r for r in rows if r["series"] == "Efficiency frontier"]
    fx = [float(r["intelligence_index"]) for r in front]
    fy = [float(r["wh_per_prompt"]) for r in front]
    ax.plot(fx, fy, color=t.fg, linestyle=(0, (4, 3)), linewidth=1.8,
            zorder=2, label="Efficiency frontier")
    for r, x, y in zip(front, fx, fy):
        off, align = LABEL_AT[r["label_pos"]]
        ax.annotate(r["label"], (x, y), xytext=off, textcoords="offset points",
                    color=t.fg, fontsize=11.5, **align)
    log_energy_axis(ax)
    ax.set_xlim(0, 60)
    ax.set_xlabel("Performance (Artificial Analysis Intelligence Index)")
    t.style_axes(ax, grid="both")
    legend_below(ax, 5, y=-0.2)
    return fig


def gap(v):
    return float(v) if v else 0.0


def stacked(ax, t, cats, layers, width=0.65, labels=False):
    """Stacked bars: layers is a list of (values, colour, legend label);
    with labels, each non-empty segment gets its value printed inside."""
    bottom = np.zeros(len(cats))
    x = np.arange(len(cats))
    for vals, col, label in layers:
        v = np.array([gap(s) for s in vals])
        ax.bar(x, v, width, bottom=bottom, color=col, label=label)
        if labels:
            for xi, b, h in zip(x, bottom, v):
                if h:
                    ax.text(xi, b + h / 2, thousands(h), ha="center",
                            va="center", color=ink(t), fontsize=13)
        bottom += v
    ax.set_xticks(x, cats)
    ax.tick_params(axis="x", colors=t.fg, length=0)


def chart_world(t, path):
    """Slide 13: data centres' electricity use, with the AI share."""
    rows = load("sust13_world_datacentres.csv")
    fig, ax = plt.subplots(figsize=(9.6, 4.2))
    stacked(ax, t, [r["year"] for r in rows], [
        ([r["no_ai_split"] for r in rows], t.blu,
         "Data centres (no AI split published)"),
        ([r["conventional"] for r in rows], t.blu,
         "Conventional data centres"),
        ([r["ai_focused"] for r in rows], t.orange,
         "AI-focused data centres")], labels=True)
    ax.set_ylim(0, 1400)
    ax.set_yticks(range(0, 1401, 200))
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(thousands))
    ax.set_ylabel("TWh per year")
    t.style_axes(ax)
    # share of the world's electricity, 2025 -> 2030
    arrow(ax, t, (1.0, 485), (2.05, 950))
    ax.text(0.98, 810, "1.5% → 3%\n(or +100%)", ha="left", va="center",
            color=t.fg, fontsize=17, linespacing=1.3)
    legend_below(ax, 3, y=-0.12)
    save(fig, path)


def projection_layers(t, rows, labels):
    return [([r["estimate"] for r in rows], t.blu, labels[0]),
            ([r["low_end"] for r in rows], t.orange, labels[1]),
            ([r["up_to_high_end"] for r in rows], lighter(t.orange, HIGH_END),
             labels[2])]


def chart_us(t, path):
    """Slide 14: US data centres' share of electricity, with projections."""
    rows = load("sust14_us_share.csv")
    fig, ax = plt.subplots(figsize=(9.6, 4.2))
    stacked(ax, t, [r["period"] for r in rows], projection_layers(
        t, rows, ["Estimate", "Projection, low end", "Projection, up to high end"]))
    ax.set_ylim(0, 18)
    ax.set_yticks(range(0, 19, 3))
    ax.set_ylabel("Share of US electricity (%)")
    t.style_axes(ax)
    ax.text(1.25, 16.2, "17% of US energy\nproduction", ha="left", va="center",
            color=t.fg, fontsize=17, linespacing=1.2)
    arrow(ax, t, (2.24, 16.4), (2.62, 16.9))
    legend_below(ax, 3, y=-0.12)
    save(fig, path)


def chart_hotspots(t, path):
    """Slide 15: Ireland (measured and forecast share) next to Virginia."""
    ire = load("sust15_ireland.csv")
    vir = load("sust15_virginia.csv")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(9.6, 4.1))
    for key, col, label in [("measured_cso", t.blu, "Measured (CSO, metered)"),
                            ("eirgrid_forecast", t.orange,
                             "EirGrid forecast (incl. other new large loads)")]:
        pts = [r for r in ire if r[key]]
        a1.plot([int(r["year"]) for r in pts], [float(r[key]) for r in pts],
                "-o", color=col, linewidth=2.6, markersize=5, label=label)
    a1.set_xlim(2014.5, 2034.5)
    a1.set_xticks(range(2015, 2031, 5))
    a1.set_ylim(0, 40)
    a1.set_yticks(range(0, 41, 10))
    a1.set_ylabel("%")
    a1.set_title("Ireland: data centres’ share of electricity (%)",
                 color=t.fg, fontweight="bold", pad=12)
    t.style_axes(a1)
    a1.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=1)

    stacked(a2, t, [r["period"] for r in vir],
            projection_layers(t, vir, ["Estimate", "Low end", "Up to high end"]),
            width=0.6)
    a2.set_ylim(0, 60)
    a2.set_yticks(range(0, 61, 10))
    a2.set_ylabel("%")
    a2.set_title("Virginia (USA): share of state electricity (%)",
                 color=t.fg, fontweight="bold", pad=12)
    t.style_axes(a2)
    a2.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=3,
              handlelength=1.4, columnspacing=1.4)
    fig.tight_layout(w_pad=3)
    save(fig, path)


def chart_search(t, path):
    """Slide 16: energy per request, AI vs. classic search, on a log axis."""
    rows = load("sust16_search.csv")
    y = np.arange(len(rows))          # first row at the bottom, as drawn
    wh = [float(r["wh"]) for r in rows]
    fig, ax = plt.subplots(figsize=(9.6, 4.3))
    ax.barh(y, [v - 0.01 for v in wh], left=0.01, height=0.7,
            color=[t.orange if r["kind"] == "search" else t.blu for r in rows])
    ax.set_xscale("log")
    ax.set_xlim(0.01, 100)
    ax.xaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(plain))
    ax.set_yticks(y, ["%s:  %g Wh" % (r["request"], v) for r, v in zip(rows, wh)])
    ax.tick_params(axis="y", colors=t.fg, length=0)
    ax.set_ylim(-0.6, len(rows) - 0.4)
    ax.set_xlabel("Wh per request (log scale)")
    t.style_axes(ax, grid="x")
    save(fig, path)


# --- slide 4 ----------------------------------------------------------------
def chart_exaflop(t, path):
    """Power one exaflop would take at the efficiency of the fastest (TOP500
    #1) and of the most efficient (Green500 #1) system of each list, i.e.
    10^9 GFLOPS divided by GFLOPS/W -- a linear extrapolation, as in the
    original HPCwire figure."""
    rows = load("s04_exaflop_projection.csv")
    dates = [datetime.date(*map(int, r["list"].split("-")), 1) for r in rows]
    # Rmax [TFLOPS] / power [kW] is GFLOPS/W; 1 EFLOPS = 10^9 GFLOPS -> MW
    top = [1000.0 * float(r["top500_power_kw"]) / float(r["top500_rmax_tflops"])
           for r in rows]
    green = [(d, 1000.0 / float(r["green500_gflops_per_watt"]))
             for d, r in zip(dates, rows) if r["green500_gflops_per_watt"]]
    fig, ax = plt.subplots(figsize=(9.6, 4.3))
    ax.plot(dates, top, "-o", color=t.blu, linewidth=2.2, markersize=4,
            label="fastest system (TOP500 #1)")
    ax.plot([d for d, _ in green], [v for _, v in green], "-o", color=t.green,
            linewidth=2.2, markersize=4, label="most efficient system (Green500 #1)")
    # stops at the last list, so it does not run through the value labels
    ax.hlines(20, datetime.date(2007, 6, 1), dates[-1], color=t.muted,
              linewidth=1.2, linestyle=(0, (2, 3)))
    ax.text(datetime.date(2008, 1, 1), 20 * 0.86, "20 MW", color=t.muted,
            va="top", ha="left")
    ax.set_yscale("log")
    ax.set_ylim(8, 8000)
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(thousands))
    ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter())
    ax.set_ylabel("power extrapolated to 1 exaflop [MW]")
    ax.xaxis.set_major_locator(mdates.YearLocator(2))
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y"))
    ax.set_xlim(datetime.date(2007, 6, 1), datetime.date(2028, 3, 1))
    ax.set_xlabel("list release")
    t.style_axes(ax)
    # the latest value of each line, next to its end
    for value, col in ((top[-1], t.blu), (green[-1][1], t.green)):
        ax.annotate("%.1f MW" % value, (dates[-1], value), xytext=(8, 0),
                    textcoords="offset points", va="center", color=col)
    legend_below(ax, 2, y=-0.2)
    save(fig, path)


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

# The Green500 pages name each system's accelerator only inside its hardware
# description ("..., NVIDIA H100 SXM5 80GB, Infiniband NDR, ..."), so it is
# read from there: the first rule that matches wins, a system matching none
# has no accelerator listed. Within a vendor the order is by generation.
ACCELERATORS = [
    ("None", None),
    ("NVIDIA P100", r"\bG?P100\b"),
    ("NVIDIA V100", r"\bG?V100\b"),
    ("NVIDIA A100", r"\bA100\b"),
    ("NVIDIA H100", r"\bH100\b"),          # before H200: "NVIDIA H100/H200"
    ("NVIDIA H200", r"\bH200\b"),
    ("NVIDIA GH200", r"GH200|Grace Hopper|GH Superchip"),
    ("NVIDIA B200", r"\bB200\b"),
    ("AMD MI210", r"MI210\b"),
    ("AMD MI250X", r"MI250X\b"),
    ("AMD MI300A", r"MI300A\b"),
    ("Intel GPU Max", r"Data Center GPU Max"),
    ("Hygon DCU", r"Deep Computing Processor"),
    ("NEC Vector Engine", r"Vector Engine"),
]


def accelerator(description):
    for name, pattern in ACCELERATORS[1:]:
        if re.search(pattern, description):
            return name
    return ACCELERATORS[0][0]


def chart_accelerators(t, path):
    """Slide 7: GFLOPS/W of every system of the November 2026 Green500 (all
    TOP500 systems that report their power), grouped by accelerator."""
    rows = load("s07_green500_2026_11.csv")
    groups = [accelerator(r["description"]) for r in rows]
    cats = [name for name, _ in ACCELERATORS if name in groups]
    x = [cats.index(g) for g in groups]
    y = [float(r["gflops_per_watt"]) for r in rows]
    fig, ax = plt.subplots(figsize=(11.0, 4.4))
    # one marker per system; translucent, so stacked systems read darker
    ax.scatter(x, y, s=70, color=t.blu, alpha=0.7, edgecolors="none",
               zorder=3)
    # 14 groups side by side: one word per line ("NEC / Vector / Engine")
    ax.set_xticks(range(len(cats)),
                  ["%s\n(%d)" % (c.replace(" ", "\n"), groups.count(c))
                   for c in cats], linespacing=1.0)
    ax.tick_params(axis="x", colors=t.fg, length=0)
    ax.set_xlim(-0.6, len(cats) - 0.4)
    ax.set_ylim(0, 80)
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
        # sustainability.pptx slides 9-16
        chart_power(t, t.out("sust09_power.svg"))
        chart_ai_datacentres(t, t.out("sust10_ai_datacentres.svg"))
        # the same y axis on consecutive slides: keep it in place
        save_aligned([
            (chart_llm_release(t), t.out("sust11_llm_release.svg")),
            (chart_llm_performance(t), t.out("sust12_llm_performance.svg"))])
        chart_world(t, t.out("sust13_world_datacentres.svg"))
        chart_us(t, t.out("sust14_us_share.svg"))
        chart_hotspots(t, t.out("sust15_hotspots.svg"))
        chart_search(t, t.out("sust16_search.svg"))
        # 12_energy.pptx
        chart_exaflop(t, t.out("s04_exaflop_projection.svg"))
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
