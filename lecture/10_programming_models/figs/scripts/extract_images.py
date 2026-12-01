"""Copy the photos and the comic of this deck out of the original .pptx.

Three pictures stay pictures (see "Figures" in the repository README):

    image3.png   xkcd 927 "Standards"               (slide 6)
    image4.jpeg  MARCONI cabling, cabinets          (slide 17, right)
    image5.jpeg  MARCONI cabling, cable tray        (slide 17, left)

image5 is stored landscape in the .pptx and only turned upright by the
picture's 90-degree rotation on the slide, so it is rotated here once instead
of in CSS (the rotation is read from the slide by tools/pptx_extract.py).

This is a ONE-OFF extraction, not part of the build: it needs the original
.pptx, which is not kept in the repository. Its outputs are committed to
img/. Re-run it only if the pictures have to change:

    python figs/scripts/extract_images.py path/to/10_programming_models.pptx
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "img"))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "tools")))

from pptx_extract import copy_media, extract_pictures, open_deck  # noqa: E402

COPY = {"image3.png": "image3.png", "image4.jpeg": "image4.jpeg"}

PICTURES = [
    # slide, media,       output,        operations, save options
    (17, "image5.jpeg", "image5.jpeg", ["rotate"], {"quality": 92}),
]


def main():
    with open_deck(__doc__) as deck:
        copy_media(deck, OUT, COPY)
        extract_pictures(deck, OUT, PICTURES)


if __name__ == "__main__":
    main()
