"""One-off extraction of the photos, screenshots and clip art of this deck.

The bitmaps stay bitmaps (see "Figures" in _README.md), but most of them need a
little work on the way out of the .pptx, which is done here (by
tools/pptx_extract.py) rather than by hand so that it can be repeated:

  * the die shot (slides 5 and 9) is shown mirrored both ways in the original
    (flipH and flipV on the picture, i.e. turned by 180 degrees, which is also
    how the annotated die shot of slide 6 is oriented), so it is flipped here
    to match, and recompressed as JPEG -- the embedded PNG is 6.6 MB;
  * the red box that highlights the SoC on the Raspberry Pi screenshot
    (slide 9) is a separate PowerPoint shape on top of the picture; it is
    drawn into the screenshot at the same place;
  * the product photos and the snail clip art come on a white background,
    which would show up as a white square on the dark slide; that background
    (everything white connected to the border) is made transparent, with a
    soft edge;
  * the Alder Lake slide and the snail are cropped the way the slides crop
    them (srcRect).

This is a ONE-OFF extraction, not part of the build: it needs the original
.pptx, which is not kept in the repository. Its outputs are committed to img/
instead. Re-run it only if the images have to change:

    python figs/scripts/extract_images.py path/to/13_node_level_performance.pptx
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "img"))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "tools")))

from pptx_extract import copy_media, extract_pictures, open_deck  # noqa: E402

COPY = {
    "image5.jpeg": "s06_die_shot_annotated.jpg",   # slide 6
    "image8.jpeg": "s09_apple_m1.jpg",             # slide 9
}

PNG = {"optimize": True}
JPG = {"quality": 88, "optimize": True}
PICTURES = [
    # slide, media,        output,                 operations,             save
    (4,  "image3.png",   "s04_alder_lake.png",   ["crop-round"],         PNG),
    (5,  "image4.png",   "s05_die_shot.jpg",     ["rgb", "flip"],        JPG),
    (9,  "image7.png",   "s09_raspberry_pi.png", ["burn"],               PNG),
    (9,  "image6.jpeg",  "s09_gear_s2.png",      ["fade-white"],         PNG),
    (9,  "image9.jpg",   "s09_a64fx.png",        ["fade-white"],         PNG),
    # slide 21: the two hazard icons (the slide uses each at two sizes, from
    # two files; the larger one serves for both here)
    (21, "image10.jpeg", "s21_snail.png",        ["crop", "fade-white"], PNG),
    (21, "image11.png",  "s21_cross.png",        ["rgba"],               PNG),
    # slide 37: SYCL logo (already transparent)
    (37, "image14.png",  "s37_sycl_logo.png",    [],                     PNG),
]


def main():
    with open_deck(__doc__) as deck:
        copy_media(deck, OUT, COPY)
        extract_pictures(deck, OUT, PICTURES)


if __name__ == "__main__":
    main()
