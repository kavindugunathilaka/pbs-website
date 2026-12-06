"""Create the website's photo crops from the original team photos.

The originals are kept OUTSIDE this repo, e.g. D:/VOYAGE/PBS/photos.
Usage:  python tools/make_photos.py D:/VOYAGE/PBS/photos
Writes WebP crops (and one JPG for search data) into assets/images/team/.

Photo guide (16:9 originals with the green studio background)
  32  four team members, closer shot          34  the full team of nine
  33  four team members, wider shot           35  three at a laptop, one pointing
  2   the illuminated PBS sign                ceo  the CEO's portrait
"""
import os
import sys

from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageOps

src = sys.argv[1]
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "images", "team")
os.makedirs(out, exist_ok=True)


# A light grade for the sign and the CEO portrait, towards the site's green and gold:
# shadows lean towards the brand green, highlights lean warm, whites are softened so they sit on dark backgrounds.
CURVES = {  # (input, output) points per channel
    "r": [(0, 3), (64, 59), (128, 129), (192, 194), (255, 245)],
    "g": [(0, 11), (64, 66), (128, 129), (192, 190), (255, 240)],
    "b": [(0, 9), (64, 62), (128, 123), (192, 180), (255, 228)],
}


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
    return Image.open(os.path.join(src, f"{n}.png")).convert("RGB")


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


def breathe(im, top=0.09):
    """Add a little more of the photo's own background above and beside it, so the website can fade the edges
    into the page without fading anyone's head. The added strips are mirrored and softened; the photo itself is unchanged."""
    w, h = im.size
    t = round(h * top)
    s = round((w * (h + t) / h - w) / 2)                         # keeps the same shape
    wide = Image.new("RGB", (w + 2 * s, h + t))
    mid = Image.new("RGB", (w, h + t))
    mid.paste(ImageOps.flip(im.crop((0, 0, w, t))), (0, 0))
    mid.paste(im, (0, t))
    wide.paste(mid, (s, 0))
    wide.paste(ImageOps.mirror(mid.crop((0, 0, s, h + t))), (0, 0))
    wide.paste(ImageOps.mirror(mid.crop((w - s, 0, w, h + t))), (w + s, 0))
    soft = wide.filter(ImageFilter.GaussianBlur(14))
    keep = Image.new("L", (w, h), 0)                             # the original, feathered into the softened strips
    ImageDraw.Draw(keep).rectangle([24, 24, w - 25, h], fill=255)
    keep = keep.filter(ImageFilter.GaussianBlur(10))
    ImageDraw.Draw(keep).rectangle([40, 40, w - 41, h], fill=255)
    soft.paste(im, (s, t), keep)
    return soft


# The new team photos already have the green background, so they are used as they are (no colour grade).
# Left edge of each crop, chosen so nobody is cut off: (3:2 for phones, 16:10 for page headers)
PHOTOS = {32: (140, 80), 33: (90, 40), 34: (130, 75), 35: (220, 100)}
for n, (x_phone, x_card) in PHOTOS.items():
    im = load(n)                                                                      # 1672 x 941
    save(breathe(im), f"hero-{n}.webp", (1672, 941), 82)
    save(breathe(im.crop((x_phone, 0, x_phone + 1412, 941))), f"hero-m-{n}.webp", (1200, 800), 82)
    save(im.crop((x_card, 0, x_card + 1506, 941)), f"card-{n}.webp", (1200, 750), 80)

# "Why Panambara" slideshow: square crops on the three seated faces, (photo, left edge)
for n, x in ((35, 290), (32, 270), (33, 290)):
    save(load(n).crop((x, 0, x + 941, 941)), f"why-{n}.webp", (900, 900), 82)

# About page: the sign (cropped to the sign only, which leaves the framed certificates out of the picture)
sign = grade(Image.open(os.path.join(src, "2.jpg")).convert("RGB"))
save(sign.crop((270, 175, 1790, 960)), "sign.webp", (1400, 723), 80)

# 1200x630 team picture used in search data
save(load(34).crop((0, 30, 1672, 908)), "og-share.jpg", (1200, 630), 86, fmt="JPEG")

# CEO portrait (4:5, keeping the head and hands), if the original is in the photos folder
if os.path.exists(os.path.join(src, "ceo.jpg")):
    im = grade(Image.open(os.path.join(src, "ceo.jpg")).convert("RGB"), strength=0.6)   # gentler, to keep skin natural
    save(im.crop((0, 0, im.width, round(im.width * 1.25))), "ceo.webp", (800, 1000), 82)
