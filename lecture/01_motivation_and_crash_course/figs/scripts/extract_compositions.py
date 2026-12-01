"""Rebuild the clip-art compositions of this deck as single transparent PNGs.

Several slides illustrate a point by arranging the same few pieces of clip art
(apple trees, workers, a barn) in different ways -- that arrangement *is* the
content, so it has to be preserved. The pieces themselves are drawings that
cannot sensibly be redrawn as TikZ, so the rule "diagrams get redrawn, pictures
stay pictures" puts them here.

Rather than screenshotting the slide (which would bake in a white background
and wreck the dark theme), this reads each picture's position out of the .pptx
and composites the original, transparent assets onto a transparent canvas. The
result drops onto a black slide with no halo.

The work itself is done by tools/pptx_compose.py (shared by every deck that
needs it); this file only names the slides of this deck.

This is a ONE-OFF extraction, not part of the build: it needs the original
.pptx, which is not kept in the repository. Its outputs are committed to
img/ instead, exactly like the CSVs that extract_data.py produces for
lecture 02. Re-run it only if the compositions have to change:

    python figs/scripts/extract_compositions.py path/to/01_....pptx
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DECK = os.path.normpath(os.path.join(HERE, "..", ".."))
OUT = os.path.normpath(os.path.join(DECK, "img"))
sys.path.insert(0, os.path.normpath(os.path.join(DECK, "..", "..", "tools")))

from pptx_compose import compose_slides  # noqa: E402

SLIDES = {
    29: "s29_types",
    30: "s30_data_parallel",
    31: "s31_data_parallel_trees",
    32: "s32_task_parallel",
    33: "s33_hybrid",
}


def main():
    if len(sys.argv) < 2:
        raise SystemExit(__doc__.strip().splitlines()[-1].strip())
    compose_slides(sys.argv[1], SLIDES, OUT)


if __name__ == "__main__":
    main()
