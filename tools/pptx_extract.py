"""Shared building blocks for getting things *out* of a PowerPoint deck.

Every deck converted from a .pptx needs some of the same pieces: find a
slide's pictures and the media behind them, apply what the slide does to a
picture (crop, flip, rotate), lift a white background off a product shot,
burn red markup shapes into a screenshot, or read a chart's cached numbers.
They live here once; tools/pptx_dump.py, tools/pptx_compose.py and the
decks' one-off figs/scripts/extract_*.py are thin users of it.

    deck = Deck("12_energy.pptx")
    deck.pictures(5)                  # Shape per picture, in slide coordinates
    deck.shapes(5)                    # every sp/pic/cxnSp, groups flattened
    deck.chart("chart3")              # [(name, {idx: cat}, {idx: value})]
    copy_media(deck, img_dir, {"image8.jpg": "s03_logo.jpg"})
    extract_pictures(deck, img_dir, [(5, "image10.png", "s05_top500.png",
                                      ["burn-grow"], {})])
    chart_csv(deck, "chart1", "data/s03_power.csv", ["site", "power_mw"])

Geometry follows DrawingML: a picture's frame (off/ext, in EMU) is mapped
through every enclosing <p:grpSp> (off/ext vs. chOff/chExt, plus the group's
own rotation and flips); <a:srcRect> crops the bitmap *before* it is scaled
into the frame; flipH/flipV mirror it inside the frame; rot= turns the frame
clockwise about its centre.

Nothing here is part of the build: it needs the original .pptx, which is not
kept in the repository (see "Scripts that need the original .pptx" in
_README.md).
"""
import csv
import datetime
import math
import os
import re
import sys
import zipfile
from dataclasses import dataclass, field
from io import BytesIO
from xml.etree import ElementTree as ET

NS = {
    "a": "http://schemas.openxmlformats.org/drawingml/2006/main",
    "p": "http://schemas.openxmlformats.org/presentationml/2006/main",
    "r": "http://schemas.openxmlformats.org/officeDocument/2006/relationships",
}
R_EMBED = "{%s}embed" % NS["r"]

EMU_PER_IN = 914400.0


# --------------------------------------------------------------------------
# Reading the package
# --------------------------------------------------------------------------

@dataclass
class Shape:
    """One shape of a slide, in slide coordinates (EMU), groups flattened.

    kind is the element: "pic", "sp" or "cxnSp". For pictures, media is the
    package part of the bitmap ("ppt/media/image3.png") and crop the srcRect
    as fractions (l, t, r, b), or None. line is the outline colour as hex
    ("FF0000"), "none" for an explicit <a:noFill/>, or None if the shape does
    not say (theme default); line_w its width in EMU, or None."""
    kind: str
    name: str
    x: float
    y: float
    w: float
    h: float
    rot: float = 0.0          # degrees, clockwise
    fliph: bool = False
    flipv: bool = False
    prst: str = ""
    media: str = None
    crop: tuple = None
    line: str = None
    line_w: int = None
    has_text: bool = False
    slide: int = None
    el: ET.Element = field(default=None, repr=False)

    @property
    def media_name(self):
        return os.path.basename(self.media) if self.media else None

    def overlaps(self, o):
        """Do the (unrotated) frames of the two shapes intersect?"""
        return (o.x < self.x + self.w and o.x + o.w > self.x
                and o.y < self.y + self.h and o.y + o.h > self.y)


