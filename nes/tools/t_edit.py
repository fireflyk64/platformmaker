import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t_play import *
g = G()
def tap(b, n=1, gap=3, hold=0):
    for i in range(n): g.run(b | hold, 2); g.run(hold, gap)
pal = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "tiles.json")))['editor_palette']
def brush(name):
    n = pal.index(name)
    for i in range(200):
        if g.r('ed_brush') == n: break
        tap(RIGHT, hold=SELECT)
    else: raise SystemExit("brush never reached " + name)
    g.run(n=3)
def pole(up):
    """a pole put high up reaches the ground, also where that is under the rows the editor has loaded"""
    g.run(n=30); tap(DOWN, 2); tap(START); g.run(n=40); tap(RIGHT, 9)
    brush('POLE_TOP'); tap(UP, up); g.run(n=20); x, y = g.r16('ed_x'), g.r16('ed_y'); top = g.r16('win_top'); tap(A); g.run(n=10)
    names = {c['code']: c['name'] for c in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "tiles.json")))['cells']}
    b = [g.n.mem[0x6800 + i] for i in range(0x1800)][16:]; p = 12 + 11 * b[11]
    for i in range(x): p += b[p] + 2
    col = []
    for q in b[p + 1:p + 1 + b[p]]: col += [col[-1]] * (q - 0xBF) if q >= 0xC0 else [q]
    col = [names[c] for c in col]; ground = next(i for i, c in enumerate(col) if c.startswith('GROUND'))
    ok = col[y] == 'POLE_TOP' and ground > y + 1 and set(col[y + 1:ground]) == {'POLE'}
    print('pole from row', y, 'to the ground at', ground, 'loaded from', top, 'ok' if ok else ('BAD', col)); sys.exit(not ok)
def dark():
    """a coin put under the dark wall, and one under that coin, are the kind that goes with it; one in the open is not"""
    names = {c['code']: c['name'] for c in json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build", "tiles.json")))['cells']}
    g.run(n=30); tap(DOWN, 2); tap(START); g.run(n=40); tap(RIGHT, 6); tap(UP, 6)
    brush('WINDOW'); tap(A); brush('COIN'); tap(DOWN); tap(A); tap(DOWN); tap(A); tap(RIGHT, 3); tap(A); g.run(n=10)
    x, y = g.r16('ed_x'), g.r16('ed_y'); at = lambda x, y: names[g.n.mem[g.lb['win'] + (y & 15) * 32 + (x & 31)]]
    got = [at(x - 3, y - 2), at(x - 3, y - 1), at(x - 3, y), at(x, y)]; ok = got == ['WINDOW', 'COIN_DARK', 'COIN_DARK', 'COIN']
    print('coins in the dark room and out of it:', *got, 'ok' if ok else 'BAD'); sys.exit(not ok)
if __name__ == "__main__" and len(sys.argv) > 1: dark() if sys.argv[1] == 'dark' else pole(int(sys.argv[1]))
if __name__ == "__main__":
    g.run(n=30); g.shot('title')
    tap(DOWN, 2); tap(START); g.run(n=40)
    tap(RIGHT, 6); tap(UP, 1)
    tap(A); tap(RIGHT); tap(A); tap(UP); tap(A)
    brush('PIPE_TL'); tap(RIGHT, 4); tap(UP, 1); tap(A)
    brush('GOOMBA'); tap(RIGHT, 4); tap(DOWN, 2); tap(A)
    brush('Q_MUSH'); tap(UP, 3); tap(LEFT, 8); tap(A)
    brush('KOOPA'); tap(RIGHT, 12); tap(DOWN, 3); tap(A)
    brush('HID_COIN'); tap(UP, 3); tap(A)
    brush('START'); tap(LEFT, 16); tap(DOWN, 3); tap(A)
    g.run(n=10); g.shot('ed2'); print('end', hex(g.r16('ed_end')), 'start', g.r16('lvl_sx'), g.r16('lvl_sy'), 'brush', g.r('ed_brush'))
    tap(START); g.run(n=60); g.shot('edplay'); print(g.info())
    g.run(RIGHT, 120); g.shot(); print(g.info())
    tap(START); tap(SELECT); g.run(n=60); g.shot('edback'); print('gstate', g.r('gstate'))
    g.sheet('edit2', 2)
    for up in (4, 11, 20, "dark"):
        if subprocess.run([sys.executable, __file__, str(up)]).returncode: sys.exit(1)
