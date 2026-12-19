import sys, av
out = av.open(sys.argv[-1], "w"); st = None
for p in sys.argv[1:-1]:
    c = av.open(p)
    for f in c.decode(video=0):
        if st is None:
            st = out.add_stream("libx264", rate=24); st.width, st.height = f.width, f.height
            st.pix_fmt = "yuv420p"; st.options = {"crf": "16"}
        f = f.reformat(format="yuv420p"); f.pts = None
        for pk in st.encode(f): out.mux(pk)
    c.close()
for pk in st.encode(): out.mux(pk)
out.close()
