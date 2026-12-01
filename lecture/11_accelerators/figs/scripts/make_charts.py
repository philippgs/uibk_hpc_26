"""Regenerate the two charts of this deck from figs/data/*.csv.

  s02_top500.svg      accelerated systems in the TOP500 lists (slide 2)
  s40_throughput.svg  CRONOS on Celerity, throughput per GPU (slide 40)

Both replace PowerPoint chart objects; the numbers are the ones that were
cached inside the original .pptx (see extract_data.py). Each chart is written
twice: the dark variant into figs/out/ and the light one into figs/out/light/
(see shared/figs/figtheme.py).
"""
import csv
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

from figtheme import themes  # shared/figs, put on PYTHONPATH by build_figs.py

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
OUT = os.path.normpath(os.path.join(HERE, "..", "out"))

MONTHS = {"06": "Jun", "11": "Nov"}


def load(name):
    with open(os.path.join(DATA, name), encoding="utf8") as fh:
        return list(csv.DictReader(fh))


def save(fig, path):
    fig.tight_layout()
    fig.savefig(path, format="svg", transparent=True, bbox_inches="tight")
    plt.close(fig)
    print("wrote", os.path.join(os.path.basename(os.path.dirname(path)),
                                os.path.basename(path)))


def chart_top500(t, rows):
    x = list(range(len(rows)))
    fig, ax = plt.subplots(figsize=(6.4, 5.0))
    for key, role in (("general", "blu"), ("nvidia", "green"),
                      ("not nvidia", "orange")):
        ax.plot(x, [int(r[key]) for r in rows], "-o", color=getattr(t, role),
                linewidth=2.2, markersize=4.5, label=key)
    # one tick per November list, labelled like the original ("Nov-10")
    ticks = [i for i, r in enumerate(rows) if r["list"].endswith("-11")]
    ax.set_xticks(ticks)
    ax.set_xticklabels(["%s-%s" % (MONTHS["11"], rows[i]["list"][2:4]) for i in ticks],
                       rotation=90)
    ax.set_xlim(-0.6, len(rows) - 0.4)
    ax.set_ylim(0, 250)
    ax.set_title("No. of accelerated systems in Top500", color=t.fg)
    t.style_axes(ax)
    ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.24), ncol=3,
              handlelength=1.8, columnspacing=1.4)
    return fig


def chart_throughput(t, rows):
    gpus = [r["gpus"] for r in rows]
    vals = [float(r["cells_per_gpu_per_s"]) / 1e6 for r in rows]
    fig, ax = plt.subplots(figsize=(6.0, 4.6))
    ax.plot(gpus, vals, "-o", color=t.blu, linewidth=2.2, markersize=6)
    ax.set_ylim(0, 1.4)
    ax.set_xlabel("No. of GPUs")
    ax.set_ylabel("Throughput [million cells per GPU / s]")
    ax.set_title("Throughput", color=t.fg)
    t.style_axes(ax)
    return fig


def main():
    top500 = load("top500_accelerators.csv")
    cronos = load("cronos_throughput.csv")
    for t in themes(OUT):
        t.apply(**{"font.size": 14})
        save(chart_top500(t, top500), t.out("s02_top500.svg"))
        save(chart_throughput(t, cronos), t.out("s40_throughput.svg"))


if __name__ == "__main__":
    main()
