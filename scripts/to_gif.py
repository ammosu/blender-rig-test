"""Turn a video into a looping GIF.  python to_gif.py in.mp4 out.gif [--width 640] [--fps 12] [--colors 128]"""
import argparse

import av
from PIL import Image

p = argparse.ArgumentParser()
p.add_argument("src"); p.add_argument("dst")
p.add_argument("--width", type=int, default=640)
p.add_argument("--fps", type=int, default=12)
p.add_argument("--colors", type=int, default=128)
a = p.parse_args()

c = av.open(a.src)
s = c.streams.video[0]
step = max(1, round(float(s.average_rate) / a.fps))
frames = []
for i, f in enumerate(c.decode(s)):
    if i % step:
        continue
    im = f.to_image()
    im = im.resize((a.width, round(a.width * im.height / im.width)), Image.LANCZOS)
    frames.append(im)
pal = frames[len(frames) // 2].quantize(a.colors, method=Image.MEDIANCUT)  # one shared palette, no flicker
out = [im.quantize(palette=pal, dither=Image.Dither.NONE) for im in frames]
ms = round(1000 * step / float(s.average_rate) / 10) * 10
out[0].save(a.dst, save_all=True, append_images=out[1:], duration=ms, loop=0, optimize=False, disposal=1)
print("wrote", a.dst, len(out), "frames", ms, "ms/frame", out[0].size)
