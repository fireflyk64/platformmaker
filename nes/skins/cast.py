"""The cast of the Sunny skin: Pip the fox and a crowd of yellow and purple critters, drawn with a few shapes.
Every picture is a list of rows of colour numbers 0..3: 0 see-through, 1 outline, 2 body, 3 light."""
import numpy as np

class Pic:
    def __init__(s, w, h): s.w, s.h = w, h; s.a = np.zeros((h, w), int); s.y, s.x = np.mgrid[0:h, 0:w] + 0.5
    def put(s, m, v): s.a[m] = v; return s
    def ell(s, cx, cy, rx, ry, v=2): return s.put(((s.x - cx) / rx) ** 2 + ((s.y - cy) / ry) ** 2 <= 1, v)
    def box(s, x0, y0, x1, y1, v=2): return s.put((s.x > x0) & (s.x < x1) & (s.y > y0) & (s.y < y1), v)
    def tri(s, p, q, r, v=2):
        def side(a, b): return (b[0] - a[0]) * (s.y - a[1]) - (b[1] - a[1]) * (s.x - a[0])
        d = [side(p, q), side(q, r), side(r, p)]
        return s.put(((d[0] >= 0) & (d[1] >= 0) & (d[2] >= 0)) | ((d[0] <= 0) & (d[1] <= 0) & (d[2] <= 0)), v)
    def dots(s, v, *ps):
        for x, y in ps:
            if 0 <= x < s.w and 0 <= y < s.h: s.a[y, x] = v
        return s
    def outline(s, v=1):
        """a line around what is drawn so far: empty pixels that touch it"""
        b = np.pad(s.a > 0, 1); n = b[:-2, 1:-1] | b[2:, 1:-1] | b[1:-1, :-2] | b[1:-1, 2:]
        s.a[n & (s.a == 0)] = v; return s
    def on(s, other, dx=0, dy=0):
        for y in range(other.h):
            for x in range(other.w):
                if other.a[y, x] and 0 <= y + dy < s.h and 0 <= x + dx < s.w: s.a[y + dy, x + dx] = other.a[y, x]
        return s
    def rows(s): return s.a.tolist()

def eyes(p, x, y, gap, h=3, white=3):
    """two tall eyes looking right: a light pixel column with a dark one"""
    for e in (x, x + gap): p.box(e, y, e + 2, y + h, white); p.box(e + 1, y + 1, e + 2, y + h, 1)
    return p

# ------------------------------------------------------------------ Pip, a fox; looks right
def fox_head(p, x, y, hurt=False):
    p.tri((x + 1, y + 5), (x + 2, y - 1), (x + 6, y + 3)); p.tri((x + 7, y + 3), (x + 10, y - 1), (x + 11, y + 5))
    p.ell(x + 6, y + 6.5, 5.6, 4.2); p.box(x + 9, y + 6, x + 13, y + 9); return p
def fox_face(p, x, y, hurt=False):
    p.box(x + 6, y + 8, x + 12, y + 10, 3); p.box(x + 9, y + 7, x + 12, y + 8, 3)
    p.dots(1, (x + 12, y + 7), (x + 12, y + 8)); p.dots(3, (x + 2, y + 2), (x + 10, y + 2))
    if hurt: p.dots(1, (x + 4, y + 5), (x + 6, y + 5), (x + 5, y + 6), (x + 4, y + 7), (x + 6, y + 7), (x + 8, y + 5), (x + 10, y + 5), (x + 9, y + 6), (x + 8, y + 7), (x + 10, y + 7))
    else: p.box(x + 5, y + 5, x + 6, y + 8, 1); p.box(x + 9, y + 5, x + 10, y + 7, 1)
    return p
def limb(p, a, b, r=1.1, v=2):                                         # a round-ended stroke from a to b
    (x0, y0), (x1, y1) = a, b; dx, dy = x1 - x0, y1 - y0; t = np.clip(((p.x - x0) * dx + (p.y - y0) * dy) / max(dx * dx + dy * dy, 1e-6), 0, 1)
    return p.put(np.hypot(p.x - x0 - t * dx, p.y - y0 - t * dy) <= r, v)
