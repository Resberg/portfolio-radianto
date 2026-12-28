"""Rectify Radianto's own artwork into flat textures for the 3D models. Run: python blender/textures.py"""
from pathlib import Path
from PIL import Image, ImageDraw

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

# Unbranded bottle label: the real product label is a third-party brand.
lab = Image.new("RGB", (1024, 512), "#f4f1dc")
d = ImageDraw.Draw(lab)
d.rectangle((0, 0, 1024, 60), fill="#2f6b2a")
d.rectangle((0, 452, 1024, 512), fill="#2f6b2a")
for cx in (256, 768):
    d.ellipse((cx - 120, 136, cx + 120, 376), fill="#8fc84a")
    d.ellipse((cx - 90, 166, cx + 90, 346), fill="#e9f3b4")
    d.ellipse((cx - 34, 216, cx + 34, 296), fill="#8fc84a")
lab.save(OUT / "label.jpg", quality=90)
