"""features, on the synthetic level of build/test.nes (see the Makefile note in README: make LEVELS=build/testlevels)"""
import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t_play, emu
from t_play import *
B_ = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "build")
emu_rom, emu_labels = emu.rom, emu.labels
t_play.rom = lambda: emu_rom(B_ + "/test.nes"); t_play.labels = lambda: emu_labels(B_ + "/test.lbl")
g = G()
def tap(b, n=1, gap=3):
    for i in range(n): g.run(b, 2); g.run(n=gap)
acts = lambda: [(g.r('a_type', k), g.pos(k), g.r('a_state', k)) for k in range(2, 14) if g.r('a_type', k)]
res = {}
def ok(name, cond, extra=""):
    res[name] = bool(cond); print(("ok  " if cond else "FAIL"), name, extra)
g.run(n=30); tap(START); g.run(n=50)
GY = 24 * 16
# mushroom: hit the block at (10,21) from below
g.fly(10 * 16, GY); g.run(n=5); g.run(A, 25); g.run(n=20)
ok("item comes out", any(a[0] == 0x18 for a in acts()), str(acts()))
for i in range(120):
    g.run(0, 1)
    if g.r('p_pow'): break
    a = [a for a in acts() if a[0] == 0x18]
    if a: g.put(a[0][1][0], a[0][1][1] )
ok("mushroom makes big", g.r('p_pow') == 1)
g.shot()
# big breaks a brick at (12,21)
g.fly(12 * 16, GY); g.run(n=5); g.run(A, 25); g.run(n=10)
g.fly(13 * 16 + 4, GY); g.run(n=5); c0 = g.r('ml_count'); g.run(A, 25); g.run(n=10)
ok("brick broken (log grew)", g.r('ml_count') > 0, f"ml {g.r('ml_count')}")
# flower
g.fly(22 * 16, GY); g.run(n=5); g.run(A, 25); g.run(n=20)
a = [a for a in acts() if a[0] == 0x1F]
ok("flower comes out", a, str(acts()))
if a:
    g.fly(a[0][1][0], a[0][1][1]); g.run(n=5)
ok("fire power", g.r('p_pow') == 2)
# fireball at the goomba
g.fly(27 * 16, GY); g.run(n=10); tap(B); g.run(n=3)
ok("fireball thrown", any(a[0] == 0x1D for a in acts()), str(acts()))
g.run(n=70)
ok("goomba hit by fire", not any(a[0] == 1 for a in acts()), str(acts())); g.shot()
# piranha exists at the pipe
g.fly(37 * 16, GY); g.run(n=30)
ok("piranha in pipe", any(a[0] == 9 for a in acts()), str(acts())); g.run(n=120); g.shot()
# star
g.fly(46 * 16, GY); g.run(n=5); g.run(A, 25); g.run(n=10)
ok("star comes out", any(a[0] == 0x20 for a in acts()), str(acts()))
# vine
g.fly(48 * 16, GY); g.run(n=5); g.run(A, 25); g.run(n=60); g.shot()
g.fly(48 * 16, 19 * 16); g.run(UP, 30)
ok("climbing the vine", g.r('p_climb') == 1, f"y {g.pos()}")
# firebar hurts
g.fly(50 * 16, GY); g.run(n=10); g.shot()
ok("firebar actor", any(a[0] in (0x0E, 0x0F) for a in acts()), str(acts()))
# platform over the pit
g.fly(61 * 16, GY); g.run(n=20)
p = [a for a in acts() if a[0] == 0x12]
ok("platform actor", p, str(acts()))
if p:
    g.fly(p[0][1][0] + 8, p[0][1][1] - 30); g.run(n=40)
    ok("riding the platform", g.r('p_ride') != 0 and g.r('a_state') == 1, f"{g.pos()} ride {g.r('p_ride')}"); g.shot()
# spring
g.fly(80 * 16, GY - 40); g.run(n=30)
ok("spring throws up", g.pos()[1] < GY - 40 or g.r('a_vyh') > 127, f"{g.pos()} vy {g.r('a_vyh')}")
# checkpoint
g.fly(90 * 16, 24 * 16); g.run(n=5)
ok("checkpoint taken", g.r('cp_on') == 1)
# door
g.fly(100 * 16, GY); g.run(n=10); tap(UP); g.run(n=80)
ok("door leads to the other door", abs(g.pos()[0] - 120 * 16) < 24, str(g.pos())); g.shot()
# koopa -> shell (jump on it)
# die in the pit and come back at the checkpoint
g.fly(75 * 16, GY); g.run(n=5); g.put(75 * 16, 27 * 16 + 30)       # dropped under the level
for i in range(400):
    g.run(0, 1)
    if g.r('lives') == 2 and g.r('a_state') == 1: break
ok("back at the checkpoint after falling", g.r('lives') == 2 and abs(g.pos()[0] - 90 * 16) < 20, f"{g.pos()} lives {g.r('lives')}"); g.shot()
# goal
g.fly(140 * 16, 20 * 16); g.run(n=30)
ok("goal pole ends the level", g.r('a_state') == 5 or g.r('play_exit') == 1, f"st {g.r('a_state')}")
g.run(n=520); ok("back at the title", g.r('gstate') == 1 and g.r16('camx') == 0)
g.sheet('feat', 4)
print(sum(res.values()), "of", len(res), "ok")
