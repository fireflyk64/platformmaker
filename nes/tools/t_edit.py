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
        d = (n - g.r('ed_brush')) % len(pal)
        if not d: break
        tap(DOWN if d * 2 <= len(pal) else UP, hold=SELECT)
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
def select():
    """SELECT alone: the few brushes a level needs, START while there is none; with up/down all of them, with right the
    backdrop, with left the tune.  Then a level made with SELECT alone, and played to its pole"""
    bad = []; now = lambda: pal[g.r('ed_brush')]
    def ck(what, got, want):
        if got != want: bad.append(what)
        print(what, got, 'ok' if got == want else 'BAD, not %s' % (want,))
    def sel(n=1): tap(SELECT, n); return now()
    g.run(n=30); tap(DOWN, 2); tap(START); g.run(n=40)
    ck('at first', now(), 'GROUND')
    ck('no START yet: a round', [sel() for i in range(9)], ['START', 'GROUND', 'BRICK', 'GOOMBA', 'KOOPA', 'PIPE_TL', 'POLE_TOP', 'START', 'GROUND'])
    brush('START'); tap(A); ck('with a START', [sel() for i in range(8)], ['GROUND', 'BRICK', 'GOOMBA', 'KOOPA', 'PIPE_TL', 'POLE_TOP', 'GROUND', 'BRICK'])
    brush('COIN'); ck('from another brush', sel(), 'GROUND')
    tap(B); brush('START'); tap(A); tap(B); ck('START rubbed out', sel() if now() != 'START' else (sel(), sel(6))[1], 'START')
    tap(A); sel()
    b = g.r('ed_brush'); tap(DOWN, hold=SELECT); tap(DOWN, hold=SELECT); g.run(n=4); ck('down, down', g.r('ed_brush'), b + 2)
    tap(UP, 3, hold=SELECT); g.run(n=4); ck('up three, past the first', g.r('ed_brush'), (b - 1) % len(pal))
    g.run(SELECT, 40); held = g.r('ed_keys'); g.run(n=6); ck('the other reminder while held, and back', (held, g.r('ed_keys')), (1, 0))
    b = g.r('ed_brush'); t = g.r('lvl_theme'); tunes = []
    tap(RIGHT, hold=SELECT); g.run(n=60); ck('right: backdrop', (g.r('lvl_theme'), g.r('lvl_music'), g.r('ed_brush')), (t + 1, 1, b))
    for i in range(45):
        tap(LEFT, hold=SELECT); g.run(n=3); tunes.append(g.r('lvl_music'))
        if tunes[-1] == 1: break
    print('tunes', tunes); ck('left: every tune once', (len(set(tunes)) == len(tunes), 39 in tunes, g.r('lvl_theme'), g.r('ed_brush')), (True, True, t + 1, b))
    tap(LEFT, 2, hold=SELECT); g.run(n=3); m = g.r('lvl_music'); tap(RIGHT, hold=SELECT); g.run(n=60); ck('a tune chosen by hand stays', (g.r('lvl_theme'), g.r('lvl_music'), g.n.mem[0x6815]), (t + 2, m, m))
    if len(sys.argv) < 3 or 'sunny' not in sys.argv[2]: ck('all of Noir', len(tunes), 40)
    # the level
    want = lambda n: [sel() for i in range(9) if now() != n] and now()
    x0 = g.r16('ed_x'); tap(RIGHT, 6); want('BRICK'); tap(UP, 3); tap(A); tap(RIGHT); tap(A); tap(DOWN, 3)
    tap(RIGHT, 5); want('POLE_TOP'); tap(UP, 6); tap(A); g.run(n=10); ck('pole brush', now(), 'POLE_TOP'); g.shot('select')
    tap(START); g.run(n=60)
    for i in range(400):
        g.run(RIGHT, 1)
        if g.r('a_state') == 5: break
    ck('played to the pole', g.r('a_state'), 5); g.sheet('select', 2); sys.exit(bool(bad))
if __name__ == "__main__" and len(sys.argv) > 1: dark() if sys.argv[1] == 'dark' else select() if sys.argv[1] == 'select' else pole(int(sys.argv[1]))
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
    for up in (4, 11, 20, "dark", "select"):
        if subprocess.run([sys.executable, __file__, str(up)]).returncode: sys.exit(1)
