"""every level on the cartridge: start it, run right for a few seconds, take a picture"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t_play import *
g = G()
def tap(b, n=1, gap=3):
    for i in range(n): g.run(b, 2); g.run(n=gap)
g.run(n=30)
nf = g.r('nfiles'); print("files", nf)
bad = 0
for i in range(nf):
    tap(START); g.run(n=45)
    a = g.info(); 
    g.run(RIGHT | B, 90); g.run(RIGHT | B | A, 20); g.run(RIGHT | B, 60)
    b = g.info(); g.shot()
    ok = b['st'] in (1, 2, 3) and g.r('gstate') == 1 and g.r16('lvl_w') > 0
    if not ok: bad += 1
    print(i, 'size', g.r16('lvl_w'), g.r16('lvl_h'), 'start', a['p1'], '->', b['p1'], 'st', b['st'], 'actors', len(b['actors']), '' if ok else 'BAD')
    tap(START); tap(SELECT); g.run(n=40)
    if g.r('gstate') != 1 and False: pass
    tap(RIGHT); g.run(n=5)
g.sheet('all', 7)
print("bad", bad)
