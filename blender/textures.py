"""Turn Radianto's own artwork into textures for the 3D models. Run: python blender/textures.py"""
import math
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageOps

ROOT = Path(__file__).resolve().parent.parent
IMG, SRC, OUT = ROOT / "public/img", ROOT / "blender/source", ROOT / "blender/tex"
OUT.mkdir(exist_ok=True)


def enlarge(im, k):
    size = (round(im.width * k), round(im.height * k))
    return im.resize(size, Image.Resampling.LANCZOS).filter(ImageFilter.UnsharpMask(k, 90, 2))


# Glow Juice carton: the whole print-ready dieline is one texture. The window panes become see-through.
faw = Image.open(SRC / "glow-faw.webp").convert("RGB")
KEY = (0, 255, 255)
keyed = faw.copy()
for x, y in ((930, 430), (965, 400), (1030, 400), (1070, 430), (940, 570), (1060, 570), (940, 760), (1060, 760)):
    ImageDraw.floodfill(keyed, (x, y), KEY, thresh=70)
panes = ImageChops.difference(keyed, Image.new("RGB", faw.size, KEY)).convert("L").point(lambda v: 255 if v == 0 else 0)
outside = faw.copy()
for x, y in ((100, 30), (700, 30), (1230, 100), (100, 1250), (700, 1250), (1230, 1250), (237, 230), (588, 230)):
    if max(faw.getpixel((x, y))) < 40:
        ImageDraw.floodfill(outside, (x, y), KEY, thresh=60)
outside = ImageChops.difference(outside, Image.new("RGB", faw.size, KEY)).convert("L").point(lambda v: 255 if v == 0 else 0)
art = faw.copy()
art.paste("#ee6aa8", mask=outside.filter(ImageFilter.MaxFilter(5)))  # bleed, so no black edge shows on a fold
art.paste("#fbdf83", mask=panes.filter(ImageFilter.MaxFilter(5)))
art = enlarge(art, 2)
art.putalpha(ImageChops.invert(panes.filter(ImageFilter.MaxFilter(3)).resize(art.size, Image.Resampling.LANCZOS)))
art.save(OUT / "box_faw.png")
board = Image.new("RGBA", art.size, "#fbeee6")  # unprinted side, with the same window
board.putalpha(art.getchannel("A"))
board.save(OUT / "box_inside.png")


def sticker(area, k, mask):
    """Crop from the dieline, keeping only what the mask covers."""
    im = enlarge(faw.crop(area), k)
    im.putalpha(mask.resize(im.size, Image.Resampling.LANCZOS))
    return im


def inside_outline(area):
    """Everything within the white outline of the logo."""
    white = faw.crop(area).point(lambda v: 255 if v > 222 else 0).split()
    line = ImageChops.multiply(ImageChops.multiply(white[0], white[1]), white[2]).filter(ImageFilter.MaxFilter(3))
    line = ImageOps.expand(line, 2, 0)
    ImageDraw.floodfill(line, (0, 0), 128)
    return line.point(lambda v: 0 if v == 128 else 255).crop((2, 2, line.width - 2, line.height - 2)).filter(ImageFilter.MinFilter(3))


def ramp(size, top, bottom):
    g = Image.linear_gradient("L").resize(size)
    return Image.composite(Image.new("RGB", size, bottom), Image.new("RGB", size, top), g)


