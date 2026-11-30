"""Create the website's photo crops from the original team photos.

The originals (2000x1125 JPGs, numbered 1-6) are kept OUTSIDE this repo, e.g. D:/VOYAGE/PBS/photos.
Usage:  python tools/make_photos.py D:/VOYAGE/PBS/photos
Writes WebP crops (and one JPG for social sharing) into assets/images/team/.

Photo guide
  1  four team members at a laptop        4  three at a laptop, one pointing
  2  the illuminated PBS sign              5  three seated + one standing
  3  the full team of nine                 6  four team members (closer shot)
"""
import os
import sys

from PIL import Image, ImageEnhance, ImageStat

src = sys.argv[1]
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "images", "team")
os.makedirs(out, exist_ok=True)


# One grade for every photo, so they match each other and the site's green and gold:
# shadows lean towards the brand green, highlights lean warm, whites are softened so they sit on dark backgrounds.
CURVES = {  # (input, output) points per channel
    "r": [(0, 3), (64, 59), (128, 129), (192, 194), (255, 245)],
    "g": [(0, 11), (64, 66), (128, 129), (192, 190), (255, 240)],
    "b": [(0, 9), (64, 62), (128, 123), (192, 180), (255, 228)],
}
WALL_BOX, WALL_TARGET = (900, 20, 1100, 90), (207, 207, 205)   # a patch of plain wall in the team photos


def lut(points, gain=1.0):
    table = []
    for v in range(256):
        x = min(255.0, v * gain)
        for (x0, y0), (x1, y1) in zip(points, points[1:]):
            if x <= x1:
                table.append(round(y0 + (y1 - y0) * (x - x0) / (x1 - x0)))
                break
    return table


def grade(im, gains=(1.0, 1.0, 1.0), strength=1.0):
    table = []
    for channel, gain in zip("rgb", gains):
        table += lut(CURVES[channel], gain)
    out = ImageEnhance.Color(im.point(table)).enhance(0.96)
    return Image.blend(im, out, strength)


def load(n):
    im = Image.open(os.path.join(src, f"{n}.jpg")).convert("RGB")
    gains = (1.0, 1.0, 1.0)
    if n != 2:   # team photos share a white wall: use it to even out exposure and white balance between them
        wall = ImageStat.Stat(im.crop(WALL_BOX)).mean
        gains = tuple(t / w for t, w in zip(WALL_TARGET, wall))
    return grade(im, gains)


def save(im, name, size, quality=78, fmt="WEBP"):
    im = im.resize(size, Image.LANCZOS)
    path = os.path.join(out, name)
    if fmt == "WEBP":
        im.save(path, "WEBP", quality=quality, method=6)
    else:
        im.save(path, "JPEG", quality=quality, optimize=True, progressive=True)
    print(f"{name:22s} {size[0]}x{size[1]}  {os.path.getsize(path) // 1024} KB")


def crop(im, box):
    return im.crop(box)


# Home hero slider: one slide per photo. Desktop = full 16:9 frame; phones = a 3:2 crop that keeps everyone in view
for n in (6, 4, 5, 3, 1):
    save(load(n), f"hero-{n}.webp", (1920, 1080), 76)
    box = (100, 0, 1788, 1125) if n == 4 else (156, 0, 1844, 1125)
    save(crop(load(n), box), f"hero-m-{n}.webp", (1200, 800), 76)

# "Why Panambara" slideshow: 4:5 portrait crops, (photo, left edge)
for key, n, x in (("4", 4, 460), ("1", 1, 420), ("6b", 6, 1090)):
    save(crop(load(n), (x, 0, x + 900, 1125)), f"why-{key}.webp", (800, 1000), 78)

# About page: the sign (photo 2, cropped to the sign only, which also leaves the framed certificates
# on either side out of the picture). The team slideshows reuse the hero-{n} files.
save(crop(load(2), (270, 175, 1790, 960)), "sign.webp", (1400, 723), 80)

# Page-header photo cards (16:10)
cards = {
    "card-1.webp": (1, (140, 0, 1940, 1125)),
    "card-3.webp": (3, (100, 0, 1900, 1125)),
    "card-4.webp": (4, (0, 0, 1800, 1125)),
    "card-5.webp": (5, (100, 0, 1900, 1125)),
    "card-6.webp": (6, (130, 0, 1930, 1125)),
}
for name, (n, box) in cards.items():
    save(crop(load(n), box), name, (1200, 750), 78)

# Social share image (1200x630) from photo 6
save(crop(load(6), (0, 40, 2000, 1090)), "og-share.jpg", (1200, 630), 84, fmt="JPEG")

# CEO portrait (4:5, keeping the head and hands), if the original is in the photos folder
if os.path.exists(os.path.join(src, "ceo.jpg")):
    im = grade(Image.open(os.path.join(src, "ceo.jpg")).convert("RGB"), strength=0.6)   # gentler, to keep skin natural
    save(im.crop((0, 0, im.width, round(im.width * 1.25))), "ceo.webp", (800, 1000), 82)