# pose: (lean, lift of the body, far foot, near foot, far hand, near hand, tail tip); feet and hands in pixels from the
# middle of the soles / the shoulder, y up
FOX = {
    "STAND": (0, 0, (-2, 0), (2, 0), (-3, -6), (3, -6), (-7, 9)), "IDLE": (0, -1, (-2, 0), (2, 0), (-3, -6), (3, -6), (-7, 11)),
    "WALK1": (0, 0, (-5, 1), (5, 0), (4, -4), (-4, -5), (-7, 8)), "WALK2": (0, 1, (-4, 3), (1, 0), (2, -6), (-1, -6), (-7, 10)),
    "WALK3": (0, 0, (5, 0), (-5, 1), (-4, -5), (4, -4), (-7, 11)), "WALK4": (0, 1, (1, 0), (4, 3), (-1, -6), (3, -5), (-7, 9)),
    "RUN1": (1, 0, (-6, 3), (6, 1), (5, -2), (-5, -4), (-7, 13)), "RUN2": (1, 1, (-5, 5), (1, 0), (3, -4), (-3, -5), (-7, 14)),
    "RUN3": (1, 0, (6, 1), (-6, 3), (-5, -4), (5, -2), (-7, 13)), "RUN4": (1, 1, (1, 0), (-4, 5), (-3, -5), (3, -4), (-7, 14)),
    "JUMP": (0, 2, (-5, 2), (4, 5), (-4, -5), (5, 4), (-7, 6)), "FALL": (0, 2, (-4, 3), (5, 2), (-5, 2), (5, 2), (-7, 16)),
    "SKID": (-1, -1, (2, 0), (6, 1), (4, -3), (5, -1), (-7, 14)), "THROW": (1, 0, (-4, 0), (4, 0), (-3, -5), (6, -1), (-7, 10)),
    "CLIMB1": (0, 1, (-1, 5), (3, 1), (4, 5), (5, 0), (-7, 7)), "CLIMB2": (0, 1, (3, 1), (-1, 5), (5, 0), (4, 5), (-7, 9)),
    "SWIM1": (1, 2, (-6, 4), (-3, 2), (6, 1), (6, 0), (-7, 12)), "SWIM2": (1, 2, (-3, 2), (-6, 4), (4, 3), (1, -6), (-7, 10)),
    "SWIM3": (1, 2, (-6, 2), (-4, 5), (-3, -5), (-4, -4), (-7, 8)), "SWIM4": (1, 2, (-4, 4), (-5, 2), (2, -5), (5, -3), (-7, 10)),
    "HURT": (0, 1, (-5, 2), (5, 2), (-5, 4), (5, 4), (-7, 15)), "WIN": (0, 0, (-2, 0), (2, 0), (-3, -6), (4, 6), (-7, 13))}
