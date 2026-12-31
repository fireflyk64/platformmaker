"""random play by two players for a while: the game must keep running (no hang, no crash)"""
import sys, os, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t_play import *
seed = int(sys.argv[1]) if len(sys.argv) > 1 else 1
frames = int(sys.argv[2]) if len(sys.argv) > 2 else 6000
random.seed(seed)
g = G(); g.n.keep_video = False
g.run(n=30)
for i in range(random.randrange(0, 41)): g.run(RIGHT, 2); g.run(n=3)
g.run(DOWN, 2); g.run(n=3); g.run(START, 2); g.run(n=40)
print("file", g.r('cur_file'), "two", g.r('two_p'))
last = g.r('frame'); stuck = 0; p1 = p2 = 0; far = 0
for f in range(frames):
    if f % 12 == 0:
        p1 = random.choice([RIGHT, RIGHT, RIGHT | B, RIGHT | A, RIGHT | A | B, LEFT, 0, A, DOWN, UP, RIGHT | A])
        p2 = random.choice([RIGHT, RIGHT, RIGHT | B, RIGHT | A, RIGHT | A | B, LEFT, 0, A, DOWN, UP, RIGHT | A])
        if random.random() < 0.02: p1 |= START
    g.run(p1, 1, p2)
    fr = g.r('frame')
    if g.r('vq_len') > 150:
        print("vq_len", g.r('vq_len'), "at", f, 'r6', g.r('r6_cur'), 'gstate', g.r('gstate'), 'cam', g.r16('camx'), g.r16('camy'), 'col', g.r16('col_lo'), g.r16('col_hi'), 'cam_col', g.r16('cam_col'),
              'row_drawn', g.r('row_drawn'), 'lvl', g.r16('lvl_w'), g.r16('lvl_h'), 'pads', p1, p2, 'st', g.r('a_state'), g.r('a_state', 1), 'screen_on', g.r('screen_on'), 'warp', g.r('warp_i'))
    stuck = stuck + 1 if fr == last else 0
    last = fr
    far = max(far, g.pos()[0])
    if stuck > 120:
        n0 = g.r('nmi_count'); g.run(0, 10)
        print("HUNG at", f, g.info(), 'gstate', g.r('gstate'), 'screen_on', g.r('screen_on'), 'nmi +', (g.r('nmi_count') - n0) & 255, 'frame_ready', g.r('frame_ready'),
              'from_edit', g.r('from_edit'), 'cur_file', g.r('cur_file'), 'r6', g.r('r6_cur'), 'r7', g.r('r7_cur'), 'play_exit', g.r('play_exit'), 'menu_sel', g.r('menu_sel'),
              'stack', bytes(g.m[0x1E0 + i] for i in range(32)).hex(), 'vq_len', g.r('vq_len'), 'lvl', g.r16('lvl_w'), g.r16('lvl_h'), 'ed', g.r16('ed_x'), g.r16('ed_y'), hex(g.r16('ed_end')),
              'rj', g.r('rj_left'), 'cam_row', g.r16('cam_row'), g.r16('tgt_row'), 'cam_col', g.r16('cam_col'), g.r16('tgt_col'), 'p0', hex(g.r16('p0')), 'cbank', g.r('cbank'))
        g.n.keep_video = True; g.run(0, 2); g.n.screenshot(out + '/hung.png', 2); sys.exit(1)
    if g.r('gstate') == 0 and g.r16('camx') == 0 and f % 60 == 0 and g.r('screen_on') and g.r('a_type') == 0: pass
print("ok: ran", frames, "frames; farthest x", far, g.info())
