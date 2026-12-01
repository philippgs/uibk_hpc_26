"""Regenerate the overview table of task-based programming models (slide 36).

The original slide shows a screenshot of Table 2 of Thoman et al., "A taxonomy
of task-based parallel programming technologies for high-performance
computing", J. Supercomputing 74 (2018). It is rebuilt here as a real HTML
table from figs/data/s36_models.csv, so it follows the deck's theme instead of
being a white rectangle on a black slide.

Like lecture 02's latency table, the output lands in figs/, not figs/out/, and
is committed: Quarto resolves {{< include >}} before the pre-render hook runs,
so an include target in the disposable figs/out/ would break a clean checkout.
"""
import csv
import html
import os
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.normpath(os.path.join(HERE, "..", "data", "s36_models.csv"))
OUT = os.path.normpath(os.path.join(HERE, "..", "s36_models_table.md"))

# The table ends up as inline HTML on the slide, so it reads the custom
# properties that shared/uibk-light.scss redefines for the light theme; the
# fallbacks are the dark values.
FG = "var(--fig-fg, #F2F4F7)"
MUTED = "var(--fig-muted, #9FB0C3)"

# (group title, tint, [(csv column, header label), ...]) -- the paper's four
# column groups, each with its own pale tint. The tints are translucent CI
# colours (green / orange / navy-blue / grey), so they read on black and white.
GROUPS = [
    ("Architectural", "139,199,79", [
        ("communication_model", "Communication<br>Model"),
        ("distributed_memory", "Distributed<br>Memory"),
        ("heterogeneity", "Heterogeneity"),
    ]),
    ("Task System", "243,146,0", [
        ("graph_structure", "Graph Structure"),
        ("task_partitioning", "Task Partitioning"),
        ("result_handling", "Result Handling"),
        ("task_cancellation", "Task Cancellation"),
    ]),
    ("Management", "127,176,224", [
        ("worker_management", "Worker<br>Management"),
        ("resilience_management", "Resilience<br>Management"),
        ("work_mapping", "Work Mapping"),
        ("synchronization", "Synchronization"),
    ]),
    ("Eng.", "159,176,195", [
        ("technological_readiness", "Technological<br>Readiness"),
        ("implementation_type", "Implementation<br>Type"),
    ]),
]

# shading of the three blocks of rows, darkest first as in the paper
ROW_TINT = {"Library": 0.16, "Extension": 0.08, "Lang.": 0.0}

# i / e (implicit / explicit) are set bold, like the paper does
BOLD = {"i", "e", "i/e"}


def cell(value):
    v = html.escape(value)
    return "<b>%s</b>" % v if value in BOLD else v


def main():
    with open(DATA, encoding="utf8") as fh:
        rows = list(csv.DictReader(fh))
    blocks = OrderedDict()
    for r in rows:
        blocks.setdefault(r["implementation_type"], []).append(r)

    out = ['<div class="pm-table"><table><thead>']

    # group titles
    out.append('<tr><th class="corner"></th>')
    for title, tint, cols in GROUPS:
        out.append('<th colspan="%d" class="grp" style="background:rgba(%s,0.30)">%s</th>'
                   % (len(cols), tint, title))
    out.append("</tr>")

    # rotated column labels
    out.append('<tr><th class="corner"></th>')
    for title, tint, cols in GROUPS:
        for ci, (_, label) in enumerate(cols):
            cls = "rot first" if ci == 0 else "rot"
            out.append('<th class="%s" style="background:rgba(%s,0.12)"><span>%s</span></th>'
                       % (cls, tint, label))
    out.append("</tr></thead><tbody>")

    data_cols = [c for _, _, cols in GROUPS for c, _ in cols if c != "implementation_type"]
    firsts = {cols[0][0] for _, _, cols in GROUPS}
    for bi, (kind, members) in enumerate(blocks.items()):
        last = " last" if bi == len(blocks) - 1 else ""
        a = ROW_TINT.get(kind, 0.0)
        bg = ' style="background:rgba(159,176,195,%.2f)"' % a if a else ""
        for i, r in enumerate(members):
            cls = ' class="blk"' if i == 0 else ""
            out.append("<tr%s%s><th class=\"name\">%s</th>" % (cls, bg, html.escape(r["model"])))
            for c in data_cols:
                first = ' class="first"' if c in firsts else ""
                out.append("<td%s>%s</td>" % (first, cell(r[c])))
            if i == 0:
                out.append('<td class="kind%s" rowspan="%d"><span>%s</span></td>'
                           % (last, len(members), html.escape(kind)))
            out.append("</tr>")
    out.append("</tbody></table></div>")

    # the selectors start with .reveal to outrank reveal.js's own table rules
    css = """
<style>
.reveal .pm-table table{border-collapse:collapse;font-size:0.7em;margin:0 auto;color:%(fg)s}
.reveal .pm-table th,.reveal .pm-table td{padding:2px 20px;text-align:center;vertical-align:middle;
  border:none;line-height:1.2}
.reveal .pm-table th.grp{font-weight:600;padding:3px 6px}
.reveal .pm-table th.rot{vertical-align:bottom;padding:6px 12px;font-weight:400}
.reveal .pm-table th.rot span,.reveal .pm-table td.kind span{writing-mode:vertical-rl;
  transform:rotate(180deg);display:inline-block;text-align:left;white-space:nowrap}
.reveal .pm-table thead tr:last-child th{border-bottom:2px solid %(fg)s}
.reveal .pm-table th.name{text-align:right;font-weight:400;padding-right:18px;white-space:nowrap}
.reveal .pm-table .first{border-left:1px solid %(muted)s}
.reveal .pm-table tr.blk th,.reveal .pm-table tr.blk td{border-top:1px solid %(muted)s}
.reveal .pm-table tbody tr:last-child th,.reveal .pm-table tbody tr:last-child td{border-bottom:2px solid %(fg)s}
.reveal .pm-table td.kind{border-left:1px solid %(muted)s}
.reveal .pm-table td.kind.last{border-bottom:2px solid %(fg)s}
</style>
""" % {"fg": FG, "muted": MUTED}

    with open(OUT, "w", encoding="utf8") as fh:
        fh.write(css + "\n" + "".join(out) + "\n")
    print("wrote", OUT, "->", len(rows), "models")


if __name__ == "__main__":
    main()
