"""One-off extraction of the chart data that was trapped in the original
PowerPoint decks. Run once; the CSVs it writes under figs/data are the source
of truth for make_charts.py from then on.

This deck has two originals, and the script takes either or both; which one
it is looking at is told by the file name:

  12_energy.pptx       the lecture as converted     -> figs/data/sNN_*.csv
  sustainability.pptx  a later talk that reworked part of the material
                       (its slides 9-16 replaced/extended the start of the
                       deck)                         -> figs/data/sustNN_*.csv

The numbers prefixed to the CSVs are the slide numbers in *that* original, so
the two sets cannot collide.

Every chart object keeps a cached copy of its numbers in its chart part
(ppt/charts/chartN.xml); those are what PowerPoint drew, so they are what is
read here (by tools/pptx_extract.py). Charts that needed more than a straight
copy:

  * 12_energy slides 8 and 9 use Top500 list dates as categories, which the
    chart stores as Excel date serials (45597 = 2024-11-01), newest first.
    They are written as ISO dates, oldest first. Both slides show the same
    data (slide 8 only the "general" line), so there is one CSV for the two.
  * sustainability slides 11 and 12 are XY scatter charts whose series do not
    share their points; they are written in long form (series, x, y). On
    slide 11 x is a release date (Excel serial; the "best so far" step lines
    put the riser of a step at day - 0.01, which becomes the day before), on
    slide 12 the frontier points carry the model names as data labels, which
    go into a label column, with the side of the point they sit on (t, b, l,
    r) next to it.
  * sustainability slides 13, 14 and 15 (stacked bars, two line series) have
    series that cover only some categories; the gaps stay empty cells.
  * sustainability slides 10 and 16 colour single bars differently (LineShine
    among the AI data centres; classic search among the AI requests). That
    is data too, read from the chart's point overrides into a column.

12_energy slide 16's survey chart is not here: it is a picture in the .pptx,
not a chart; its seven values are printed on the bars and were typed into
figs/data/s16_cooling.csv by hand. Slide 7 ("Power Efficiency of all Top 500
Systems") is not here either: its chart held the November 2021 list, and it
now shows a current list instead, taken from top500.org (see make_charts.py).

    python figs/scripts/extract_data.py path/to/12_energy.pptx [path/to/sustainability.pptx]
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data"))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "tools")))

from pptx_extract import chart_csv, excel_date, num, write_csv  # noqa: E402
from originals import run  # noqa: E402


def out(name):
    return os.path.join(DATA, name)


# --- 12_energy.pptx ---------------------------------------------------------

# chart part -> (csv name, header, options); one row per category
CHARTS = {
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


def energy_lecture(deck):
    for part, (name, header, kw) in CHARTS.items():
        chart_csv(deck, part, out(name), header, **kw)


# --- sustainability.pptx ----------------------------------------------------

def unescape(s):
    return s.replace("&lt;", "<").replace("&gt;", ">").replace("&amp;", "&")


def gappy(deck, part, path, header):
    """One row per category, one column per series; a series that has no
    value for a category leaves the cell empty (stacked bars that change
    their split, two line series that cover different years)."""
    series = deck.chart(part)
    cats = {}
    for _, c, _ in series:
        cats.update(c)
    write_csv(path, header,
              [[unescape(cats[i])] + [num(s[2][i]) if i in s[2] else "" for s in series]
               for i in sorted(cats)])


def point_styles(deck, part):
    """{point index: colour} of a chart's first series' per-point overrides
    (<c:dPt>), as the theme or RGB colour name; points without one are left
    out."""
    x = deck.read("ppt/charts/%s.xml" % part).decode("utf8")
    ser = re.search(r"<c:ser>.*?</c:ser>", x, re.S).group(0)
    out = {}
    for d in re.findall(r"<c:dPt>.*?</c:dPt>", ser, re.S):
        idx = int(re.search(r'<c:idx val="(\d+)"', d).group(1))
        col = re.search(r'<a:(?:schemeClr|srgbClr) val="(\w+)"', d)
        if col:
            out[idx] = col.group(1)
    return out


def highlighted(deck, part, path, header, kind):
    """A one-series bar chart with some bars set off in another colour:
    category, value, and `kind(colour override or None)` per bar."""
    (_, cats, vals), = deck.chart(part)
    styles = point_styles(deck, part)
    write_csv(path, header, [[unescape(cats[i]), num(vals[i]), kind(styles.get(i))]
                             for i in sorted(cats)])


def data_labels(deck, part, series_no):
    """{point index: (label text, position)} of the data labels a scatter
    series carries; position is the side of the point (t, b, l, r)."""
    x = deck.read("ppt/charts/%s.xml" % part).decode("utf8")
    ser = re.findall(r"<c:ser>.*?</c:ser>", x, re.S)[series_no]
    out = {}
    for d in re.findall(r"<c:dLbl>.*?</c:dLbl>", ser, re.S):
        pos = re.search(r'<c:dLblPos val="(\w+)"', d)
        out[int(re.search(r'<c:idx val="(\d+)"', d).group(1))] = (
            "".join(re.findall(r"<a:t>([^<]*)</a:t>", d)), pos.group(1) if pos else "")
    return out


def scatter(deck, part, path, header, x=lambda v: num(v), labels=None):
    """XY series in long form: series, x, y (, label), points in series order."""
    rows = []
    for k, (name, xs, ys) in enumerate(deck.chart(part)):
        lab = data_labels(deck, part, k) if labels else {}
        for i in sorted(ys):
            row = [unescape(name), x(xs[i]), num(ys[i])]
            rows.append(row + list(lab.get(i, ("", ""))) if labels else row)
    write_csv(path, header, rows)


def search_request(category):
    """'Wikipedia page view:  0.011 Wh' -> 'Wikipedia page view' (the value
    is the bar's own number, so the printed one is not kept twice)."""
    return category.rsplit(":", 1)[0].strip()


def sustainability(deck):
    # slide 9: the same comparison as 12_energy slide 3, LineShine for El Capitan
    chart_csv(deck, "chart1", out("sust09_power.csv"), ["site", "average_power_mw"])
    # slide 10: LineShine vs. AI data centres; LineShine is the one in orange
    highlighted(deck, "chart2", out("sust10_ai_datacentres.csv"),
                ["system", "power_mw", "highlight"],
                lambda c: "yes" if c == "accent2" else "")
    # slide 11: energy per prompt vs. release date, plus best-so-far steps
    scatter(deck, "chart3", out("sust11_llm_release.csv"),
            ["series", "release", "wh_per_prompt"],
            x=lambda v: excel_date(v).isoformat())
    # slide 12: energy per prompt vs. benchmark score, plus labelled frontier
    scatter(deck, "chart4", out("sust12_llm_performance.csv"),
            ["series", "intelligence_index", "wh_per_prompt", "label", "label_pos"],
            labels=True)
    # slides 13-15: shares of electricity, stacked bars and lines with gaps
    gappy(deck, "chart5", out("sust13_world_datacentres.csv"),
          ["year", "no_ai_split", "conventional", "ai_focused"])
    gappy(deck, "chart6", out("sust14_us_share.csv"),
          ["period", "estimate", "low_end", "up_to_high_end"])
    gappy(deck, "chart7", out("sust15_ireland.csv"),
          ["year", "measured_cso", "eirgrid_forecast"])
    gappy(deck, "chart8", out("sust15_virginia.csv"),
          ["period", "estimate", "low_end", "up_to_high_end"])
    # slide 16: Wh per request; classic search is the one in orange
    (_, cats, vals), = deck.chart("chart9")
    styles = point_styles(deck, "chart9")
    write_csv(out("sust16_search.csv"), ["request", "wh", "kind"],
              [[search_request(cats[i]), num(vals[i]),
                "search" if styles.get(i) == "accent2" else "ai"]
               for i in sorted(cats)])


def main():
    run(__doc__, {"12_energy": energy_lecture, "sustainability": sustainability})


if __name__ == "__main__":
    main()
