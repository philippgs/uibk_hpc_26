"""Regenerate the measurement charts of this deck from figs/data/*.csv.

These replace the PowerPoint chart objects of slides 20, 28, 31 and 32; the
numbers are the ones that were cached inside the original .pptx (see
extract_data.py). In every chart the baseline is blue and the improved
variant orange, as in the originals.

    s20_simd           plain loop vs. #pragma omp simd (LCC2, gcc 8.2.0)
    s28_llc_misses     false sharing: last-level cache misses, no padding vs. padding
    s28_wall_time      false sharing: wall time, no padding vs. padding
    s31_first_touch    first touch: wall time of the compute loop
    s32_stream         first touch: STREAM memory bandwidth

The two charts of slide 28 stand side by side, and slides 31 and 32 show their
charts in turn at the same place, so each pair is written with save_aligned():
same axes rectangle, same image size.

Each chart is written twice: the dark variant into figs/out/ and the light one
into figs/out/light/ (see shared/figs/figtheme.py).
"""
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from figtheme import save_aligned, themes  # shared/figs, put on PYTHONPATH by build_figs.py

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
OUT = os.path.normpath(os.path.join(HERE, "..", "out"))

FIGSIZE = (5.2, 4.2)


def load(name):
    """(category column, categories, {series: values}) of one CSV."""
    with open(os.path.join(DATA, name), encoding="utf8") as fh:
        rows = list(csv.DictReader(fh))
    key = list(rows[0])[0]
    series = {k: [float(r[k]) for r in rows] for k in rows[0] if k != key}
    return key, [r[key] for r in rows], series


def two_bars(t, name, ylabel, ylim, fmt, scale=1.0):
    """One measurement, baseline vs. improved: two labelled bars."""
    _, _, series = load(name)
    labels = list(series)
    values = [series[k][0] * scale for k in labels]
    fig, ax = plt.subplots(figsize=FIGSIZE)
    bars = ax.bar(labels, values, color=[t.blu, t.orange], width=0.55)
    for b, v in zip(bars, values):
        ax.text(b.get_x() + b.get_width() / 2, v + ylim[1] * 0.015, fmt % v,
                ha="center", va="bottom", color=t.fg)
    ax.set_ylabel(ylabel)
    ax.set_ylim(*ylim)
    t.style_axes(ax)
    return fig


def grouped_bars(t, name, ylabel, ylim, scale=1.0):
    """Several categories, baseline vs. improved side by side in each."""
    _, cats, series = load(name)
    fig, ax = plt.subplots(figsize=FIGSIZE)
    width = 0.36
    for k, (label, colour) in enumerate(zip(series, (t.blu, t.orange))):
        xs = [i + (k - 0.5) * (width + 0.03) for i in range(len(cats))]
        ax.bar(xs, [v * scale for v in series[label]], width=width,
               color=colour, label=label)
    ax.set_xticks(range(len(cats)))
    ax.set_xticklabels(cats)
    ax.set_ylabel(ylabel)
    ax.set_ylim(*ylim)
    t.style_axes(ax)
    # below the axes, as in the originals
    ax.legend(loc="upper center", ncol=2, handlelength=1.0,
              columnspacing=1.2, bbox_to_anchor=(0.5, -0.12))
    return fig


def main():
    for t in themes(OUT):
        # the category labels sit on the slide background, not on the bars
        t.apply(**{"font.size": 14, "xtick.color": t.fg})

        fig = two_bars(t, "s20_simd.csv", "execution time [s]", (0, 9), "%.2f")
        save_aligned([(fig, t.out("s20_simd.svg"))])

        save_aligned([
            (grouped_bars(t, "s28_llc_misses.csv",
                          "last-level cache misses [millions]", (0, 70),
                          scale=1e-6), t.out("s28_llc_misses.svg")),
            (two_bars(t, "s28_wall_time.csv", "wall time [s]", (0, 6), "%.2f"),
             t.out("s28_wall_time.svg"))])

        save_aligned([
            (two_bars(t, "s31_first_touch.csv",
                      "wall time for compute loop [s]", (0, 1.0), "%.3f"),
             t.out("s31_first_touch.svg")),
            (grouped_bars(t, "s32_stream.csv", "memory bandwidth [GB/s]",
                          (0, 70)), t.out("s32_stream.svg"))])


if __name__ == "__main__":
    main()
