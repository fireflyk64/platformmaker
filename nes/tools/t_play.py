import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from emu import Nes, rom, labels, A, B, UP, DOWN, LEFT, RIGHT, START, SELECT
from PIL import Image
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "shots")
os.makedirs(out, exist_ok=True)
class G:
    def __init__(s, path=None):
        s.n = Nes(rom(path) if path else rom()); s.lb = labels(); s.m = s.n.mem; s.shots = []
    def r(s, name, i=0): return s.m[s.lb[name] + i]
    def r16(s, name): return s.r(name) | s.r(name, 1) << 8
    def pos(s, i=0): return (s.r('a_xl', i) | s.r('a_xh', i) << 8, s.r('a_yl', i) | s.r('a_yh', i) << 8)
    def run(s, pad=0, n=1, pad2=0):
        s.n.frame(pad, pad2, n)
    def shot(s, name=None):
        s.shots.append(s.n.image()); 
        if name: s.n.screenshot(f"{out}/{name}.png", 2)
    def sheet(s, name, cols=4):
        w, h = s.shots[0].size; rows = (len(s.shots) + cols - 1) // cols
        o = Image.new("RGB", (w * cols, h * rows))
        for i, im in enumerate(s.shots): o.paste(im, (i % cols * w, i // cols * h))
        o.save(f"{out}/{name}.png"); s.shots = []
    def put(s, x, y, i=0):
        m, lb = s.m, s.lb
        m[lb['a_xl'] + i] = x & 255; m[lb['a_xh'] + i] = x >> 8; m[lb['a_yl'] + i] = y & 255; m[lb['a_yh'] + i] = y >> 8
        for f in ('a_vxl', 'a_vxh', 'a_vyl', 'a_vyh', 'a_xs', 'a_ys'): m[lb[f] + i] = 0
    def fly(s, x, y, i=0, step=7):
        """carry player i to pixel (x, y), a few pixels a frame so the camera keeps up; he cannot be hurt on the way"""
        while True:
            cx, cy = s.pos(i)
            if (cx, cy) == (x, y): break
            nx = cx + max(-step, min(step, x - cx)); ny = cy + max(-step, min(step, y - cy))
            s.put(nx, ny, i); s.m[s.lb['p_inv'] + i] = 3
            s.run(0, 1)
            s.put(nx, ny, i)
    def info(s):
        return dict(p1=s.pos(0), st=s.r('a_state'), cam=(s.r16('camx'), s.r16('camy')), lives=s.r('lives'), coins=s.r('coins'), sec=s.r('cur_sec'),
                    actors=[(i, s.r('a_type', i)) for i in range(2, 14) if s.r('a_type', i)], late=s.r('nmi_late'))
if __name__ == "__main__":
    g = G()
    g.run(n=40); g.shot(); print(g.info())
    g.run(RIGHT, 60); g.shot(); print(g.info())
    g.run(RIGHT | A, 30); g.shot(); print(g.info())
    g.run(RIGHT | B, 120); g.shot(); print(g.info())
    for i in range(4):
        g.run(RIGHT | B | A, 25); g.run(RIGHT | B, 35); g.shot(); print(g.info())
    g.sheet("play1")
