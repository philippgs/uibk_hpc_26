"""Pull the photographs and videos of this deck out of the original .pptx.

Most of them are copied to img/ unchanged (die shots, the SYCL logo, the
Grace Hopper diagram, the H100 photo, the two videos and their poster frames).
Three of them need work first, because the slides place them on the page
rather than showing them as rectangles:

  * the AMD EPYC CPU (image6.png) and the Tesla GPU (image7.jpg) are product
    shots on an opaque white background, which would glare as a white box on
    the black slide. The white *background* is made transparent (the flood
    fill of tools/pptx_extract.py, which leaves white inside the object
    alone), and the GPU gets the crop the slides apply to it.
  * the CPU always appears together with a RAM module that PowerPoint rotates
    by ~98 degrees. The pair is composed by tools/pptx_compose.py from the
    geometry on slide 15, rotation included, into one transparent PNG:
    img/host_cpu_ram.png. Slides 15, 31 and 32 all use that pair.

This is a ONE-OFF extraction, not part of the build: it needs the original
.pptx, which is not kept in the repository. Its outputs are committed to img/.

    python figs/scripts/extract_photos.py path/to/11_accelerators.pptx
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.normpath(os.path.join(HERE, "..", "..", "img"))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "tools")))

from pptx_compose import compose  # noqa: E402
from pptx_extract import copy_media, extract_pictures, open_deck, save  # noqa: E402

# copied as they are
COPY = {name: name for name in [
    "image3.jpeg", "image4.jpeg", "image9.png", "image11.png",
    "image12.png", "image13.png", "image14.png", "media1.mp4", "media2.mp4"]}

PICTURES = [
    # slide, media,      output,          operations,               save options
    (15, "image7.jpg", "gpu_tesla.png", ["white", "crop", "trim"], {}),
]


def main():
    with open_deck(__doc__) as deck:
        copy_media(deck, OUT, COPY)
        # CPU + rotated RAM module, as arranged on slide 15; 250 dpi keeps the
        # CPU shot at about its native resolution
        pair = compose(deck, 15, only={"image6.png", "image8.png"}, dpi=250, trim=True)
        save(pair, os.path.join(OUT, "host_cpu_ram.png"))
        extract_pictures(deck, OUT, PICTURES)


if __name__ == "__main__":
    main()
