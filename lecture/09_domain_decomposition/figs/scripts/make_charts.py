"""Regenerate the charts of this deck.

    s07_balanced.svg, s07_imbalanced.svg   per-rank time, from data/per_rank_time.csv
                                          (the second one is shown again on slide 20)
    s14_commvolume.svg                    communication volume of slabs, poles and
                                          cubes -- the formulas of slides 11-13
    s29_ipic3d.svg                        iPIC3D strong scaling, from data/ipic3d_scaling.csv

The CSVs hold the numbers that were cached inside the original .pptx (see
extract_data.py). Slide 14 is a chart of a formula, so it has no CSV: the
communication volume per rank of a 3D heat stencil with L cells per
dimension, N ranks and w bytes per cell is

    slabs  c_1D = 2 w L^2        poles  c_2D = 4 w L^2 / N^(1/2)
    cubes  c_3D = 6 w L^2 / N^(2/3)

The ranks are coloured as in the TikZ figures (figs/_decomp.tex): orange,
cyan, fg, green. Each chart is written twice: the dark variant into figs/out/
and the light one into figs/out/light/ (see shared/figs/figtheme.py).
"""
import csv
import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from figtheme import save_aligned, themes  # shared/figs, put on PYTHONPATH by build_figs.py

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
OUT = os.path.normpath(os.path.join(HERE, "..", "out"))

RANK_COLOURS = ["orange", "cyan", "fg", "green"]


def load(name):
    with open(os.path.join(DATA, name), encoding="utf8") as fh:
        return list(csv.DictReader(fh))


# --- slides 7 and 20: per-rank time --------------------------------------------

def per_rank(t, rows, column):
    fig, ax = plt.subplots(figsize=(5.4, 3.5))
    ax.bar(["Rank %s" % r["rank"] for r in rows], [float(r[column]) for r in rows],
           width=0.35, color=[getattr(t, c) for c in RANK_COLOURS])
    ax.set_title("per-rank time", color=t.fg, pad=12)
    ax.set_ylim(0, 1.4)
    ax.set_yticks(np.arange(0, 1.41, 0.2))
    t.style_axes(ax)
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="both", length=0)
    return fig


# --- slide 14: communication volume ----------------------------------------------

def commvolume(t, path):
    L = np.linspace(0, 1, 400)            # problem size, relative
    N = np.linspace(1, 100, 400)          # number of ranks
    LL, NN = np.meshgrid(L, N)
    w = 1.0
    cases = [("slabs", 2 * w * LL ** 2),
             ("poles", 4 * w * LL ** 2 / NN ** 0.5),
             ("cubes", 6 * w * LL ** 2 / NN ** (2.0 / 3))]
    vmax = 2 * w                          # the largest volume of the slabs
    fig = plt.figure(figsize=(11.0, 4.9))
    arrow = dict(arrowstyle="-|>", color=t.blu, lw=2.2, mutation_scale=16,
                 shrinkA=0, shrinkB=0)
    for n, (name, c) in enumerate(cases):
        ax = fig.add_axes([0.07 + n * 0.315, 0.33, 0.245, 0.55])
        ax.imshow(c, origin="lower", extent=(0, 1, 0, 1), aspect="auto",
                  cmap="gnuplot2", vmin=0, vmax=vmax, interpolation="bilinear")
        ax.set_xlim(-0.02, 1.13)
        ax.set_ylim(-0.02, 1.2)
        ax.set_axis_off()
        ax.annotate("", xy=(1.13, -0.02), xytext=(-0.02, -0.02), arrowprops=arrow)
        ax.annotate("", xy=(-0.02, 1.2), xytext=(-0.02, -0.02), arrowprops=arrow)
        ax.text(0.5, 1.12, name, ha="center", va="center", color=t.fg, fontsize=17)
        ax.text(0.5, -0.1, "problem size", ha="center", va="top", color=t.fg,
                fontsize=16)
        ax.text(-0.1, 0.5, "number of ranks", ha="right", va="center", color=t.fg,
                fontsize=16, rotation=90)
    # the colour scale, shared by all three
    cb = fig.add_axes([0.07, 0.115, 0.875, 0.055])
    cb.imshow(np.linspace(0, 1, 512)[None, :], cmap="gnuplot2", aspect="auto",
              extent=(0, 1, 0, 1))
    cb.set_axis_off()
    ar = fig.add_axes([0.07, 0.03, 0.875, 0.08])
    ar.set_xlim(0, 1.0)
    ar.set_ylim(0, 1)
    ar.set_axis_off()
    ar.annotate("", xy=(1.0, 0.85), xytext=(0, 0.85), arrowprops=arrow)
    ar.text(0.5, 0.45, "communication volume", ha="center", va="top", color=t.fg,
            fontsize=16)
    fig.savefig(path, format="svg", transparent=True, bbox_inches="tight", pad_inches=0.05)
    plt.close(fig)
    print("wrote", os.path.join(os.path.basename(os.path.dirname(path)),
                                os.path.basename(path)))


