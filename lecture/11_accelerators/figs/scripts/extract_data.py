"""One-off extraction of the chart data that was trapped in the original
PowerPoint deck. Run once; the CSVs it writes under figs/data are the source of
truth for make_charts.py from then on.

    python figs/scripts/extract_data.py path/to/11_accelerators.pptx

  chart1 (slide 2)   accelerated systems in the TOP500, per list since Nov 2010
                     -> figs/data/top500_accelerators.csv
  chart2 (slide 40)  CRONOS on Celerity, throughput per GPU
                     -> figs/data/cronos_throughput.csv

The values are the ones cached in the chart parts (read by
tools/pptx_extract.py). The TOP500 categories are Excel date serials
(formatted "mmm-yy" in the chart); they are written out as plain YYYY-MM list
dates.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "tools")))

from pptx_extract import chart_csv, excel_date, open_deck  # noqa: E402

# chart part -> (csv name, header or name of the category column, options)
CHARTS = {
    "chart1": ("top500_accelerators.csv", "list",
               dict(cat=lambda c: excel_date(c).strftime("%Y-%m"), sort=True)),
    "chart2": ("cronos_throughput.csv", ["gpus", "cells_per_gpu_per_s"],
               dict(cat=int, val="%.1f")),
}


def main():
    with open_deck(__doc__) as deck:
        for part, (name, header, kw) in CHARTS.items():
            chart_csv(deck, part, os.path.join(DATA, name), header, **kw)


if __name__ == "__main__":
    main()
