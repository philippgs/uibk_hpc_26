"""One-off extraction of the chart data that was trapped in the original
PowerPoint deck. Run once; the CSVs it writes under figs/data are the source of
truth for make_charts.py from then on.

    python figs/scripts/extract_data.py path/to/09_domain_decomposition.pptx

    data/per_rank_time.csv   slides 7 and 20: per-rank time, balanced and not
    data/ipic3d_scaling.csv  slide 29: iPIC3D strong scaling, 1M particles, LCC2

The charts on slide 7 (right) and slide 20 hold the same four numbers, so they
are one column here. The chart parsing is tools/pptx_extract.py's.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "tools")))

from pptx_extract import open_deck, write_csv  # noqa: E402


def r6(v):
    """A cached value rounded to 6 decimals; None where a series has no point
    (the shorter series on slide 29)."""
    return None if v is None else round(float(v), 6)


def main():
    with open_deck(__doc__) as deck:
        # every chart of a slide, as its list of series
        slide7, slide20, slide29 = ([deck.chart(c) for c in deck.charts(n)]
                                    for n in (7, 20, 29))

    (balanced,), (imbalanced,) = slide7
    assert slide20[0][0][2] == imbalanced[2], "slide 20 differs"
    (_, ranks, b), (_, _, i) = balanced, imbalanced
    write_csv(os.path.join(DATA, "per_rank_time.csv"), ["rank", "balanced", "imbalanced"],
              [[ranks[k].replace("Rank ", ""), r6(b.get(k)), r6(i.get(k))]
               for k in sorted(ranks)])

    speedup, efficiency = slide29
    rows = []
    for (name, cores, s), (_, _, e) in zip(speedup, efficiency):
        rows += [[name, cores[i], r6(s[i]), r6(e.get(i))] for i in sorted(cores) if i in s]
    write_csv(os.path.join(DATA, "ipic3d_scaling.csv"),
              ["case", "cores", "speedup", "efficiency"], rows)


if __name__ == "__main__":
    main()
