import sys, av, glob
from PIL import Image
out = av.open(sys.argv[2], "w"); st = out.add_stream("libx264", rate=24)
st.width, st.height, st.pix_fmt, st.options = 1080, 1920, "yuv420p", {"crf": "14"}
for p in sorted(glob.glob(sys.argv[1] + "/*.png")):
    f = av.VideoFrame.from_image(Image.open(p).convert("RGB"))
    for pk in st.encode(f): out.mux(pk)
for pk in st.encode(): out.mux(pk)
out.close()
