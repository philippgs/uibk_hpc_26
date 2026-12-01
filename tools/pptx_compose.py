"""Rebuild clip-art compositions of a PowerPoint slide as one transparent PNG.

Some slides make their point by *arranging* a few pieces of clip art (apple
trees, workers, a barn, ...). The arrangement is the content and has to be
preserved, but the pieces are drawings that cannot sensibly be redrawn as
TikZ, so the rule "diagrams get redrawn, pictures stay pictures" lands here.

Rather than screenshotting the slide (which would bake in a white background
and wreck the dark theme), this reads each picture's position out of the .pptx
and composites the original, transparent assets onto a transparent canvas. The
result drops onto a black slide with no halo.

The .pptx geometry (nested <p:grpSp> groups, <a:srcRect> crops, flips and
rotation) is read by tools/pptx_extract.py. A rotated picture is turned about
the centre of its frame, as PowerPoint does, and the canvas grows to fit it.

Straight connectors between the pictures are drawn as navy arrows.

This is a ONE-OFF extraction, not part of the build: it needs the original
.pptx, which is not kept in the repository. Its outputs are committed to the
deck's img/ instead. A deck keeps its slide list in a small wrapper script
(see lecture/01_.../figs/scripts/extract_compositions.py), or calls this
directly:

    python tools/pptx_compose.py <deck.pptx> <out dir> <slide>:<name> ...
"""
import os
import sys

from PIL import Image, ImageDraw

from pptx_extract import Deck, crop, drop_white_background, flip, is_opaque, \
    trim as trim_alpha

EMU_PER_IN = 914400.0
DPI = 150.0
NAVY = (0, 51, 97, 255)


def load_image(deck, item):
    im = deck.image(item).convert("RGBA")
    # Clip art exported without transparency carries a white box that would
    # glare on a black slide. Only strip it when the image really is fully
    # opaque -- never touch something that already has an alpha channel.
    if is_opaque(im):
        im = drop_white_background(im)
    return crop(im, item.crop)


def compose(deck, n, only=None, dpi=DPI, trim=False):
    """Slide n's pictures and straight connectors as one RGBA image, or None.
    `only` restricts it to the pictures of those media names (no arrows);
    `trim` crops the result to what it draws."""
    def px(emu):
        return int(round(emu / EMU_PER_IN * dpi))

    items = [s for s in deck.shapes(n)
             if (s.kind == "pic" and s.media
                 and (only is None or s.media_name in only))
             or (only is None and s.kind == "cxnSp"
                 and "straightConnector" in s.prst)]
    if not items:
        return None

    x0 = min(i.x for i in items)
    y0 = min(i.y for i in items)
    x1 = max(i.x + i.w for i in items)
    y1 = max(i.y + i.h for i in items)

    # place everything first: a rotated picture may stick out of the frames
    placed, turned = [], []
    for it in items:
        left, top = px(it.x - x0), px(it.y - y0)
        w, h = max(1, px(it.w)), max(1, px(it.h))
        if it.kind == "pic":
            im = flip(load_image(deck, it), it.fliph, it.flipv)
            im = im.resize((w, h), Image.LANCZOS)
            if it.rot % 360:
                # PowerPoint rotates clockwise about the centre of the frame
                im = im.rotate(-it.rot, resample=Image.BICUBIC, expand=True)
                left = px(it.x + it.w / 2) - px(x0) - im.width // 2
                top = px(it.y + it.h / 2) - px(y0) - im.height // 2
                turned.append((left, top, im.width, im.height))
            placed.append((it, im, left, top, w, h))
        else:
            placed.append((it, None, left, top, w, h))

    ox = -min([0] + [t[0] for t in turned])
    oy = -min([0] + [t[1] for t in turned])
    cw = max([px(x1 - x0) or 1] + [t[0] + t[2] for t in turned]) + ox
    ch = max([px(y1 - y0) or 1] + [t[1] + t[3] for t in turned]) + oy
    canvas = Image.new("RGBA", (cw, ch), (0, 0, 0, 0))
    draw = ImageDraw.Draw(canvas)

    for it, im, left, top, w, h in placed:
        left, top = left + ox, top + oy
        if im is not None:
            canvas.alpha_composite(im, (left, top))
            continue
        y = top + h // 2
        xa, xb = (left + w, left) if it.fliph else (left, left + w)
        draw.line([(xa, y), (xb, y)], fill=NAVY, width=max(2, px(38100)))
        d = 1 if xb > xa else -1
        head = max(6, px(150000))
        draw.polygon([(xb, y), (xb - d * head, y - head // 2),
                      (xb - d * head, y + head // 2)], fill=NAVY)
    return trim_alpha(canvas) if trim else canvas


def compose_slides(pptx, slides, out_dir):
    """Write one transparent PNG per slide: `slides` maps a slide number to
    the output name (without .png)."""
    os.makedirs(out_dir, exist_ok=True)
    with Deck(pptx) as deck:
        for n, name in sorted(slides.items()):
            canvas = compose(deck, n)
            if canvas:
                path = os.path.join(out_dir, name + ".png")
                canvas.save(path)
                print("wrote %-28s %dx%d" % (os.path.basename(path), *canvas.size))


def main():
    if len(sys.argv) < 4:
        raise SystemExit(__doc__.strip().splitlines()[-1].strip())
    slides = {}
    for arg in sys.argv[3:]:
        n, _, name = arg.partition(":")
        slides[int(n)] = name or "s%02d_composition" % int(n)
    compose_slides(sys.argv[1], slides, sys.argv[2])


if __name__ == "__main__":
    main()
