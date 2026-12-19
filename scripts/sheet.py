import sys, av
from PIL import Image
src, out, n, cols = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
c = av.open(src); s = c.streams.video[0]
frames = [f.to_image() for f in c.decode(s)]
print(len(frames), s.average_rate, frames[0].size, [x.type for x in c.streams])
idx = [round(i*(len(frames)-1)/(n-1)) for i in range(n)]
w = 300; h = round(w*frames[0].height/frames[0].width)
rows = (n+cols-1)//cols
sh = Image.new("RGB", (cols*w, rows*h))
for k, i in enumerate(idx):
    sh.paste(frames[i].resize((w, h)), ((k%cols)*w, (k//cols)*h))
sh.save(out, quality=85)