class Deck:
    """An open .pptx: its slides, their relationships, media and charts."""

    def __init__(self, path):
        self.path = path
        self.zip = zipfile.ZipFile(path)

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.zip.close()

    def read(self, part):
        return self.zip.read(part)

    def slide_numbers(self):
        ns = []
        for n in self.zip.namelist():
            m = re.fullmatch(r"ppt/slides/slide(\d+)\.xml", n)
            if m:
                ns.append(int(m.group(1)))
        return sorted(ns)

    def slide_xml(self, n):
        return self.read("ppt/slides/slide%d.xml" % n).decode("utf8")

    def rels(self, n):
        """{relationship id: target as written} of slide n
        (e.g. "../media/image3.png"; external targets are kept as they are)."""
        name = "ppt/slides/_rels/slide%d.xml.rels" % n
        if name not in self.zip.namelist():
            return {}
        root = ET.fromstring(self.read(name))
        return {e.get("Id"): e.get("Target") for e in root}

    def part(self, n, rid):
        """The package part a relationship of slide n points to."""
        target = self.rels(n)[rid]
        return os.path.normpath(os.path.join("ppt/slides", target)).replace("\\", "/")

    def media(self, name):
        """The bytes of ppt/media/<name>."""
        return self.read("ppt/media/" + os.path.basename(name))

    def image(self, name):
        """ppt/media/<name> as a PIL image (or a picture Shape's bitmap)."""
        from PIL import Image
        if isinstance(name, Shape):
            return Image.open(BytesIO(self.read(name.media)))
        return Image.open(BytesIO(self.media(name)))

    def shapes(self, n):
        """Every sp, pic and cxnSp of slide n, in document order."""
        root = ET.fromstring(self.read("ppt/slides/slide%d.xml" % n))
        rel = self.rels(n)
        out = []
        _collect(root.find("p:cSld/p:spTree", NS), IDENT, rel, out)
        for s in out:
            s.slide = n
        return out

    def pictures(self, n):
        return [s for s in self.shapes(n) if s.kind == "pic" and s.media]

    def picture(self, n, media):
        """The first picture on slide n that shows ppt/media/<media>."""
        for p in self.pictures(n):
            if p.media_name == media:
                return p
        raise KeyError("no picture of %s on slide %d" % (media, n))

    def charts(self, n):
        """The chart parts of slide n, in the order the slide references them."""
        x = self.slide_xml(n)
        return [self.part(n, rid) for rid in re.findall(r'<c:chart [^>]*r:id="([^"]+)"', x)]

    def chart(self, part):
        """chart_series() of a chart part: "chart3", "chart3.xml" or a full
        "ppt/charts/chart3.xml"."""
        if not part.startswith("ppt/"):
            part = "ppt/charts/" + part
        if not part.endswith(".xml"):
            part += ".xml"
        return chart_series(self.read(part).decode("utf8"))


def open_deck(doc):
    """The Deck named on the command line of a deck's extract script, or exit
    with the script's usage line: the last line of its docstring that
    mentions 'python '."""
    if len(sys.argv) < 2:
        usage = [l.strip() for l in doc.strip().splitlines() if "python " in l]
        raise SystemExit(usage[-1] if usage else doc)
    return Deck(sys.argv[1])


# --------------------------------------------------------------------------
# Geometry
# --------------------------------------------------------------------------

# A transform maps a group's child coordinates to slide coordinates:
#   X = ax + x * sx        W = w * sx
IDENT = (0.0, 0.0, 1.0, 1.0)


def chain(parent, child):
    ax, ay, sx, sy = parent
    bx, by, tx, ty = child
    return (ax + bx * sx, ay + by * sy, sx * tx, sy * ty)


def apply(t, x, y, w, h):
    ax, ay, sx, sy = t
    return (ax + x * sx, ay + y * sy, w * sx, h * sy)


def read_xfrm(x):
    """(x, y, cx, cy, rot in degrees, flipH, flipV) of an <a:xfrm>, or None."""
    if x is None:
        return None
    off = x.find("a:off", NS)
    ext = x.find("a:ext", NS)
    if off is None or ext is None:
        return None
    return (int(off.get("x")), int(off.get("y")),
            int(ext.get("cx")), int(ext.get("cy")),
            int(x.get("rot", "0")) / 60000.0,
            x.get("flipH") == "1", x.get("flipV") == "1")


