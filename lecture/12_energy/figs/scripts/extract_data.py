"""One-off extraction of the chart data that was trapped in the original
PowerPoint deck. Run once; the CSVs it writes under figs/data are the source
of truth for make_charts.py from then on.

    python figs/scripts/extract_data.py path/to/12_energy.pptx

Every chart object of the deck keeps a cached copy of its numbers in its chart
part (ppt/charts/chartN.xml); those are what PowerPoint drew, so they are what
is read here (by tools/pptx_extract.py). Two charts needed more than a
straight copy:

  * Slide 7 ("Power Efficiency of all Top 500 Systems") is a scatter plot
    built as a *line chart*: the embedded workbook has one row per accelerator
    and one column per system, i.e. 120 "series" that are really just slots
    (series k = the k-th system with that accelerator), drawn as markers
    without lines. What it actually holds is one efficiency value per system,
    so it is written in long form: one row per system.
  * Slides 8 and 9 use Top500 list dates as categories, which the chart
    stores as Excel date serials (45597 = 2024-11-01), newest first. They are
    written as ISO dates, oldest first. Both slides show the same data (slide
    8 only the "general" line), so there is one CSV for the two.

Slide 16's survey chart is not here: it is a picture in the .pptx, not a
chart; its seven values are printed on the bars and were typed into
figs/data/s16_cooling.csv by hand.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "tools")))

from pptx_extract import chart_csv, excel_date, num, open_deck, write_csv  # noqa: E402

# chart part -> (csv name, header, options); one row per category
CHARTS = {
    # slide 3: average power draw of two supercomputers vs. a city etc.
    "chart1": ("s03_power.csv", ["site", "average_power_mw"], {}),
    # slide 6: Rmax/Rpeak per watt of the Nov '21 top systems
    "chart2": ("s06_efficiency.csv", ["system", "rmax_per_power", "rpeak_per_power"], {}),
    # slides 8 + 9: accelerated systems per Top500 list
    "chart5": ("s08_accelerated.csv", ["list", "general", "nvidia", "not_nvidia"],
               dict(cat=lambda c: excel_date(c).isoformat(), sort=True)),
    # slide 26: turbo frequency vs. active cores, per instruction set
    "chart6": ("s26_avx_turbo.csv", ["cores", "no_avx", "avx2", "avx512"], {}),
    # slide 46: energy per FMA operation on POWER7
    "chart7": ("s46_fma_energy.csv", ["metric", "fp", "vec_fp", "int", "vec_int"], {}),
}


def accelerators(deck):
    """Slide 7: one row per system (see the docstring), grouped by slot."""
    rows = []
    for _, cats, vals in deck.chart("chart3"):
        rows += [(cats[i], i, float(v)) for i, v in sorted(vals.items())]
    rows.sort(key=lambda r: (r[1], -r[2]))
    write_csv(os.path.join(DATA, "s07_accelerators.csv"),
              ["accelerator", "gflops_per_watt"], [[c, num(v)] for c, _, v in rows])


def main():
    with open_deck(__doc__) as deck:
        for part, (name, header, kw) in CHARTS.items():
            chart_csv(deck, part, os.path.join(DATA, name), header, **kw)
        accelerators(deck)


if __name__ == "__main__":
    main()