LOGO = (888, 876, 1110, 1031)
logo = sticker(LOGO, 4, inside_outline(LOGO))
# Mask sachet behind the window.
sachet = ramp((700, 1400), "#f9a9cb", "#f7c9b0")
sachet.paste(logo.resize((600, 419)), (50, 90), logo.resize((600, 419)))
shape = Image.new("L", (84, 114))
d = ImageDraw.Draw(shape)
d.polygon(((3, 55), (17, 34), (68, 34), (81, 55), (42, 112)), fill=255)
d.ellipse((10, 4, 43, 38), fill=255)
d.ellipse((41, 4, 74, 38), fill=255)
gem = sticker((372, 590, 456, 704), 4, shape)
sachet.paste(gem, (350 - gem.width // 2, 580), gem)
sachet.save(OUT / "sachet.jpg", quality=90)


# PR box, redrawn from its dieline (public/img/pr-hardbox-b.webp).
def flower(d, x, y, r):
    for i in range(5):
        a = i * math.tau / 5 - math.pi / 2
        px, py = x + math.cos(a) * r * .62, y + math.sin(a) * r * .62
        d.ellipse((px - r * .45, py - r * .45, px + r * .45, py + r * .45), fill="#fff")
    d.ellipse((x - r * .4, y - r * .4, x + r * .4, y + r * .4), fill="#fff")


body = ramp((1400, 1480), "#d765a8", "#f9cfcb")
d = ImageDraw.Draw(body)
for x, y, r in ((120, 640, 50), (300, 800, 38), (90, 960, 34), (210, 1330, 44), (640, 880, 46), (760, 1080, 30), (1130, 720, 40), (1290, 900, 52),
                (1010, 860, 28), (1250, 1330, 36), (720, 1380, 40), (520, 740, 26), (1320, 560, 30), (60, 1200, 26)):
    flower(d, x, y, r)
body.save(OUT / "bag_body.jpg", quality=90)
flap = ramp((1400, 800), "#e8437f", "#5a45a0")
d = ImageDraw.Draw(flap)
for x, y, r in ((180, 300, 46), (1220, 300, 46), (330, 520, 32), (1070, 520, 32)):
    d.polygon([(x + math.cos(i * math.pi / 4) * (r if i % 2 == 0 else r * .28), y + math.sin(i * math.pi / 4) * (r if i % 2 == 0 else r * .28)) for i in range(8)], fill="#fbdf83")
big = logo.resize((560, 391))
flap.paste(big, (420, 130), big)
flap.save(OUT / "bag_flap.jpg", quality=90)

# Climate Change? cover, from the print PDF: back, spine and front on one sheet.
cover = Image.open(SRC / "climate-cover.jpg")
w, h = cover.size
fold = round(w * .5165)
spine = round(w * .038)
cover.crop((0, 0, fold - spine, h)).save(OUT / "book_back.jpg", quality=90)
cover.crop((fold - spine, 0, fold, h)).save(OUT / "book_spine.jpg", quality=90)
cover.crop((fold, 0, w, h)).save(OUT / "book_front.jpg", quality=90)

for i in (176, 177, 183):  # only small versions exist
    im = Image.open(IMG / f"{i}.webp").convert("RGBA")
    bg = Image.new("RGB", im.size, "#fffdf8")
    bg.paste(im, mask=im.getchannel("A"))
    enlarge(bg, 2.5).save(OUT / f"{i}.jpg", quality=90)

# Entrance gate: logo and signs straight from the concept drawing. Boxes match the outlines in build.py.
gate = Image.open(IMG / "gate-concept.webp").convert("RGB")
for name, area in (("gate_logo", (428, 148, 842, 322)), ("gate_departures", (225, 586, 388, 623)),
                   ("gate_checkin", (226, 697, 418, 799)), ("gate_free", (938, 705, 1091, 801))):
    enlarge(gate.crop(area), 2).save(OUT / f"{name}.jpg", quality=92)
Image.open(IMG / "172.webp").convert("RGB").save(OUT / "monitor.jpg", quality=90)

# Computer desk: his own page layouts on the screen, and the light the LED strip throws on the case (render 178).
screen = Image.new("RGB", (1280, 720), "#e9ebf0")
d = ImageDraw.Draw(screen)
d.rectangle((0, 0, 1280, 44), fill="#30343d")
d.rectangle((0, 672, 1280, 720), fill="#1c1f26")
for i, c in enumerate(("#4aa3ff", "#f2b84b", "#ec4d8b", "#7fd36b")):
    d.rounded_rectangle((548 + i * 48, 682, 576 + i * 48, 710), 6, fill=c)
x = 150
for n in ("175", "176", "177"):
    page = Image.open(IMG / f"{n}.webp").convert("RGB")
    page = page.resize((round(page.width * 560 / page.height), 560), Image.LANCZOS)
    d.rectangle((x + 6, 84, x + page.width + 6, 650), fill="#c3c7d0")
    screen.paste(page, (x, 78))
    x += page.width + 34
screen.save(OUT / "desk_screen.jpg", quality=90)
glow = Image.new("RGB", (310, 675), "#25272c")
light = Image.new("RGB", glow.size)
d = ImageDraw.Draw(light)
d.line((47, 47, 177, 392), fill="#ff3fe0", width=46)
d.line((177, 392, 124, 660), fill="#35ff3a", width=46)
light = light.filter(ImageFilter.GaussianBlur(38))
ImageChops.add(glow, light).save(OUT / "desk_glow.jpg", quality=90)