def group_transform(grp):
    x = grp.find("p:grpSpPr/a:xfrm", NS)
    if x is None:
        return IDENT
    off = x.find("a:off", NS)
    ext = x.find("a:ext", NS)
    choff = x.find("a:chOff", NS)
    chext = x.find("a:chExt", NS)
    if None in (off, ext, choff, chext):
        return IDENT
    cx, cy = int(chext.get("cx")) or 1, int(chext.get("cy")) or 1
    sx = int(ext.get("cx")) / cx
    sy = int(ext.get("cy")) / cy
    ax = int(off.get("x")) - int(choff.get("x")) * sx
    ay = int(off.get("y")) - int(choff.get("y")) * sy
    return (ax, ay, sx, sy)


def turn(s, cx, cy, rot, fliph, flipv):
    """Apply a group's own flips and rotation, about the group's centre
    (cx, cy), to a shape that has already been mapped to slide coordinates."""
    mx, my = s.x + s.w / 2, s.y + s.h / 2
    if fliph:
        mx, s.fliph, s.rot = 2 * cx - mx, not s.fliph, -s.rot
    if flipv:
        my, s.flipv, s.rot = 2 * cy - my, not s.flipv, -s.rot
    if rot:
        a = math.radians(rot)
        dx, dy = mx - cx, my - cy
        mx = cx + dx * math.cos(a) - dy * math.sin(a)
        my = cy + dx * math.sin(a) + dy * math.cos(a)
        s.rot += rot
    s.rot %= 360.0
    s.x, s.y = mx - s.w / 2, my - s.h / 2


def crop_rect(pic):
    sr = pic.find("p:blipFill/a:srcRect", NS)
    if sr is None:
        return None
    def f(k):
        return int(sr.get(k, "0")) / 100000.0
    return f("l"), f("t"), f("r"), f("b")


def _line(sppr):
    ln = sppr.find("a:ln", NS) if sppr is not None else None
    if ln is None:
        return None, None
    w = int(ln.get("w")) if ln.get("w") else None
    if ln.find("a:noFill", NS) is not None:
        return "none", w
    c = ln.find("a:solidFill/a:srgbClr", NS)
    return (c.get("val") if c is not None else None), w


def _collect(node, t, rel, out):
    """Walk the shape tree, flattening groups into slide coordinates."""
    for child in node:
        tag = child.tag.rsplit("}", 1)[-1]
        if tag == "grpSp":
            inner = []
            _collect(child, chain(t, group_transform(child)), rel, inner)
            v = read_xfrm(child.find("p:grpSpPr/a:xfrm", NS))
            if v and (v[4] or v[5] or v[6]):
                gx, gy, gw, gh = apply(t, *v[:4])
                for s in inner:
                    turn(s, gx + gw / 2, gy + gh / 2, *v[4:])
            out.extend(inner)
            continue
        if tag not in ("sp", "pic", "cxnSp"):
            continue
        sppr = child.find("p:spPr", NS)
        v = read_xfrm(sppr.find("a:xfrm", NS) if sppr is not None else None)
        if not v:
            continue
        nv = child.find("*/p:cNvPr", NS)
        prst = sppr.find("a:prstGeom", NS)
        gx, gy, gw, gh = apply(t, v[0], v[1], v[2], v[3])
        s = Shape(kind=tag, name=nv.get("name", "") if nv is not None else "",
                  x=gx, y=gy, w=gw, h=gh, rot=v[4], fliph=v[5], flipv=v[6],
                  prst=prst.get("prst", "") if prst is not None else "",
                  el=child)
        s.line, s.line_w = _line(sppr)
        s.has_text = child.find("p:txBody//a:t", NS) is not None
        if tag == "pic":
            blip = child.find("p:blipFill/a:blip", NS)
            eid = blip.get(R_EMBED) if blip is not None else None
            if eid in rel:
                s.media = "ppt/" + rel[eid].replace("../", "")
                s.crop = crop_rect(child)
        out.append(s)


# --------------------------------------------------------------------------
# Bitmap operations
# --------------------------------------------------------------------------

def crop(im, frac, rounding=int):
    """Crop by srcRect fractions (l, t, r, b). PowerPoint crops continuously;
    rounding=int truncates every edge (what tools/pptx_compose.py has always
    done), rounding=round takes the nearest pixel."""
    if not frac:
        return im
    l, t, r, b = frac
    w, h = im.size
    if rounding is int:
        return im.crop((int(w * l), int(h * t), int(w * (1 - r)), int(h * (1 - b))))
    return im.crop((round(l * w), round(t * h), round(w - r * w), round(h - b * h)))


