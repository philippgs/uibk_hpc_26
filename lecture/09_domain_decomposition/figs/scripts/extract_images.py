"""One-off extraction of the pictures and videos of this deck into img/.

    python figs/scripts/extract_images.py path/to/09_domain_decomposition.pptx

Most media are copied as they are (screenshots, a chart from a paper, the two
videos; the .m4v of slide 35 is an H.264 MP4 and is stored as .mp4 so that
browsers accept it).

The particle-in-cell plots of slides 25-28 are matplotlib renders of
simulation output, for which there is no data left, so they stay bitmaps. On
the slides their legend ("initial position" / "final position") was a pair of
PowerPoint shapes next to the picture; it is drawn into the picture here, at
the same place and in the plot's own colours, so it stays with the plot on its
light card. (That legend is text, which tools/pptx_extract.py's burn() does
not draw, so it stays here.)

This is a ONE-OFF extraction, not part of the build: it needs the original
.pptx, which is not kept in the repository. Its outputs are committed to img/
instead (see "Scripts that need the original .pptx" in _README.md).
"""
import os
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.normpath(os.path.join(HERE, "..", "..", "img"))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "tools")))

from pptx_extract import copy_media, open_deck, save  # noqa: E402

COPY = {
    "media1.mp4": "media1.mp4",     # slide 22: binary star system
    "media2.m4v": "media2.mp4",     # slide 35: AllScale load balancing
    "image18.png": "image18.png",   # slide 30: Intel Trace Analyzer
    "image20.png": "image20.png",   # slide 42: Rizvandi et al., energy savings
    "image21.png": "image21.png",   # slide 50: godbolt, -O0
    "image22.png": "image22.png",   # slide 51: godbolt, -O1
}

PARTICLES = {
    "image15.png": "s25_uniform.png",
    "image16.png": "s26_cluster.png",
    "image3.png": "s27_explosion.png",
    "image17.png": "s28_beam.png",
}

# legend geometry, in pixels of the 1221x1349 plots (the picture is 4.202 in
# wide on the slide, so 290.6 px per inch): the legend sat at the bottom right,
# its text reaching past the picture's right edge
PPI = 1221 / 4.202
NAVY, ORANGE = (0x00, 0x33, 0x61), (0xF3, 0x92, 0x00)


def font(size):
    for name in ("calibri.ttf", "Carlito-Regular.ttf", "DejaVuSans.ttf"):
        for d in ("C:/Windows/Fonts", "/usr/share/fonts/truetype/crosextra",
                  "/usr/share/fonts/truetype/dejavu"):
            p = os.path.join(d, name)
            if os.path.exists(p):
                return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def with_legend(plot):
    plot = plot.convert("RGB")
    canvas = Image.new("RGB", (int(5.20 * PPI), int(4.95 * PPI)), "white")
    canvas.paste(plot, (0, 0))
    d = ImageDraw.Draw(canvas)
    f = font(int(0.20 * PPI))
    r = 0.046 * PPI
    for (cx, cy), colour, label in (((3.32, 4.50), NAVY, "initial position"),
                                    ((3.32, 4.78), ORANGE, "final position")):
        x, y = cx * PPI, cy * PPI
        d.ellipse((x - r, y - r, x + r, y + r), fill=colour)
        d.text((x + 0.14 * PPI, y), label, fill=(0x10, 0x10, 0x10), font=f, anchor="lm")
    return canvas


def main():
    with open_deck(__doc__) as deck:
        copy_media(deck, IMG, COPY)
        for src, dst in PARTICLES.items():
            save(with_legend(deck.image(src)), os.path.join(IMG, dst), optimize=True)


if __name__ == "__main__":
    main()
