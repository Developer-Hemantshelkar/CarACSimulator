import glob, sys
from PIL import Image, ImageChops, ImageStat
ref = Image.open(sys.argv[1]).convert("RGB").crop((92, 36, 1019, 592)).resize((800, 480))
app = Image.open(sorted(glob.glob("shot*.png"))[-1]).convert("RGB")
print("Screenshot size:", app.size)
app = app.resize((800, 480))
diff = ImageChops.difference(ref, app)
print("Mean channel difference (0-255):", round(sum(ImageStat.Stat(diff).mean)/3, 2))
Image.blend(ref, app, .5).save("overlay.png")
diff.save("difference.png")
w = Image.new("RGB", (800, 960)); w.paste(ref, (0, 0)); w.paste(app, (0, 480)); w.save("side_by_side.png")