def fox(frame, big):
    p = Pic(16, 32 if big else 16); hurt = frame == "HURT"; b = p.h - 1
    if frame == "DUCK":                                                # curled up, both sizes alike
        p.ell(3, b - 3, 3, 2.6); p.ell(8.5, b - 2.6, 5, 3); fox_head(p, 2, b - 13).outline(); fox_face(p, 2, b - 13)
        p.box(5, b - 2, 7, b, 3); p.box(10, b - 2, 12, b, 3); p.ell(2, b - 4, 1.2, 1.2, 3); return p.rows()
    if frame == "GROW" and big: return [[0] * 16] * 8 + [r for k, r in enumerate(fox("STAND", True)[4:]) if k not in (13, 17, 21, 25)]
    lean, lift, far, near, farh, nearh, tail = FOX.get(frame, FOX["STAND"])
    # the small one: the same pose, shorter legs and arms under the same big head
    k, hip, sh, top = (1, 6.5, 13, 27) if big else (.5, 3, 5, 14)
    lift = lift if big else max(lift, 0) * .5; cx = 7.5
    foot = lambda f: (min(13.2, max(2.2, cx + (f[0] if big else f[0] * .8))), b - .8 - f[1] * (1 if big else .6))
    hips, shoulder = (cx, b - hip - lift), (cx + lean, b - sh - lift)
    hand = lambda h: (min(14.2, max(1.6, shoulder[0] + h[0] * (1 if big else .9))), shoulder[1] - h[1] * k)
    tip = (1.9, b - tail[1] * (1 if big else .6)); w = 1.5 if big else 1.1
    limb(p, hips, tip, w); p.ell(tip[0], tip[1] - .5, 1.9, 2.4 if big else 1.6)                                              # tail
    limb(p, shoulder, hand(farh), w * .8)
    def leg(f):
        x, y = foot(f); knee = ((hips[0] + x) / 2 + (1.2 if f[1] > 1 else .3) * k, (hips[1] + y) / 2)
        limb(p, hips, knee, w); limb(p, knee, (x, y - .6), w); p.box(x - 1.5, y - .9, x + 2.5, y + .9)
    leg(far); p.outline(); q = Pic(16, p.h); p, back = q, p                                                                   # the far side first, with its line
    leg(near)
    if big: p.ell(hips[0] + lean * .5, (hips[1] + shoulder[1]) / 2, 3.9, 5.6)
    else: p.ell(hips[0] + lean * .5, hips[1] - 1, 3.4, 2.6)
    hx, hy = 2 + lean, int(round(b - top - lift)) if big else int(round(b - 14 - lift)); hx = max(1, hx)
    fox_head(p, hx, hy).outline()
    if big or abs(nearh[0]) > 3: a = Pic(16, p.h); limb(a, shoulder, hand(nearh), 1.2 if big else .9).outline(); p.on(a)      # the near arm over it all
    fox_face(p, hx, hy, hurt)
    if frame == "IDLE": p.box(hx + 5, hy + 5, hx + 6, hy + 7, 2); p.box(hx + 9, hy + 5, hx + 10, hy + 6, 2)                     # a blink
    for f in (near,): x, y = foot(f); p.dots(3, (int(x + 1), int(y)), (int(x), int(y)))
    x, y = hand(nearh)
    if big:
        p.box(hx + 3, hy + 11, hx + 10, hy + 13, 3); p.box(hx + 2, hy + 12, hx + 4, hy + 15, 3); p.dots(3, (int(x), int(y)))   # scarf, paw
        m = Pic(16, 32); m.ell(hips[0] + 1.2, hips[1] - 1.8, 1.8, 2.8, 3); p.a[(m.a == 3) & (p.a == 2)] = 3
    back.on(p); back.dots(3, (1, int(tip[1] - 1)), (1, int(tip[1] - 2)), (2, int(tip[1] - 2))); return back.rows()

# ------------------------------------------------------------------ critters
def gumdrop(step):                                                     # the walker: a purple jelly with yellow feet
    p = Pic(16, 16); p.ell(8, 8.6, 5.8, 6.4); p.a[12:] = 0; p.box(2, 8, 14, 12)
    p.outline(); f = 1 if step else 0
    p.box(2 + f, 13, 6 + f, 15, 3); p.box(10 - f, 13, 14 - f, 15, 3)
    q = Pic(16, 16); q.a = (p.a == 3).astype(int) * 3; q.outline(); p.a[13:][q.a[13:] == 1] = np.where(p.a[13:][q.a[13:] == 1] == 0, 1, p.a[13:][q.a[13:] == 1])
    eyes(p, 5, 5, 4, 4); p.box(6, 10, 11, 11, 1); p.dots(3, (4, 4), (5, 3)); return p.rows()
def gum_flat():                                                         # stomped: a puddle with its eyes screwed up, feet out at the sides
    return ["................"] * 10 + ["....11111111....", "..112222222211..", ".12332222223321.", "1222233223322221", "1333112112113331", ".11111111111111."]
def pennant():                                                          # the goal's flag: its point to the left, its right edge on the pole
    p = Pic(16, 16)
    for y in range(1, 14): p.box(1 + abs(y - 7) * 2, y, 15, y + 1)
    p.outline(); p.ell(11, 7.5, 2.3, 2.3, 3); return p.rows()
def spiral(p, cx, cy, r, body, line):
    p.ell(cx, cy, r, r, body); q = np.hypot(p.x - cx, p.y - cy); t = np.arctan2(p.y - cy, p.x - cx)
    return p.put((q < r - .6) & (((q - t / (2 * np.pi) * 2.9) % 2.9) < 1.05), line)
