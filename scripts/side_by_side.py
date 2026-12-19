"""Side-by-side (or stacked) comparison video: reference clip vs generated clip.

  python side_by_side.py ref.mp4 gen.mp4 out.mp4 [--stack] [--height 864] [--labels "Blender rig" "MiniMax H3"]
"""
import argparse, av
from fractions import Fraction
from PIL import Image, ImageDraw, ImageFont

p = argparse.ArgumentParser()
p.add_argument("ref"); p.add_argument("gen"); p.add_argument("out")
p.add_argument("--stack", action="store_true", help="top/bottom instead of left/right")
p.add_argument("--height", type=int, default=864, help="height of each panel")
p.add_argument("--labels", nargs=2, default=["Blender rig (reference)", "Generated"])
a = p.parse_args()


def frames(path):
    c = av.open(path)
    out = [f.to_image() for f in c.decode(c.streams.video[0])]
    c.close()
    return out


ref, gen = frames(a.ref), frames(a.gen)
n = min(len(ref), len(gen))
H = a.height
W = round(H * gen[0].width / gen[0].height / 2) * 2
size = (W, H * 2) if a.stack else (W * 2, H)
try:
    font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", max(16, H // 36))
except OSError:
    font = ImageFont.load_default()

oc = av.open(a.out, "w")
st = oc.add_stream("libx264", rate=24)
st.width, st.height = size
st.pix_fmt = "yuv420p"
st.options = {"crf": "16", "preset": "slow"}
for i in range(n):
    canvas = Image.new("RGB", size)
    panels = [ref[i].convert("RGB").resize((W, H), Image.LANCZOS), gen[i].convert("RGB").resize((W, H), Image.LANCZOS)]
    for k, im in enumerate(panels):
        pos = (0, k * H) if a.stack else (k * W, 0)
        canvas.paste(im, pos)
        d = ImageDraw.Draw(canvas)
        x, y = pos[0] + 14, pos[1] + 12
        d.text((x + 1, y + 1), a.labels[k], font=font, fill=(0, 0, 0))
        d.text((x, y), a.labels[k], font=font, fill=(255, 255, 255))
    vf = av.VideoFrame.from_image(canvas)
    vf.pts = i
    vf.time_base = Fraction(1, 24)
    for pkt in st.encode(vf):
        oc.mux(pkt)
for pkt in st.encode():
    oc.mux(pkt)
oc.close()
print("wrote", a.out, size, n, "frames")
