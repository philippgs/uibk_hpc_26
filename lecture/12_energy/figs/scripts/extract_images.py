"""One-off extraction of the bitmaps this deck keeps as bitmaps (photos,
screenshots, third-party plots, logos) from the original PowerPoint decks.
Its outputs are committed to img/; re-run it only if they have to change.

Like extract_data.py, it takes either or both originals and tells them apart
by file name: 12_energy.pptx (the lecture; img/sNN_*) and sustainability.pptx
(a later talk that reworked part of it; img/sustNN_*, numbered after its own
slides). Pictures the two share byte for byte (the Aurora photo and the
university/city logos of the power comparison) are only taken from
12_energy.pptx.

Mostly this is a copy under a descriptive name, plus what the slides did on
top of the pictures (done by tools/pptx_extract.py):

  * 12_energy slide 20 crops the PowerSensor 2 photo (srcRect); the crop is
    applied.
  * 12_energy slide 5 and sustainability slides 17 and 18 mark up Top500 / Green500
    screenshots with red lines and boxes drawn as PowerPoint shapes
    (accelerator names underlined, the power and efficiency columns boxed).
    They are the point of the slides, so they are burnt into the screenshots
    here: every line/rectangle that overlaps a picture is mapped from slide
    coordinates into the picture's pixels and drawn onto it. The canvas grows
    where a box sticks out of its picture.

    python figs/scripts/extract_images.py path/to/12_energy.pptx [path/to/sustainability.pptx]
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.normpath(os.path.join(HERE, "..", "..", "img"))
sys.path.insert(0, os.path.normpath(os.path.join(HERE, "..", "..", "..", "..", "tools")))

from pptx_extract import copy_media, extract_pictures  # noqa: E402
from originals import run  # noqa: E402

# per original: media file in the .pptx -> name in img/, and the pictures
# that need operations: (slide, media, output, operations, save options)
ORIGINALS = {
    "12_energy": dict(
        copy={
            "image7.png": "s03_aurora.png",
            "image6.png": "s03_logo_innsbruck.png",
            "image3.png": "s03_logo_uibk.png",
            "image5.jpg": "s03_logo_univie.jpg",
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
        },
        pictures=[
            (20, "image18.png", "s20_powersensor2.png", ["crop-round"], {}),
            (5,  "image10.png", "s05_top500.png",       ["burn-grow"],  {}),
            (5,  "image11.png", "s05_green500.png",     ["burn-grow"],  {}),
        ]),
    "sustainability": dict(
        copy={
            "image10.jpeg": "sust08_lineshine.jpg",          # also on slide 9's chart
            "image18.png": "sust20_supermuc_power.png",
        },
        pictures=[
            (17, "image15.png", "sust17_top500.png", ["burn-grow"], {}),
            (18, "image16.png", "sust18_green500.png", ["burn-grow"], {}),
            # an opaque aerial photo, stored as a 3.5 MB PNG
            (10, "image9.png", "sust10_ai_datacentre.jpg", ["rgb"], {"quality": 88}),
        ]),
}


def extractor(spec):
    def extract(deck):
        copy_media(deck, IMG, spec["copy"])
        extract_pictures(deck, IMG, spec["pictures"])
    return extract


def main():
    run(__doc__, {stem: extractor(spec) for stem, spec in ORIGINALS.items()})


if __name__ == "__main__":
    main()
