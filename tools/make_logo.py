"""Create the site logo and favicon files from the two official artwork files (JPG on white).

The originals are kept OUTSIDE this repo.
Usage:  python tools/make_logo.py <folder-with-pbs-logo.jpg-and-pbs-icon.jpg>

  pbs-logo.jpg  the bars + "PBS" logo         -> header, footer, search data, link preview image
  pbs-icon.jpg  the three-bar mark only       -> favicon, app icons, CEO card
"""
import os
import sys

from PIL import Image

src = sys.argv[1]
root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
img_dir = os.path.join(root, "assets", "images")


def transparent(path):
    """Remove the white background, un-mixing edge pixels so there is no white fringe, and crop to the artwork."""
    im = Image.open(path).convert("RGB")
    grey = Image.new("L", im.size)
    px, gp = im.load(), grey.load()
    w, h = im.size
    out = Image.new("RGBA", im.size)
    op = out.load()
    for y in range(h):
        for x in range(w):
            r, g, b = px[x, y]
            d = max(255 - r, 255 - g, 255 - b)
            a = min(1.0, max(0.0, (d - 8) / 142.0))
            if a <= 0:
                continue
            fix = lambda c: max(0, min(255, round((c - (1 - a) * 255) / a)))
            op[x, y] = (fix(r), fix(g), fix(b), round(a * 255))
            if a > 0.2:
                gp[x, y] = 255
    return out.crop(grey.getbbox())


def resize(im, size):
    return im.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")


def square(mark, size, pad=0.06, background=None):
    """Centre the mark in a square canvas."""
    inner = round(size * (1 - 2 * pad))
    scale = inner / max(mark.size)
    m = resize(mark, (max(1, round(mark.width * scale)), max(1, round(mark.height * scale))))
    canvas = Image.new("RGBA", (size, size), background or (0, 0, 0, 0))
    canvas.alpha_composite(m, ((size - m.width) // 2, (size - m.height) // 2))
    return canvas


logo = transparent(os.path.join(src, "pbs-logo.jpg"))
mark = transparent(os.path.join(src, "pbs-icon.jpg"))

# header / footer logo (transparent, shown on a white plate because the letters are dark green)
h = 160
header = resize(logo, (round(logo.width * h / logo.height), h))
header.save(os.path.join(img_dir, "logo.webp"), "WEBP", quality=92, method=6)

# logo on white for search engines / structured data
flat = Image.new("RGBA", (header.width + 48, header.height + 48), (255, 255, 255, 255))
flat.alpha_composite(header, (24, 24))
flat.convert("RGB").save(os.path.join(img_dir, "logo.png"), optimize=True)

# link preview image (what WhatsApp, Facebook, LinkedIn etc. show when the website address is shared).
# The logo stays inside the middle square, because some apps crop the preview to a square.
card = Image.new("RGBA", (1200, 630), (255, 255, 255, 255))
w = 570
big = resize(logo, (w, round(logo.height * w / logo.width)))
card.alpha_composite(big, ((1200 - big.width) // 2, (630 - big.height) // 2))
card.convert("RGB").save(os.path.join(img_dir, "og-logo.jpg"), quality=92, optimize=True)

# the bars mark
mh = 360
resize(mark, (round(mark.width * mh / mark.height), mh)).save(os.path.join(img_dir, "logo-mark.webp"), "WEBP", quality=92, method=6)

# favicons and app icons
for size in (32, 192, 512):
    square(mark, size, pad=0.02 if size == 32 else 0.08).save(os.path.join(img_dir, f"favicon-{size}.png"), optimize=True)
square(mark, 180, pad=0.14, background=(255, 255, 255, 255)).convert("RGB").save(os.path.join(img_dir, "apple-touch-icon.png"), optimize=True)
square(mark, 256, pad=0.02).save(os.path.join(root, "favicon.ico"), sizes=[(16, 16), (32, 32), (48, 48)])

print("logo", header.size, "| source logo", logo.size, "| source mark", mark.size)
