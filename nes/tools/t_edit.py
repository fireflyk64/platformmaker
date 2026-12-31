import sys, os, json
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