# --- slide 29: iPIC3D strong scaling ---------------------------------------------

CASES = [("uniform", "blu", "o"), ("cluster", "orange", "s"),
         ("explosion", "brown", "x"), ("beam", "green", "D")]


def ipic3d(t, path, rows):
    cores = ["1", "2", "4", "8", "16", "32", "64"]
    fig, axes = plt.subplots(1, 2, figsize=(11.6, 4.5))
    for ax, column, title, ylim, step in (
            (axes[0], "speedup", "Relative Speedup", 50, 10),
            (axes[1], "efficiency", "Parallel Efficiency", 1.2, 0.2)):
        for case, role, marker in CASES:
            pts = [r for r in rows if r["case"] == case]
            ax.plot([cores.index(r["cores"]) for r in pts],
                    [float(r[column]) for r in pts], "-", marker=marker,
                    color=getattr(t, role), linewidth=2.2, markersize=6,
                    markeredgewidth=1.6, label=case)
        ax.set_title(title, color=t.fg, pad=12)
        ax.set_xticks(range(len(cores)))
        ax.set_xticklabels(cores)
        ax.set_xlim(-0.5, len(cores) - 0.5)
        ax.set_xlabel("number of cores")
        ax.set_ylim(0, ylim)
        ax.set_yticks(np.arange(0, ylim + step / 2, step))
        t.style_axes(ax)
        ax.spines["left"].set_visible(False)
        ax.tick_params(axis="y", length=0)
    axes[1].yaxis.set_major_formatter(plt.FormatStrFormatter("%.1f"))
    fig.subplots_adjust(left=0.06, right=0.99, top=0.88, bottom=0.3, wspace=0.18)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="lower center",
               bbox_to_anchor=(0.5, 0.0), ncol=4, handlelength=2.2, columnspacing=2.0)
    fig.savefig(path, format="svg", transparent=True, bbox_inches="tight")
    plt.close(fig)
    print("wrote", os.path.join(os.path.basename(os.path.dirname(path)),
                                os.path.basename(path)))


def main():
    per_rank_rows = load("per_rank_time.csv")
    scaling_rows = load("ipic3d_scaling.csv")
    for t in themes(OUT):
        # the category labels sit on the slide background, not on the bars
        t.apply(**{"font.size": 15, "xtick.color": t.fg, "axes.titlesize": 17})
        # the two charts of slide 7 sit side by side: same axes, same size
        save_aligned([
            (per_rank(t, per_rank_rows, "balanced"), t.out("s07_balanced.svg")),
            (per_rank(t, per_rank_rows, "imbalanced"), t.out("s07_imbalanced.svg"))])
        commvolume(t, t.out("s14_commvolume.svg"))
        ipic3d(t, t.out("s29_ipic3d.svg"), scaling_rows)


if __name__ == "__main__":
    main()