def flip(im, fliph, flipv):
    from PIL import Image
    if fliph:
        im = im.transpose(Image.FLIP_LEFT_RIGHT)
    if flipv:
        im = im.transpose(Image.FLIP_TOP_BOTTOM)
    return im


def rotate(im, rot):
    """Turn clockwise by rot degrees (PowerPoint's sense), growing the canvas.
    Multiples of 90 degrees are exact (PIL transposes those)."""
    from PIL import Image
    if not rot % 360:
        return im
    return im.rotate(-rot, resample=Image.BICUBIC, expand=True)


def trim(im):
    """Crop an RGBA image to its non-transparent part."""
    return im.crop(im.getchannel("A").getbbox())


def is_opaque(im):
    return im.getchannel("A").getextrema()[0] == 255


def drop_white_background(im):
    """Make the white *background* transparent, without punching holes in white
    parts of the drawing itself: flood-fill inwards from the border, so only
    white connected to the edge is removed. A picture whose border is not white
    (the barn's sky, a photograph) is left completely alone. The edge is hard,
    which suits clip art that is scaled down afterwards.
    """
    import numpy as np
    from collections import deque
    from PIL import Image

    a = np.asarray(im).copy()
    h, w = a.shape[:2]
    light = (a[..., 0] > 240) & (a[..., 1] > 240) & (a[..., 2] > 240)
    seen = np.zeros((h, w), bool)
    q = deque()
    for x in range(w):
        for y in (0, h - 1):
            if light[y, x] and not seen[y, x]:
                seen[y, x] = True
                q.append((y, x))
    for y in range(h):
        for x in (0, w - 1):
            if light[y, x] and not seen[y, x]:
                seen[y, x] = True
                q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and light[ny, nx] and not seen[ny, nx]:
                seen[ny, nx] = True
                q.append((ny, nx))
    a[..., 3][seen] = 0
    return Image.fromarray(a, "RGBA")


def fade_white_background(im, thresh=28, fringe=2):
    """Like drop_white_background, for a photo or clip art shown at full size:
    every near-white pixel connected to the border (PIL flood fill, seeded
    every 4th border pixel, tolerance `thresh`) becomes transparent, and the
    anti-aliased edge within `fringe` pixels of it fades out with its
    lightness, so no white halo is left."""
    import numpy as np
    from PIL import Image, ImageDraw, ImageFilter

    im = im.convert("RGBA")
    w, h = im.size
    probe = im.convert("RGB")
    marker = (255, 0, 255)
    seeds = [(x, y) for x in range(0, w, 4) for y in (0, h - 1)] + \
            [(x, y) for y in range(0, h, 4) for x in (0, w - 1)]
    for s in seeds:
        r, g, b = probe.getpixel(s)
        if min(r, g, b) >= 255 - thresh and probe.getpixel(s) != marker:
            ImageDraw.floodfill(probe, s, marker, thresh=thresh)
    bg = (np.asarray(probe) == marker).all(-1)
    near = np.asarray(Image.fromarray(bg.astype(np.uint8) * 255, "L")
                      .filter(ImageFilter.MaxFilter(2 * fringe + 1))) > 0
    a = np.asarray(im).copy()
    rgb = a[..., :3].astype(np.float64)
    lum = 0.299 * rgb[..., 0] + 0.587 * rgb[..., 1] + 0.114 * rgb[..., 2]
    alpha = np.clip(np.trunc((255 - lum) * 255 / 70), 0, 255).astype(np.uint8)
    edge = near & ~bg
    a[..., 3][edge] = np.minimum(a[..., 3], alpha)[edge]
    a[..., 3][bg] = 0
    return Image.fromarray(a, "RGBA")


