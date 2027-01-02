import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t_edit import *
g.run(n=30); tap(DOWN, 2); tap(START); g.run(n=40)
print('cursor', g.r16('ed_x'), g.r16('ed_y'))
brush('PIPE_TL'); tap(RIGHT, 6); tap(UP, 1); tap(A)             # pipe 1 at (8,23): it waits for a partner
print('waiting', g.r('ed_link'), g.r16('ed_lx'), g.r16('ed_ly'), 'warps', g.r('lvl_nwarp'))
tap(RIGHT, 14); tap(A)                                          # pipe 2 at (22,23): joined both ways
print('paired: warps', g.r('lvl_nwarp'), 'waiting', g.r('ed_link'))
pair = g.r('lvl_nwarp') == 2 and g.r('ed_link') == 0
tap(RIGHT, 10); tap(A); tap(B)                                  # a third pipe at (32,23), rubbed out again: no way in is left behind
print('third put and rubbed out: warps', g.r('lvl_nwarp'), 'waiting', g.r('ed_link'))
pair = pair and g.r('lvl_nwarp') == 2 and g.r('ed_link') == 0
brush('GOOMBA'); tap(LEFT, 4); tap(DOWN, 1); tap(A)             # something after the links were made (columns moved)
g.run(n=5); g.shot()
tap(START); g.run(n=60); print(g.info())
g.fly(8 * 16 + 8, 22 * 16); g.run(n=15); g.shot(); states = []
for i in range(110): g.run(DOWN if i < 70 else 0, 1); states += [g.r('a_state')] if states[-1:] != [g.r('a_state')] else []
animated = [v for v in states if v != 1] == [4, 6] and states[-1] == 1   # into the pipe, out of the other, and his again
print('states on the way', states)
print('after pipe 1, down still held', g.info()); g.shot()
there = abs(g.pos()[0] - (22 * 16 + 8)) < 4 and g.pos()[1] == 22 * 16
g.run(DOWN, 70); g.run(n=40)
print('after pipe 2', g.info()); g.shot()
back = abs(g.pos()[0] - (8 * 16 + 8)) < 4 and g.pos()[1] == 22 * 16
# the LINK tool still sends a pipe somewhere else: pipe 1 to a plain place
tap(START); tap(SELECT); g.run(n=40)
brush('LINK'); g.run(n=3)
while g.r16('ed_x') > 8: tap(LEFT)
while g.r16('ed_x') < 8: tap(RIGHT)
while g.r16('ed_y') > 23: tap(UP)
while g.r16('ed_y') < 23: tap(DOWN)
tap(A); tap(RIGHT, 5); tap(A)
tap(START); g.run(n=60)
g.fly(8 * 16 + 8, 22 * 16); g.run(n=15); g.run(DOWN, 70); g.run(n=40)
print('after re-linking pipe 1', g.info(), 'warps', g.r('lvl_nwarp'))
moved = abs(g.pos()[0] - (13 * 16 + 8)) < 12 and g.r('lvl_nwarp') == 2
print("pair", pair, "there", there, "back", back, "moved", moved, "animated", animated)
print("LINK", "ok" if pair and there and back and moved and animated else "FAIL")
g.sheet('link', 3)
