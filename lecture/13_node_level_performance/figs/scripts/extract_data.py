"""One-off extraction of the measurements behind this deck's charts.

The four chart slides of the original PowerPoint (20, 28, 31, 32) only carry
their numbers as the cached values of the embedded chart parts. This reads
them out once (with tools/pptx_extract.py); the CSVs it writes under
figs/data are the source of truth for make_charts.py from then on.

    python figs/scripts/extract_data.py path/to/13_node_level_performance.pptx
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "tools")))

from pptx_extract import chart_csv, open_deck  # noqa: E402

# chart part -> (csv name, name of the category column)
CHARTS = {
    "chart1": ("s20_simd.csv", "measurement"),        # slide 20
    "chart3": ("s28_llc_misses.csv", "access"),       # slide 28, left
    "chart2": ("s28_wall_time.csv", "measurement"),   # slide 28, right
    "chart4": ("s31_first_touch.csv", "measurement"), # slide 31
    "chart5": ("s32_stream.csv", "kernel"),           # slide 32
}


def main():
    with open_deck(__doc__) as deck:
        for part, (name, catcol) in CHARTS.items():
            chart_csv(deck, part, os.path.join(DATA, name), catcol)


if __name__ == "__main__":
    main()
