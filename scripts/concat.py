"""Concatenate videos of the same size into one 24 fps H.264 file.

    python concat.py a.mp4 b.mp4 ... out.mp4
"""
import sys
from fractions import Fraction

import av

FPS = 24
out = av.open(sys.argv[-1], "w")
st = None
n = 0
for p in sys.argv[1:-1]:
    c = av.open(p)
    for f in c.decode(video=0):
        if st is None:
            st = out.add_stream("libx264", rate=FPS)
            st.width, st.height = f.width, f.height
            st.pix_fmt = "yuv420p"
            st.options = {"crf": "16"}
            st.codec_context.time_base = Fraction(1, FPS)
        f = f.reformat(format="yuv420p")
        f.pts = n  # explicit timestamps: without them the file plays back in a fraction of a second
        f.time_base = Fraction(1, FPS)
        n += 1
        for pk in st.encode(f):
            out.mux(pk)
    c.close()
for pk in st.encode():
    out.mux(pk)
out.close()
print("wrote", sys.argv[-1], n, "frames")