def marks_on(pic, shapes):
    """The markup on top of a picture: outlined rectangles and lines without
    text whose frames overlap it."""
    return [s for s in shapes
            if s.kind in ("sp", "cxnSp") and s.prst in ("rect", "line")
            and s.line != "none" and not s.has_text and pic.overlaps(s)]


def burn(im, pic, marks, grow=False):
    """Draw PowerPoint line/rectangle shapes that sit on a picture into its
    bitmap, mapped from slide coordinates into the picture's pixels (one
    scale, the picture's width). With grow, the canvas is extended by
    whatever of the marks sticks out of the picture, plus the widest line;
    without, they are clipped to it. An outline without a colour of its own
    is drawn red."""
    from PIL import Image, ImageDraw
    im = im.convert("RGBA")
    s = im.size[0] / float(pic.w)            # pixels per EMU
    x0, y0 = pic.x, pic.y
    if grow:
        pad = max([m.line_w or 12700 for m in marks] + [0])
        x0 = min([pic.x] + [m.x for m in marks]) - pad
        y0 = min([pic.y] + [m.y for m in marks]) - pad
        x1 = max([pic.x + pic.w] + [m.x + m.w for m in marks]) + pad
        y1 = max([pic.y + pic.h] + [m.y + m.h for m in marks]) + pad
        canvas = Image.new("RGBA", (round((x1 - x0) * s), round((y1 - y0) * s)),
                           (0, 0, 0, 0))
        canvas.paste(im, (round((pic.x - x0) * s), round((pic.y - y0) * s)))
        im = canvas
    d = ImageDraw.Draw(im)
    for m in marks:
        box = [(m.x - x0) * s, (m.y - y0) * s,
               (m.x + m.w - x0) * s, (m.y + m.h - y0) * s]
        col = "#" + (m.line or "FF0000")
        lw = max(1, round((m.line_w or 12700) * s))
        if m.prst == "line":
            if m.fliph != m.flipv:           # the other diagonal of the frame
                box = [box[2], box[1], box[0], box[3]]
            d.line(box, fill=col, width=lw)
        else:
            d.rectangle(box, outline=col, width=lw)
    return im


# --------------------------------------------------------------------------
# Declarative extraction for the decks' extract_*.py
# --------------------------------------------------------------------------

def _white(im, pic, deck):
    im = im.convert("RGBA")
    # Clip art exported without transparency carries a white box that would
    # glare on a black slide. Only strip it when the image really is fully
    # opaque -- never touch something that already has an alpha channel.
    return drop_white_background(im) if is_opaque(im) else im


# picture operation -> function(image, picture Shape, Deck)
OPS = {
    "crop":       lambda im, p, d: crop(im, p.crop),
    "crop-round": lambda im, p, d: crop(im, p.crop, round),
    "flip":       lambda im, p, d: flip(im, p.fliph, p.flipv),
    "rotate":     lambda im, p, d: rotate(im, p.rot),
    "white":      _white,
    "fade-white": lambda im, p, d: fade_white_background(im),
    "burn":       lambda im, p, d: burn(im, p, marks_on(p, d.shapes(p.slide))),
    "burn-grow":  lambda im, p, d: burn(im, p, marks_on(p, d.shapes(p.slide)), True),
    "trim":       lambda im, p, d: trim(im.convert("RGBA")),
    "rgb":        lambda im, p, d: im.convert("RGB"),
    "rgba":       lambda im, p, d: im.convert("RGBA"),
}


def picture(deck, slide, media, ops=()):
    """ppt/media/<media> as the first picture of it on slide `slide` shows
    it, after `ops`, applied in order:

        crop        the slide's srcRect, edges truncated to whole pixels
        crop-round  the same, edges rounded to the nearest pixel
        flip        the slide's flipH/flipV
        rotate      the slide's rot= (clockwise; the canvas grows)
        white       drop_white_background, if the image is fully opaque
        fade-white  fade_white_background
        burn        burn() the outlined rectangles/lines lying on the picture
        burn-grow   the same, extending the canvas by what sticks out
        trim        crop to the non-transparent part
        rgb, rgba   convert
    """
    pic = deck.picture(slide, media)
    im = deck.image(pic)
    for op in ops:
        im = OPS[op](im, pic, deck)
    return im


