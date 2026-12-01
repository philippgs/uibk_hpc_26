"""One-off extraction of the bitmaps this deck keeps as bitmaps (photos,
screenshots, third-party plots, logos) from the original PowerPoint deck.
Its outputs are committed to img/; re-run it only if they have to change:

    python figs/scripts/extract_images.py path/to/12_energy.pptx

Mostly this is a copy under a descriptive name, plus two things the slides
did on top of the pictures (both done by tools/pptx_extract.py):

  * Slide 20 crops the PowerSensor 2 photo (srcRect); the crop is applied.
  * Slide 5 marks up the two Top500 / Green500 screenshots with red lines and
    boxes drawn as PowerPoint shapes (accelerator names underlined, the power
    and efficiency columns boxed). They are the point of the slide, so they
    are burnt into the screenshots here: every line/rectangle that overlaps a
    picture is mapped from slide coordinates into the picture's pixels and
    drawn onto it. The canvas grows where a box sticks out of its picture.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.normpath(os.path.join(HERE, "..", "..", "img"))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "tools")))

from pptx_extract import copy_media, extract_pictures, open_deck  # noqa: E402

# media file in the .pptx -> name in img/
COPY = {
    "image8.jpg": "s03_logo_elcapitan.jpg",
    "image7.png": "s03_aurora.png",
    "image6.png": "s03_logo_innsbruck.png",
    "image3.png": "s03_logo_uibk.png",
    "image5.jpg": "s03_logo_univie.jpg",
    "image9.png": "s04_exaflop_projection.png",
    "image13.png": "s15_sd650_node.png",
    "image12.jpeg": "s15_sd650_cold_plate.jpg",
    "image15.png": "s17_heat_rejection.png",
    "image16.png": "s17_energy_balance.png",
    "image17.png": "s19_shunt_oscilloscope.png",
    "image19.png": "s20_voltech_pm1000.png",
    "image20.png": "s20_powermon2.png",
    "image21.jpeg": "s28_pcie_riser.jpg",
    "image22.png": "s29_rapl_smoothed.png",
    "image23.png": "s29_rapl_raw.png",
    "image24.png": "s35_rizvandi_savings.png",
    "image25.png": "s37_bitflip_heatmap.png",
    "image26.png": "s38_bitflip_savings.png",
}

PICTURES = [
    # slide, media,       output,                  operations,     save options
    (20, "image18.png", "s20_powersensor2.png", ["crop-round"], {}),
    (5,  "image10.png", "s05_top500.png",       ["burn-grow"],  {}),
    (5,  "image11.png", "s05_green500.png",     ["burn-grow"],  {}),
]


def main():
    with open_deck(__doc__) as deck:
        copy_media(deck, IMG, COPY)
        extract_pictures(deck, IMG, PICTURES)


if __name__ == "__main__":
    main()
