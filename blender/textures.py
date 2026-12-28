"""Rectify Radianto's own artwork into flat textures for the 3D models. Run: python blender/textures.py"""
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
IMG, OUT = ROOT / "public/img", ROOT / "blender/tex"
OUT.mkdir(exist_ok=True)


def quad(src, tl, tr, br, bl, size, name):
    im = Image.open(IMG / src).convert("RGB")
    im.transform(size, Image.Transform.QUAD, (*tl, *bl, *br, *tr), Image.Resampling.BICUBIC).save(OUT / name, quality=90)


quad("29.webp", (786, 72), (1076, 122), (922, 766), (644, 690), (470, 1024), "box_front.jpg")
quad("29.webp", (1081, 124), (1104, 163), (964, 750), (928, 764), (215, 1024), "box_side.jpg")
quad("160.webp", (372, 453), (498, 482), (499, 773), (369, 787), (512, 724), "page_left.jpg")
quad("160.webp", (503, 482), (688, 474), (689, 777), (503, 774), (512, 724), "page_right.jpg")

cover = Image.open(IMG / "162.webp").convert("RGB")
w, h = cover.size
cover.crop((0, 0, 341, h)).save(OUT / "book_back.jpg", quality=92)
cover.crop((342, 0, w, h)).save(OUT / "book_front.jpg", quality=92)
for i in (176, 177, 183):
    im = Image.open(IMG / f"{i}.webp").convert("RGBA")
    bg = Image.new("RGB", im.size, "#fffdf8")
    bg.paste(im, mask=im.getchannel("A"))
    bg.save(OUT / f"{i}.jpg", quality=90)

# Entrance gate: logo and signs straight from the concept drawing. Boxes match the outlines in build.py.
gate = Image.open(IMG / "gate-concept.webp").convert("RGB")
for name, area in (("gate_logo", (428, 148, 842, 322)), ("gate_departures", (225, 586, 388, 623)),
                   ("gate_checkin", (226, 697, 418, 799)), ("gate_free", (938, 705, 1091, 801))):
    gate.crop(area).save(OUT / f"{name}.jpg", quality=92)
Image.open(IMG / "172.webp").convert("RGB").resize((1200, 675), Image.Resampling.LANCZOS).save(OUT / "monitor.jpg", quality=88)
