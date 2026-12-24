"""Compare an app screenshot (shot*.png) against a portrait 480x800 reference frame."""

import glob
import sys
from PIL import Image, ImageChops, ImageStat

if len(sys.argv) < 2:
    raise SystemExit("Usage: python compare.py <reference_image.png>")

ref = Image.open(sys.argv[1]).convert("RGB").resize((480, 800))
app = Image.open(sorted(glob.glob("shot*.png"))[-1]).convert("RGB").resize((480, 800))

diff = ImageChops.difference(ref, app)
mean_diff = sum(ImageStat.Stat(diff).mean) / 3.0
print("Screenshot size:", app.size)
print("Mean channel difference (0-255):", round(mean_diff, 2))

Image.blend(ref, app, 0.5).save("overlay.png")
diff.save("difference.png")
side = Image.new("RGB", (960, 800))
side.paste(ref, (0, 0))
side.paste(app, (480, 0))
side.save("side_by_side.png")