def extract_pictures(deck, out_dir, pictures):
    """Write each (slide, media, output name, ops, save options) of
    `pictures` to out_dir: the picture after its ops, saved by PIL with the
    given options (format from the name)."""
    os.makedirs(out_dir, exist_ok=True)
    for slide, media, name, ops, kw in pictures:
        save(picture(deck, slide, media, ops), os.path.join(out_dir, name), **kw)


def copy_media(deck, out_dir, names):
    """Copy media byte for byte: names maps a file in ppt/media/ to its name
    in out_dir (videos included; a .m4v that is an MP4 can become .mp4)."""
    os.makedirs(out_dir, exist_ok=True)
    for src, dst in names.items():
        path = os.path.join(out_dir, dst)
        with open(path, "wb") as fh:
            fh.write(deck.media(src))
        _wrote(path)


def save(im, path, **kw):
    im.save(path, **kw)
    _wrote(path, "%dx%d" % im.size)


def _wrote(path, what=""):
    print("wrote %s/%-30s %s (%d KB)" % (
        os.path.basename(os.path.dirname(path)), os.path.basename(path), what,
        os.path.getsize(path) // 1024))


# --------------------------------------------------------------------------
# Charts
# --------------------------------------------------------------------------

def chart_series(x):
    """[(name, categories-or-x, values-or-y)] from a chart part's cached data.
    Categories and values are {point index: string}; gaps are left out."""
    out = []
    for s in re.findall(r"<c:ser>.*?</c:ser>", x, re.S):
        name = re.search(r"<c:tx>.*?<c:v>(.*?)</c:v>", s, re.S)
        name = name.group(1) if name else "series%d" % (len(out) + 1)
        cats = re.search(r"<c:(?:cat|xVal)>(.*?)</c:(?:cat|xVal)>", s, re.S)
        vals = re.search(r"<c:(?:val|yVal)>(.*?)</c:(?:val|yVal)>", s, re.S)

        def points(blob):
            # cached points carry an index; gaps (empty cells) are left out
            pts = re.findall(r'<c:pt idx="(\d+)"[^>]*>\s*<c:v>([^<]*)</c:v>', blob or "")
            return {int(i): v for i, v in pts}
        out.append((name, points(cats.group(1) if cats else ""),
                    points(vals.group(1) if vals else "")))
    return out


def excel_date(serial):
    """A date axis value: Excel's day serial (45597 = 2024-11-01)."""
    return datetime.date(1899, 12, 30) + datetime.timedelta(days=int(float(serial)))


def num(v):
    """A cached value as a short decimal (up to 10 significant digits)."""
    return "%.10g" % float(v)


def chart_rows(series, cat=None, val=num, sort=False):
    """One row per category of the first series, one column per series, for
    charts whose series share their categories. cat converts a category,
    val a value (a function, or a %-format applied to the float)."""
    if isinstance(val, str):
        fmt = val
        val = lambda v: fmt % float(v)
    cats = series[0][1]
    rows = [[cat(cats[i]) if cat else cats[i]] + [val(s[2][i]) for s in series]
            for i in sorted(cats)]
    if sort:
        rows.sort(key=lambda r: r[0])
    return rows


def chart_csv(deck, part, path, header, **kw):
    """Write chart_rows() of one chart part to a CSV. header is the full
    header row, or just the name of the category column, followed by the
    series names."""
    series = deck.chart(part)
    if isinstance(header, str):
        header = [header] + [s[0] for s in series]
    write_csv(path, header, chart_rows(series, **kw))


def write_csv(path, header, rows):
    os.makedirs(os.path.dirname(path) or ".", exist_ok=True)
    with open(path, "w", newline="", encoding="utf8") as fh:
        w = csv.writer(fh)
        w.writerow(header)
        w.writerows(rows)
    print("wrote %s/%-28s %d rows" % (os.path.basename(os.path.dirname(path)),
                                      os.path.basename(path), len(rows)))