def snail(step, flip_colours=False, wing=0):                           # the shell walker: looks right
    p = Pic(16, 32); f = 1 if step else 0; shell, skin = (3, 2) if flip_colours else (2, 3)
    p.box(1, 28, 13 + f, 31, skin); p.box(11, 19, 15, 30, skin)
    p.box(11, 15, 12, 20, skin); p.box(14, 15, 15, 20, skin)
    p.ell(6.5, 24, 5.4, 5.4, shell); p.outline()
    spiral(p, 6.5, 24, 5.4, shell, 1)
    p.dots(1, (13, 21), (13, 22), (14, 25), (13, 25), (11, 14), (14, 14))
    if wing: w = Pic(16, 32); w.ell(4, 15.5 if wing == 1 else 18, 3.4, 2.6 if wing == 1 else 1.8, 3); w.outline(); p.on(w)
    return p.rows()
def noirs(s, name):
    """a creature as the noir cartridge has it: 0 clear, 1 dark, 2 brown, 3 white (read before its room is given away)"""
    w, h = s.sprite_size(name); a = np.zeros((h, w), int); sp = s.m["sprites"]
    for c, lv, b in s._blocks(name):
        for k, q in enumerate(("tl", "tr", "bl", "br")):
            d = s.rom[s._spr(s.rom[s._table("sprites", q, b)]):][:16]; x, y = 16 * c + 8 * (k % 2), h - 16 * (lv + 1) + 8 * (k // 2); a[y:y + 8, x:x + 8] = [[(d[j] >> (7 - i) & 1) | (d[8 + j] >> (7 - i) & 1) << 1 for i in range(8)] for j in range(8)]
    return a
def shell():
    p = Pic(16, 16); t = np.arange(12) * np.pi / 6                       # curled up, spines out: the hedgehog's and the snail's
    for a in t: p.tri((8 + 7.6 * np.cos(a), 8.5 + 7.2 * np.sin(a)), (8 + 5 * np.cos(a + .3), 8.5 + 5 * np.sin(a + .3)), (8 + 5 * np.cos(a - .3), 8.5 + 5 * np.sin(a - .3)))
    p.ell(8, 8.5, 5.4, 5.4); p.outline(); spiral(p, 8, 8.5, 5.0, 2, 1); p.dots(3, (5, 4), (6, 4), (4, 5), (4, 6)); return p.rows()
def prickle(step):                                                     # spikes all round: do not jump on it
    p = Pic(16, 16)
    for x in (1, 5, 9, 13): p.tri((x - 1, 9), (x + 1, 2 + (x in (1, 13)) * 3), (x + 3, 9), 3)
    p.ell(8, 10.5, 6, 4, 2); p.box(3 + step, 13, 6 + step, 15); p.box(10 - step, 13, 13 - step, 15); p.outline()
    eyes(p, 8, 8, 3, 3); p.box(9, 12, 12, 13, 1); return p.rows()
def crab(step):
    p = Pic(16, 16); p.ell(8, 10, 5, 4); p.ell(2.5, 6 + step, 2, 2.4); p.ell(13.5, 7 - step, 2, 2.4); p.box(2, 8, 4, 11); p.box(12, 8, 14, 11)
    for x in (4, 7, 10): p.box(x + step, 13, x + 1 + step, 15)
    p.outline(); p.dots(1, (2, 5 + step), (13, 6 - step)); eyes(p, 5, 7, 4, 3); p.box(6, 11, 10, 12, 3); return p.rows()
def winged(step):                                                      # the gumdrop with wings, 32 wide; each wing in its own 8 columns,
    p = Pic(32, 16); h = 5 if step == 0 else 10                        # so that the body is the walker's own tiles
    for c in (5, 27): p.ell(c, h, 4.4, 3.4, 3); p.ell(c + (2 if c < 16 else -2), h + 1.5, 3, 2.6, 3)
    p.outline(); p.box(3, h, 8, h + 1, 1); p.box(24, h, 29, h + 1, 1); p.a[:, 8:24] = 0; g = Pic(16, 16); g.a = np.array(gumdrop(0)); return p.on(g, 8).rows()
def nibbler(bite):                                                     # lives in the pipes: a striped eel
    p = Pic(16, 32); p.box(5, 16, 11, 32); p.ell(8, 9, 6, 6.4)
    if bite: p.tri((8, 7), (0, -2), (16, -2), 0)
    p.outline()
    for y in (19, 24, 29): p.box(5, y, 11, y + 2, 3)
    if bite: p.dots(3, (4, 4), (6, 6), (9, 6), (11, 4), (3, 3), (12, 3))
    else: p.box(4, 4, 12, 5, 1); p.dots(3, (5, 5), (7, 5), (9, 5), (11, 5))
    eyes(p, 4, 8, 5, 4); return p.rows()
def fish(step):                                                        # drawn looking left, turned round at the end
    p = Pic(16, 16); p.ell(7, 8, 5.6, 4.6); p.tri((10, 8), (15, 3 + step), (15, 13 - step)); p.tri((5, 4), (9, 1), (10, 5), 3); p.outline()
    p.box(3, 6, 5, 9, 3); p.box(3, 7, 4, 9, 1); p.ell(8.5, 9.5, 1.8, 1.4, 3); p.dots(1, (1, 10), (2, 10)); p.a = p.a[:, ::-1]; return p.rows()
def jelly(step):
    p = Pic(16, 16); p.ell(8, 7, 5.8, 5.4); p.a[9:] = 0
    for i, x in enumerate((3, 6, 9, 12)): p.box(x, 8, x + 1 + (x < 9), 14 - (i + step) % 2 * 2)
    p.outline(); eyes(p, 5, 5, 4, 3); p.dots(3, (4, 3), (5, 2)); return p.rows()
def bee():                                                             # shot from the launchers (drawn looking left, turned round)
    p = Pic(16, 16); p.ell(7, 9, 5.8, 4); p.tri((12, 7), (15.5, 9), (12, 11)); p.outline()
    p.box(7, 5, 8, 13, 1); p.box(10, 6, 11, 12, 1); q = Pic(16, 16); q.ell(8, 3, 3.6, 2.2, 3).outline(); p.on(q)
    p.box(3, 7, 5, 10, 3); p.box(3, 8, 4, 10, 1); p.dots(1, (2, 6), (4, 6)); p.a = p.a[:, ::-1]; return p.rows()
def ember():
    p = Pic(16, 16); p.ell(8, 10, 4.4, 4.4); p.tri((4, 9), (8, 1), (12, 9)); p.outline(); p.ell(8, 11.5, 2.4, 2.6, 3); p.dots(1, (6, 9), (9, 9), (6, 8), (9, 8)); return p.rows()
def mole(throw):                                                       # the thrower: goggles and a yellow apron
    p = Pic(16, 32); p.ell(8, 12, 5.6, 5.4); p.ell(8, 22, 5.6, 7); p.box(3, 28, 7, 31); p.box(9, 28, 13, 31); p.ell(13, 13, 2, 1.6)
    if throw: p.box(1, 10, 4, 20)
    else: p.box(1, 18, 4, 25)
    p.outline(); p.ell(8.5, 23, 3, 4, 3)
    p.box(3, 9, 14, 10, 1); p.ell(6.5, 11, 2, 2, 3); p.ell(11, 11, 2, 2, 3); p.dots(1, (6, 10), (6, 11), (11, 10), (11, 11), (14, 12), (14, 13)); p.box(7, 15, 11, 16, 1); return p.rows()
def pilot():                                                           # a chick on a cloud
    p = Pic(16, 32); p.ell(8, 15, 5, 5); p.tri((6, 11), (8, 6), (10, 11)); p.outline(); eyes(p, 6, 13, 4, 3); p.box(8, 17, 11, 18, 1)
    c = Pic(16, 32); c.ell(4, 25, 3.4, 3.4, 3); c.ell(8, 23.5, 4, 4, 3); c.ell(12, 25, 3.2, 3.4, 3); c.box(2, 25, 14, 30, 3); c.outline(); c.box(5, 28, 11, 29, 2); return p.on(c).rows()
def bell():                                                            # drops: a great brass bell with a temper
    p = Pic(32, 32); p.box(13, 1, 19, 5); p.ell(16, 13, 10, 10); p.box(6, 13, 26, 23); p.box(3, 22, 29, 27); p.ell(16, 28, 3, 2.6); p.outline()
    p.box(4, 23, 28, 24, 3); p.box(9, 7, 11, 18, 3)
    p.tri((8, 10), (14, 14), (8, 13), 1); p.tri((24, 10), (18, 14), (24, 13), 1); p.box(10, 14, 14, 18, 3); p.box(18, 14, 22, 18, 3); p.box(12, 15, 14, 18, 1); p.box(18, 15, 20, 18, 1)
    p.box(11, 20, 21, 21, 1); p.dots(1, (11, 21), (20, 21)); return p.rows()
def wisp():                                                            # creeps up when nobody looks
    p = Pic(16, 16); p.ell(8.5, 9, 5.6, 5); p.tri((3, 9), (2, 1), (9, 5)); p.tri((6, 5), (9, 0), (12, 6)); p.outline()
    eyes(p, 6, 6, 4, 4); p.ell(9, 12, 2, 1.2, 1); p.dots(3, (9, 12)); return p.rows()
def king():                                                            # the boss: King Grumble, a toad with a crown
    p = Pic(32, 48); p.ell(16, 33, 13.5, 11.5); p.ell(16, 20, 11, 9); p.ell(9, 12.5, 4, 4); p.ell(23, 12.5, 4, 4)
    p.ell(6, 43, 5, 3.6); p.ell(26, 43, 5, 3.6); p.outline()
    p.ell(16, 36, 8.4, 7.4, 3)
    for y in (33, 37, 41): p.box(10, y, 22, y + 1, 2)
    for x in (9, 23): p.ell(x, 12.5, 2.8, 2.8, 3); p.box(x, 12, x + 2, 15, 1)
    p.box(7, 9, 12, 10, 1); p.box(20, 9, 25, 10, 1); p.box(7, 22, 25, 23, 1); p.dots(1, (6, 21), (25, 21)); p.tri((10, 23), (13, 23), (11.5, 27), 3); p.tri((19, 23), (22, 23), (20.5, 27), 3)
    for x, y in ((6, 28), (25, 29), (24, 26), (7, 31)): p.ell(x, y, 1.3, 1.3, 1)
    c = Pic(32, 48); c.box(12, 5, 20, 10, 3); c.tri((11, 6), (11, 0), (15, 6), 3); c.tri((13, 6), (16, -1), (19, 6), 3); c.tri((17, 6), (21, 0), (21, 6), 3); c.outline(); c.dots(1, (13, 8), (16, 8), (18, 8)); return p.on(c).rows()
# ------------------------------------------------------------------ good things
def honey():                                                           # grow
    p = Pic(16, 16); p.ell(8, 10, 5.6, 5); p.box(4, 3, 12, 6, 3); p.outline(); p.box(4, 9, 12, 13, 3); p.dots(1, (6, 10), (9, 10), (6, 11), (9, 11), (7, 12), (8, 12)); p.dots(2, (5, 6), (6, 6), (6, 7), (10, 6)); return p.rows()
def pepper():                                                          # fire
    p = Pic(16, 16); p.ell(7, 8, 4.4, 4.6); p.tri((6, 9), (13, 9), (13, 15)); p.tri((5, 8), (11, 7), (12, 14)); p.outline(); p.box(6, 1, 8, 4, 3); p.box(4, 3, 10, 4, 3); p.dots(3, (5, 6), (5, 7), (5, 8)); p.dots(1, (7, 7), (9, 7), (7, 8), (9, 8)); return p.rows()
def sun():                                                             # cannot be hurt
    p = Pic(16, 16); a = np.arctan2(p.y - 8, p.x - 8); q = np.hypot(p.x - 8, p.y - 8); p.put(q < 5.2 + 1.9 * (np.cos(a * 8) > .1), 2); p.outline(); p.ell(8, 8, 4, 4, 3); p.dots(1, (6, 7), (9, 7), (6, 6), (9, 6), (6, 9), (7, 10), (8, 10), (9, 9)); return p.rows()
def clover():                                                          # one more life
    p = Pic(16, 16)
    for x, y in ((5, 5), (11, 5), (5, 10), (11, 10)): p.ell(x, y, 3, 2.7)
    p.box(7, 7, 9, 15); p.outline(); p.dots(3, (4, 4), (10, 4), (4, 9), (10, 9)); p.dots(1, (7, 7), (8, 7), (7, 8), (8, 8)); return p.rows()
def badberry():
    p = Pic(16, 16); p.ell(8, 9.5, 5.4, 5); p.outline(); p.box(7, 1, 8, 5, 1); p.box(8, 2, 11, 4, 3); p.ell(6, 9, 1.4, 1.6, 3); p.ell(10.5, 9, 1.4, 1.6, 3); p.box(6, 12, 11, 13, 3); return p.rows()
def sprout():
    p = Pic(16, 16); p.ell(4.5, 5, 3.4, 2.6); p.ell(11.5, 5, 3.4, 2.6); p.box(7, 5, 9, 16); p.outline(); p.dots(3, (3, 4), (11, 4), (4, 4), (12, 4)); return p.rows()

Y, V, O, G = 2, 3, 0, 1               # the sprite palettes: yellow, violet, Pip's orange, the second fox's green
PALETTES = {O: [0x0F, 0x27, 0x30], G: [0x0F, 0x2A, 0x30], Y: [0x0F, 0x28, 0x30], V: [0x0F, 0x14, 0x28]}
SPRITES = {
    "GOOMBA1": (gumdrop(0), V), "GOOMBA2": (gumdrop(1), V), "GOOMBA_FLAT": (gum_flat(), V), "WING1": (winged(0), V), "WING2": (winged(1), V),
    "KOOPA1": (snail(0), V), "KOOPA2": (snail(1), V), "SHELL": (shell(), V), 
    "PKOOPA1": (snail(0, False, 1), V), "PKOOPA2": (snail(0, False, 2), V), "SPINY1": (prickle(0), Y), "SPINY2": (prickle(1), Y), "BUZZY1": (crab(0), V), "BUZZY2": (crab(1), V),
    "PIRANHA1": (nibbler(False), Y), "PIRANHA2": (nibbler(True), Y), "CHEEP1": (fish(0), Y), "CHEEP2": (fish(1), Y), "BLOOPER1": (jelly(0), V), "BLOOPER2": (jelly(1), V),
    "BULLET": (bee(), Y), "PODOBOO": (ember(), O), "BRO1": (mole(False), V), "BRO2": (mole(True), V), "LAKITU": (pilot(), Y), "THWOMP": (bell(), Y), "BOO": (wisp(), V), "BOSS1": (king(), V),
    "MUSH": (honey(), Y), "FLOWER": (pepper(), O), "STAR": (sun(), Y), "ONEUP": (clover(), G), "POISON": (badberry(), V), "VINEHEAD": (sprout(), G), "FLAG": (pennant(), G)}
SMALL = {
    "BALL": (["..1111..", ".122221.", "12333221", "12332221", "12322221", "12222221", ".122221.", "..1111.."], O), "SPARK": (["...3....", ".3.3.3..", "..333...", "3333333.", "..333...", ".3.3.3..", "...3....", "........"], Y),
    "HAMMER": ([".11..11.", "1331133 1".replace(" ", "")[:8], "13311331", ".133331.", "..1331..", "..1331..", "..1331..", "...11..."], Y), "PLAT": (["11111111", "13333331", "12222221", "11111111", ".1....1.", "..1..1..", "...11...", "........"], Y),
    "BRICKBIT": (["........", ".11111..", ".12231..", ".12221..", ".11111..", "........", "........", "........"], O), "COINSM": (["..1111..", ".122321.", ".122321.", ".122321.", ".122321.", ".122321.", ".122321.", "..1111.."], Y),
    "MASK": (["1" * 8] * 8, Y), "CURSOR": (["1111111.", "1333331.", "1311111.", "131.....", "131.....", "131.....", "111.....", "........"], O)}
def apply(s):
    for n, p in PALETTES.items(): s.set_sprite_palette(n, p)
    s.set_hero_colours(0, [0x0F, 0x15], fire=True); s.set_hero_colours(1, [0x0F, 0x1C], fire=True)
    for f in s.m["sprites"]["hero"]["frames"]: s.set_hero(f, fox(f, True), fox(f, False))
    hogs = {n: (noirs(s, n), V) for n in ("KOOPAR1", "KOOPAR2")}                                # noir's hedgehog, in the sun: purple spines, a yellow face
    for n in SPRITES: w, h = s.sprite_size(n); s.set_sprite(n, [[0] * w] * h)                # room first
    for n, (pic, pal) in {**SPRITES, **hogs}.items(): s.set_sprite(n, pic, pal)
    for n, (pic, pal) in SMALL.items(): s.set_small(n, pic, pal)
