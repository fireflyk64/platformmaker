import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emu import Nes, rom, labels, A, B, UP, DOWN, LEFT, RIGHT
from PIL import Image
n = Nes(rom()); lb = labels()
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "shots")
m = n.mem
def w16(name, v): m[lb[name]] = v & 255; m[lb[name] + 1] = v >> 8
def r16(name): return m[lb[name]] | m[lb[name] + 1] << 8
n.frame(n=20)
# go down to the ground of the first section, then check: each frame moved 1 pixel must equal the previous frame shifted
n.frame(DOWN | B, n=40); n.frame(n=3)
print("camy", r16('camy'), "late", m[lb['nmi_late']])
def view(): return n.image().crop((0, 24, 256, 232))
bad = 0
for d, key, dx, dy in (("down", DOWN, 0, 1), ("right", RIGHT, 1, 0), ("up", UP, 0, -1), ("left", LEFT, -1, 0), ("dr", DOWN | RIGHT, 1, 1), ("ul", UP | LEFT, -1, -1)):
    n.frame(n=2); prev = view(); px, py = r16('camx'), r16('camy')
    for i in range(260):
        n.frame(key); n.frame(0)
        cur = view(); x, y = r16('camx'), r16('camy')
        sx, sy = x - px, y - py
        # cur(u, v) should equal prev(u + sx, v + sy) where both exist
        a = cur.crop((max(0, -sx), max(0, -sy), 256 - max(0, sx), 208 - max(0, sy)))
        b = prev.crop((max(0, sx), max(0, sy), 256 - max(0, -sx), 208 - max(0, -sy)))
        if a.tobytes() != b.tobytes():
            bad += 1
            if bad <= 6:
                print("mismatch", d, "cam", x, y, "y0", (m[lb['cam_rowm']] * 16 + (y & 15)))
                n.screenshot(out + f"/bad{bad}.png", 2)
        prev, px, py = cur, x, y
    print(d, "cam", r16('camx'), r16('camy'), "bad so far", bad, "late", m[lb['nmi_late']])
n.screenshot(out + "/s_end.png")

im = n.image()
rows = [y for y in range(240) if any(im.getpixel((x, y)) == (255, 255, 255) or sum(im.getpixel((x, y))) > 700 for x in range(16, 200))]
print("white rows:", rows[:1], rows[-1:], "ground top should be line", 24 + 400 - r16('camy'))
px = [im.getpixel((100, y)) for y in range(240)]
print("first ground-green line:", next(y for y in range(240) if px[y][1] > 150 and px[y][0] < 160 and px[y][2] < 100), "bottom lines:", px[229:240])
# same camera position reached fast must give the same picture
ref = n.image().tobytes(); x0, y0 = r16('camx'), r16('camy')
n.frame(DOWN | RIGHT | B, n=30); n.frame(UP | LEFT | B, n=30); n.frame(n=3)
print("back at", r16('camx'), r16('camy'), "same picture:", n.image().tobytes() == ref, "late", m[lb['nmi_late']])
if n.image().tobytes() != ref:
    from PIL import ImageChops
    a = Image.frombytes(n.image().mode, n.image().size, ref); d = ImageChops.difference(a, n.image()); print("differs in", d.getbbox())
    a.save(out + "/s_ref.png"); n.screenshot(out + "/s_back.png", 1)
