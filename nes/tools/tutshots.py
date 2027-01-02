"""Takes the screenshots of docs/TUTORIAL.md (docs/img/): builds the tutorial's level in the editor, pad only.
    python3 tools/tutshots.py
"""
import sys, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from t_edit import *
OUT = os.path.join(HERE, "..", "docs", "img") + os.sep
def shot(name): g.run(n=12); g.n.screenshot(OUT + name + ".png", 2); print(name, 'cursor', g.r16('ed_x'), g.r16('ed_y'), 'brush', g.r('ed_brush'))
def go(x, y):
    for i in range(400):
        cx, cy = g.r16('ed_x'), g.r16('ed_y')
        if (cx, cy) == (x, y): return
        tap(RIGHT if cx < x else LEFT if cx > x else DOWN if cy < y else UP)
    raise SystemExit("cursor never reached %d,%d" % (x, y))
def put(name, x, y): brush(name); go(x, y); tap(A)
g.run(n=40); tap(DOWN, 2); shot("01_title")
tap(START); g.run(n=40); shot("02_empty")
gy = g.r16('ed_y'); print("start cursor", g.r16('ed_x'), gy)
put('BRICK', 8, 21); put('Q_MUSH', 9, 21); put('BRICK', 10, 21); put('Q_COIN', 9, 17); shot("03_blocks")
for x in (14, 15, 16):
    for y in (25, 26): go(x, y); tap(B)
shot("04_pit")
put('GOOMBA', 20, 24); put('KOOPA', 23, 24)
for x, y in ((26, 24), (27, 24), (27, 23), (28, 24), (28, 23), (28, 22)): put('STONE', x, y)
shot("05_creatures")
put('PIPE_TL', 32, 23); shot("06_pipe_waits")
put('PIPE_TL', 44, 23); shot("07_pipe_joined")
put('START', 3, 24); put('POLE_TOP', 54, 16); go(52, 20); shot("08_goal")
tap(RIGHT, hold=SELECT); tap(RIGHT, hold=SELECT); go(40, 22); shot("09_backdrop")
go(6, 22); tap(START); g.run(n=70); g.n.screenshot(OUT + "10_try.png", 2); print(g.info())
g.run(RIGHT, 50); g.run(RIGHT | A, 20); g.run(RIGHT, 10); g.n.screenshot(OUT + "11_play.png", 2); print(g.info())
tap(START); tap(SELECT); g.run(n=60); print('gstate', g.r('gstate'))
