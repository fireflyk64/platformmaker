"""A backdrop for each of the 30 themes of the Sunny skin.  Colours of a picture: 0 the sky (or wall), 1..3 as in THEMES."""
import numpy as np
from concurrent.futures import ProcessPoolExecutor
from scipy.ndimage import gaussian_filter
BAYER = (np.array([[0, 8, 2, 10], [12, 4, 14, 6], [3, 11, 1, 9], [15, 7, 13, 5]]) + .5) / 16
def noise(w, h, size, seed):
    """smooth noise that joins up with itself, about -1..1"""
    a = gaussian_filter(np.random.default_rng(seed).normal(size=(h, w)), size, mode="wrap"); return a / (abs(a).max() + 1e-9)
def crown(w, h, seed):
    """a leafy tree top lit from the upper left: -1 outside, else how light it is, 0..2"""
    y, x = np.mgrid[0:h, 0:w] + .5; r = np.random.default_rng(seed); out = np.full((h, w), -1.); R = max(2.6, min(w, h) * .2)
    spots = [(w / 2 + np.cos(a) * (w / 2 - R) * q, h / 2 + np.sin(a) * (h / 2 - R) * q) for q, n in ((1, 9), (.55, 6), (0, 1)) for a in np.arange(n) * 2 * np.pi / n + r.uniform(0, 1)]
    for cx, cy in sorted(spots, key=lambda p: -p[1]):                   # a heap of round clumps of leaves, the lowest first
        d = np.hypot(x - cx, y - cy) / (R * r.uniform(1.0, 1.25)); m = d < 1
        l = 1.25 - 1.5 * ((x - cx) * .45 + (y - cy) * .8) / R * .8 - 1.15 * (cy / h - .42) - .5 * (cx / w - .5); out[m] = np.clip(l, 0, 2)[m]
    return out
def pine(w, h, seed):
    """a fir: boughs in layers"""
    y, x = np.mgrid[0:h, 0:w] + .5; r = np.random.default_rng(seed); out = np.full((h, w), -1.); c = w / 2; n = max(3, h // 7); out[(np.abs(x - c) < 1.2) & (y > h - 5)] = 0
    for k in range(n):
        y0 = k * (h - 4) / n * .92; y1 = y0 + (h - 4) / n * 1.5; hw = (k + 1.4) / (n + .4) * w / 2; d = (y - y0) / (y1 - y0); m = (d > 0) & (d < 1) & (np.abs(x - c) < d * hw + r.uniform(-.5, .5, (h, w))) & (y < h - 3)
        out[m] = np.clip(1.5 - (x - c) / hw * .8 - d * 1.3, 0, 2)[m]
    return out
class Scene:
    """a picture that joins up with itself left and right; light comes from the upper left"""
    def __init__(s, w, h, seed=1):
        s.w, s.h = w * 16, h * 16; s.a = np.zeros((s.h, s.w), int); s.y, s.x = np.mgrid[0:s.h, 0:s.w] + .5; s.r = np.random.default_rng(seed)
        s.b = np.tile(BAYER, (s.h // 4, s.w // 4))
    def dx(s, cx): return (s.x - cx + s.w / 2) % s.w - s.w / 2
    def put(s, m, v): s.a[m] = v; return m
    def ell(s, cx, cy, rx, ry, v): return s.put((s.dx(cx) / rx) ** 2 + ((s.y - cy) / ry) ** 2 <= 1, v)
    def box(s, x0, y0, x1, y1, v): return s.put((np.abs(s.dx((x0 + x1) / 2)) < (x1 - x0) / 2) & (s.y > y0) & (s.y < y1), v)
    def tone(s, m, t, ramp, steps=4):
        """fill with a tone between the colours of ramp (dark to light), mixed by a fine regular pattern"""
        t = np.broadcast_to(np.clip(np.round(t * steps) / steps, 0, len(ramp) - 1), s.a.shape); i = np.clip(np.floor(t + s.b).astype(int), 0, len(ramp) - 1); s.a[m] = np.array(ramp)[i][m]; return m
    def stamp(s, t, x, y, ramp, flat=False):
        """put a small lit picture (see crown) with its top left at x, y"""
        h, w = t.shape
        for j in range(h):
            if not 0 <= y + j < s.h: continue
            for i in range(w):
                if t[j, i] >= 0: X = (x + i) % s.w; s.a[y + j, X] = ramp[min(len(ramp) - 1, int(t[j, i] * (len(ramp) - 1) / 2 + .5 if flat else t[j, i] * (len(ramp) - 1) / 2 + BAYER[(y + j) % 4, X % 4]))]
    def cloud(s, cx, cy, size=1.0, seed=0, ramp=(0, 3)):
        """a heap of round puffs, bright above, fading into the sky below"""
        r = np.random.default_rng(seed + 50); W = 46 * size; z = np.full(s.a.shape, -1e9); l = np.zeros(s.a.shape); inside = np.zeros(s.a.shape, bool)
        for k in range(15):
            u = r.uniform(-1, 1); R = (15 - 7 * abs(u)) * size * r.uniform(.75, 1.1); px, py = cx + u * W, cy - r.uniform(0, 1) ** 1.3 * (1 - u * u) * 22 * size - R * .25
            X = s.dx(px); Y = s.y - py; d = (X * X + Y * Y) / R ** 2; m = d < 1; hz = np.sqrt(np.clip(1 - d, 0, 1)) * R; n = m & (hz > z); z[n] = hz[n]; l[n] = ((-.35 * X - .8 * Y) / R + .55 * np.sqrt(np.clip(1 - d, 0, 1)))[n]; inside |= m
        inside &= s.y < cy + 5 * size
        t = 1.02 + .42 * l - np.clip((s.y - cy + 9 * size) / (17 * size), 0, 1) * .62; s.tone(inside, t * (len(ramp) - 1), ramp)
    def ridge(s, base, amp, seed, k=(1, 2, 3, 5)):
        """the height of a skyline over the ground at every x"""
        r = np.random.default_rng(seed); x = np.arange(s.w) + .5; v = sum(r.uniform(.5, 1) / (1 + i) * np.sin(2 * np.pi * (f * x / s.w + r.uniform())) for i, f in enumerate(k)); return s.h - base - amp * v / 1.5
    def slope(s, top, ramp, lo=.3, hi=1.7, grain=.3, depth=70, seed=3):
        """rolling ground under a skyline: bright where it faces the light, darker in the folds"""
        m = s.y > top[None]; g = np.gradient(gaussian_filter(top, 6, mode="wrap")); d = s.y - top[None]; n = noise(s.w, s.h, (5, 16), seed)
        t = (lo + hi) / 2 + (hi - lo) * (.9 * g[None] * np.exp(-d / depth) + .5 - np.clip(d / depth, 0, 1.3) * .75) + grain * n; s.tone(m, t, ramp); return m
    def woods(s, top, rows, ramp, seed=1, size=16, gap=0.0, sink=0):
        """trees standing in rows along a skyline, the far ones behind"""
        r = np.random.default_rng(seed); kinds = [crown(size, size + 2 * (i % 2), seed * 10 + i) for i in range(3)]
        for j in range(rows):
            for x in range((j % 2) * (size // 2), s.w, size):
                if r.random() < gap: continue
                y = int(top[int(x + size / 2) % s.w] // 8 * 8 + j * 8 - size // 2 + sink); s.stamp(kinds[r.integers(3)], x, y, ramp)
    def pines(s, top, rows, ramp, seed=1, w=16, h=32, gap=.1):
        r = np.random.default_rng(seed); K = [pine(w, h, seed + i) for i in range(2)]
        for j in range(rows):
            for x in range((j % 2) * (w // 2), s.w, w):
                if r.random() > gap: s.stamp(K[r.integers(2)], x, int(top[(x + w // 2) % s.w] // 8 * 8 + j * 8 - h + 12), ramp)
    def peak(s, cx, H, steep, ramp, snow=0, seed=1, white=3):
        """a mountain: side ridges run down from the top, each with a lit and a shaded face"""
        n = noise(s.w, s.h, (10, 3), seed); n2 = noise(s.w, s.h, (3, 2), seed + 1); d = s.y - (s.h - H); X = s.dx(cx)
        m = d > np.abs(X) * steep + 6 * noise(s.w, 1, (0, 4), seed + 2) * np.clip(np.abs(X) / 30, 0, 1); X = X - (12 * np.sin(d / 19 + seed) + 7 * np.sin(d / 8.) * np.clip(d / 60, 0, 1)) * np.clip(d / 40, 0, 1)
        side = np.sin(X / np.maximum(d, 6) * steep * 9 + 2.2 * n + seed); s.tone(m, (1 - .6 * np.tanh(X / 5) - .55 * side + .45 * n2) * (len(ramp) - 1) / 2, ramp)
        if snow: s.tone(m & (d < snow + 16 * side + 18 * n), np.where(X < 0, 2., .95) - .3 * side, (ramp[0], ramp[1], white))
        return m
    def stars(s, n, top, bottom, v=3):
        for _ in range(n):
            x, y = s.r.integers(0, s.w // 8) * 8, s.r.integers(top // 8, bottom // 8) * 8
            if not s.a[y:y + 8, x:x + 8].any():
                s.a[y + 3, x + 3] = v
                if s.r.random() < .25: s.a[y + 2:y + 5, x + 3] = v; s.a[y + 3, x + 2:x + 5] = v
    def tree(s, cx, base, ramp, trunk, w=40, h=36, seed=5, tall=18):
        """one big tree close by"""
        for o in (-1, 0, 1): s.box(cx - 3 + o, base - tall - 8, cx + 3 + o, base, trunk)
        for side in (-1, 1): s.put((np.abs(s.dx(cx + side * (base - tall - 2 - s.y) * .8)) < 1.6) & (s.y > base - tall - 12) & (s.y < base - tall + 2), trunk)
        s.stamp(crown(w, h, seed), int(cx - w / 2), int(base - tall - h + 4), ramp)
    def stones(s, m, t, ramp, bw=16, bh=8, seed=2, joint=.7, vary=.35):
        """masonry: courses of stone, each block its own shade, the joints dark and the top edges catching the light"""
        r = np.random.default_rng(seed); row = (s.y // bh).astype(int); X = s.x + (row % 2) * bw / 2; col = (X // bw).astype(int); tab = r.uniform(-vary, vary, (4, 4)); v = tab[row % 4, col % (4 if bw > 8 else 4)]
        fy, fx = s.y % bh, X % bw; v = np.where((fy < 1) | (fx < 1), -joint, np.where((fy < 2) | (fx < 2), v + .25, v)); s.tone(m, t + v, ramp); return m
    def tower(s, cx, w, top, base, ramp, roof=None, roof_h=0, bw=16, cap=True):
        """a round tower: parapet on brackets or a pointed roof, arrow slits"""
        u = s.dx(cx) / (w / 2); k = np.sqrt(np.clip(1 - u * u, 0, 1)); l = np.clip(-.62 * u + .78 * k, 0, 1); n = len(ramp) - 1
        s.stones((np.abs(u) < 1) & (s.y > top) & (s.y < base), l * n * 1.02 + .05, ramp, bw)
        if cap:
            W = w / 2 + 4; q = s.dx(cx) / W; kk = np.clip(-.62 * q + .78 * np.sqrt(np.clip(1 - q * q, 0, 1)), 0, 1) * n
            s.tone((np.abs(q) < 1) & (s.y > top) & (s.y < top + 10), kk + .2, ramp); s.tone((np.abs(q) < 1) & (s.y > top + 10) & (s.y < top + 13) & (np.abs(u) < 1.0), 0 * kk, ramp)
            s.put((np.abs(q) < 1) & (s.y > top + 9) & (s.y < top + 12) & (s.x % 8 < 4), ramp[0])
            s.tone((np.abs(q) < 1) & (s.y > top - 8) & (s.y < top) & ((s.dx(cx) + W) % 12 < 7), kk + .1, ramp)
        if roof:
            W = w / 2 + 5; d = s.y - (top - roof_h); hw = np.clip(d, 0, 999) * W / roof_h * (1 - .18 * np.sin(np.clip(d / roof_h, 0, 1) * np.pi)); m = (d > 0) & (s.y < top + 1) & (np.abs(s.dx(cx)) < hw); q = np.where(hw > 0, s.dx(cx) / np.maximum(hw, .1), 0)
            s.tone(m, np.clip(.62 - .75 * q, 0, 1) * (len(roof) - 1) - .35 * ((s.y % 4) < 1), roof)
        s.slit(cx - 1, top + 26, ramp)
    def slit(s, cx, y, ramp, h=10, w=2): s.box(cx - w, y, cx + w, y + h, ramp[0]); s.box(cx - w - 1, y + h, cx + w + 1, y + h + 1, ramp[-1])
    def wall(s, x0, x1, top, base, ramp, t=1.2):
        """a straight wall with battlements and the shadow they throw"""
        m = (np.abs(s.dx((x0 + x1) / 2)) < (x1 - x0) / 2); s.stones(m & (s.y > top) & (s.y < base), t - .9 * np.clip((s.y - base + 40) / 40, 0, 1), ramp)
        s.tone(m & (s.y > top - 8) & (s.y < top + 1) & (s.x % 16 < 9), t + .5, ramp); s.put(m & (s.y > top + 6) & (s.y < top + 8), ramp[0]); s.tone(m & (s.y > top) & (s.y < top + 6), t + .4, ramp)
# ------------------------------------------------------------------ out of doors
def sky(s, *cs, ramp=(0, 3)):
    for k, (x, y, z) in enumerate(cs): s.cloud(x, y, z, k + 1, ramp)
def classic(w, h):                                                      # all of it low: the title's menu is written over this one
    s = Scene(w, h, 1); b = s.h; sky(s, (70, 70, 1.1), (330, 100, 1.2), (215, 150, .8), (222, 262, .6), (330, 268, 1.0), (452, 300, .8))
    s.slope(s.ridge(96, 26, 33), (0, 1), .1, .45, .1, 60); s.slope(s.ridge(56, 9, 21), (0, 1), .1, .6, .1, 40); t = s.ridge(40, 9, 24); s.slope(t, (2, 1), .4, 1.2, .3, 50); s.woods(t, 1, (2, 2, 1), 3, 16, .55, 4); s.woods(s.ridge(6, 5, 29), 3, (2, 2, 1), 7, 24, .2); return s
def hills(w, h):
    s = Scene(w, h, 2); b = s.h; sky(s, (70, 80, 1.0), (350, 66, 1.15), (215, 120, .8), (470, 130, .7))
    s.slope(s.ridge(142, 24, 21), (0, 1), .1, .6, .1, 60); t = s.ridge(106, 22, 23); s.slope(t, (2, 1), .5, 1.25, .25, 70); s.woods(t, 1, (2, 2, 1), 3, 16, .6, 4)
    t = s.ridge(62, 16, 26); s.slope(t, (2, 1), .3, 1.1, .35, 60); s.woods(t, 2, (2, 2, 1), 6, 16, .5); s.woods(s.ridge(14, 6, 29), 3, (2, 2, 1), 7, 24, .1)
    for x in (56, 312): s.tree(x, b - 16, (2, 2, 1), 2, 48, 40, 2, 26)
    return s
def skyhills(w, h):
    s = Scene(w, h, 3); sky(s, (50, 70, 1.0), (310, 54, 1.1), (190, 130, .9), (440, 150, 1.0), (90, 360, 1.3), (230, 372, 1.2), (350, 362, 1.3), (480, 374, 1.2))
    for x, y, r in ((112, 240, 48), (272, 288, 64), (432, 232, 48)):                        # islands in the air
        d = s.y - y; e = 5 * noise(s.w, s.h, (5, 2), 31); m = (d > 0) & (np.abs(s.dx(x)) < r - np.clip(d, 0, 99) ** 1.15 * .62 + e); s.tone(m, .9 - .9 * s.dx(x) / r + .8 * np.sin(s.dx(x) / 4. + e), (2, 2, 2, 1))
        s.tone((d > -4 - e * .3) & (d < 7 + 3 * np.sin(s.x / 3.)) & (np.abs(s.dx(x)) < r + 2), 1.1 - d / 12, (2, 1)); s.tree(x - 8, y, (2, 1, 1), 2, 32, 32, 2, 12); s.stamp(crown(16, 16, 4), x + 16, y - 12, (2, 1, 1))
    return s
def castle3(s, cx, B, R, G):
    """a castle seen from outside: R the stone's colours, G the roofs'"""
    s.tower(cx + 8, 32, B - 204, B, R, G, 52); s.tower(cx - 48, 32, B - 156, B, R, G, 44); s.tower(cx + 64, 32, B - 140, B, R, G, 44); s.wall(cx - 48, cx + 64, B - 104, B, R, 1.35)
    s.tower(cx - 80, 32, B - 108, B, R); s.tower(cx + 96, 32, B - 108, B, R); s.tower(cx - 16, 24, B - 84, B, R, bw=8); s.tower(cx + 32, 24, B - 84, B, R, bw=8); s.wall(cx - 8, cx + 24, B - 70, B, R, 1.3)
    g = cx + 8; m = ((s.dx(g) / 10) ** 2 + ((s.y - (B - 28)) / 16) ** 2 < 1) | ((np.abs(s.dx(g)) < 10) & (s.y > B - 28) & (s.y < B)); s.put(m, 2); s.put(m & ((s.x % 4 < 1) | (s.y % 6 < 1)), 1)
    for x in (cx - 44, cx + 56): s.slit(x, B - 78, R, 12)
    for x, y in ((cx + 8, B - 256), (cx - 48, B - 200), (cx + 64, B - 184)): s.box(x - 1, y - 14, x + 1, y + 2, 2); s.put((s.dx(x) > 1) & (s.dx(x) < 15 - np.abs(s.y - y + 9) * 1.2) & (np.abs(s.y - y + 9) < 5), 3)
def garden(w, h):
    s = Scene(w, h, 4); b = s.h; sky(s, (40, 76, .9), (330, 70, 1.15), (232, 130, .7), (460, 150, .8)); s.slope(s.ridge(104, 18, 5), (0, 1), .1, .6, .1, 60)
    t = s.ridge(72, 14, 8); s.slope(t, (2, 1), .5, 1.2, .25); s.woods(t, 1, (2, 2, 1), 3, 16, .6, 4); castle3(s, 136, b - 32, (2, 1, 3), (2, 2, 1)); s.woods(s.ridge(28, 5, 14), 4, (2, 2, 1), 4, 24, .1); return s
def mountain(w, h):
    s = Scene(w, h, 5); sky(s, (120, 70, 1.0), (380, 60, 1.2)); s.peak(70, 220, 1.0, (0, 1), 0, 3); s.peak(440, 210, 1.0, (0, 1), 0, 8); s.peak(230, 300, 1.15, (2, 1, 1), 88, 11); s.peak(10, 200, 1.1, (2, 1, 1), 44, 15); s.peak(400, 250, 1.2, (2, 1, 1), 64, 19)
    t = s.ridge(50, 14, 31); s.slope(t, (2, 2, 1), .2, 1.0, .3); s.pines(t, 3, (2, 2, 1), 8); return s
def clouds(w, h):
    s = Scene(w, h, 6); sky(s, (60, 80, 1.1), (330, 64, 1.3), (200, 130, .8), (450, 160, 1.0), (100, 220, 1.2), (290, 230, .9))
    for k, (x, y, z) in enumerate(((20, 356, 1.9), (150, 340, 1.7), (270, 360, 1.9), (400, 342, 1.8))): s.cloud(x, y, z, 11 + k, (1, 3))
    for k, x in enumerate((70, 200, 330, 470)): s.cloud(x, 404, 2.1, 21 + k, (0, 3, 3)); 
    s.put(s.y > 402, 3); return s
def forest(w, h):
    s = Scene(w, h, 7); b = s.h; full = lambda y: np.full(s.w, float(y)); s.tone(s.y > 120, .12 + 0 * s.y, (0, 1))
    for x in range(24, 512, 64): s.tone((np.abs(s.dx(x)) < 4) & (s.y < b - 20), .55 + 0 * s.y, (0, 1))
    s.woods(s.ridge(70, 10, 41), 4, (1, 1, 0), 5, 24); n = noise(s.w, s.h, (12, 1), 9)
    for x, W in ((40, 9), (168, 12), (296, 9), (424, 12)): s.tone(np.abs(s.dx(x)) < W + 12 * np.clip((s.y - b + 60) / 40, 0, 1) ** 2, 1.4 - 1.3 * (s.dx(x) / W + 1) / 2 + .5 * n, (2, 1))
    s.woods(full(-16) + s.ridge(0, 8, 3) - s.h, 10, (2, 2, 1), 12, 32)
    s.woods(s.ridge(26, 6, 44), 4, (2, 2, 1), 13, 16); return s
def desert(w, h):
    s = Scene(w, h, 8); b = s.h; s.ell(420, 80, 22, 22, 3); s.slope(s.ridge(96, 10, 5), (0, 1), .3, .9, .1, 40)
    for x, H in ((110, 190), (330, 150), (226, 110)):                                       # pyramids: courses of stone, one side in the sun
        d = s.y - (b - H); m = (np.abs(s.dx(x)) < d * 1.0) & (d > 0); lit = s.dx(x) < d * .22; s.tone(m, np.where(lit, 1.75, .35) - .55 * ((s.y % 8) < 1) - .35 * (((s.x + (s.y // 8 % 2) * 8) % 16) < 1) + .2 * noise(s.w, s.h, (3, 6), 4), (2, 1, 3))
    for base, a, sd in ((64, 12, 61), (30, 12, 66)): t = s.ridge(base, a, sd, (1, 2, 3)); s.tone(s.y > t[None], 1.5 - np.clip((s.y - t[None]) / 46, 0, 1) * 1.0 + 1.5 * np.gradient(t)[None] + .22 * np.sin((s.y - t[None] * .6) / 1.9 + 2 * noise(s.w, s.h, (4, 16), 7)), (2, 1, 3))
    return s
def snow(w, h):
    s = Scene(w, h, 9); b = s.h; sky(s, (90, 60, 1.0), (360, 70, 1.1)); s.peak(90, 230, 1.0, (1, 3), 0, 3); s.peak(350, 250, 1.1, (1, 3), 0, 8); s.peak(220, 180, .9, (1, 3), 0, 12)
    t = s.ridge(84, 12, 8); s.tone(s.y > t[None], .75 - np.clip((s.y - t[None]) / 50, 0, 1) * .5, (1, 3)); s.pines(t + 8, 2, (2, 2, 1, 3), 8, 16, 32, .25); t = s.ridge(38, 12, 12, (1, 2, 3)); s.tone(s.y > t[None], 1.15 - np.clip((s.y - t[None]) / 60, 0, 1) * .5 + 1.2 * np.gradient(t)[None], (1, 3))
    for x in (72, 280, 424): s.stamp(pine(40, 64, 5), x - 20, b - 88, (2, 2, 1, 3))
    return s
def night(w, h):
    s = Scene(w, h, 10); b = s.h; d = np.hypot(s.dx(376), s.y - 88); s.tone(d < 46, .5 - (d - 30) / 40, (0, 1)); s.tone(d < 28, 1.25 + 2.2 * np.minimum(0, noise(s.w, s.h, 5, 3) + .12), (1, 3)); s.stars(60, 32, b - 190)
    s.slope(s.ridge(150, 26, 21), (0, 1), .05, .55, .15, 50); t = s.ridge(104, 22, 23); s.slope(t, (2, 1), .1, .9, .25, 40); s.woods(t, 2, (2, 2, 1), 3, 16, .3, 4); s.woods(s.ridge(56, 16, 26), 7, (2, 2, 2, 1), 6, 24, .05); return s
def storm(w, h):
    s = Scene(w, h, 11); s.put((s.y > 60) & ((s.x + s.y * .5) % 32 < 1) & ((s.y + (s.x // 32) * 24) % 64 < 20), 3)
    for k, x in enumerate(range(0, 512, 64)): s.cloud(x + 10, 46 + 10 * (k % 2), 1.5, 30 + k % 2, (2, 2, 1))
    s.tone(s.y < 16, .6 + .5 * noise(s.w, s.h, (4, 10), 5), (2, 1)); return s
def waterfall(w, h):
    s = Scene(w, h, 12); b = s.h; sky(s, (70, 76, 1.0), (440, 70, 1.1)); s.slope(s.ridge(150, 20, 5), (0, 1), .1, .6, .1, 60); n = noise(s.w, s.h, (14, 3), 6); n2 = noise(s.w, s.h, (4, 2), 7); X = s.dx(256)
    m = (s.y > 112 + 8 * n[200][None]) & (np.abs(X) < 92 + (s.y - 110) * .3 + 14 * n); s.tone(m, .9 - .4 * np.tanh(X / 60) + 1.1 * np.sin(s.x / 5. + 5 * n) * .5 + .8 * n2, (2, 2, 1)); s.woods(np.where(np.abs(np.arange(s.w) - 256) < 88, 112., 999.), 2, (2, 2, 1), 3, 24, .1, 4)
    s.tone((np.abs(X) < 30 + 2 * np.sin(s.y / 9)) & (s.y > 112), .62 + .5 * np.sin(s.x * 2 * np.pi / 8 + 3 * n) + .25 * np.sin(s.y * 2 * np.pi / 32 + (s.x // 8) * 2.1), (0, 3)); s.woods(s.ridge(44, 10, 26), 8, (2, 2, 1), 6, 24, .1)
    for k, o in enumerate((-30, 0, 30)): s.cloud(256 + o, b - 40, .7, k, (0, 3))
    return s
def cavemouth(w, h):
    s = Scene(w, h, 13); sky(s, (110, 120, 1.0), (360, 110, 1.1)); s.slope(s.ridge(112, 18, 21), (0, 1), .1, .6, .1, 60); t = s.ridge(74, 16, 23); s.slope(t, (2, 1), .4, 1.2, .3, 60); s.woods(t, 1, (2, 2, 1), 3, 16, .5, 4); s.woods(s.ridge(18, 8, 29), 4, (2, 2, 1), 7, 24, .1)
    n = noise(s.w, s.h, (6, 4), 8); d = 44 + 14 * np.cos(s.x * 2 * np.pi / 128) + 22 * np.abs(np.sin(s.x * np.pi / 32)) ** 6 + 5 * n; s.tone(s.y < d, 1.3 - (s.y / d) * 1.1 + .8 * np.sin(s.x / 5. + 4 * n) * .6 + .3, (2, 2, 1)); return s
def volcano(w, h):
    s = Scene(w, h, 14); b = s.h; sky(s, (60, 60, 1.3), (250, 50, 1.1), ramp=(0, 2)); s.peak(260, 150, .8, (0, 2), 0, 5)
    for cx, H in ((140, 290), (400, 240)):
        for k, (ox, oy, z) in enumerate(((30, -46, 1.1), (14, -22, .9), (4, 2, .6))): s.cloud(cx + ox, b - H + 30 + oy, z, k + 3, (2, 1))
        m = s.peak(cx, H, .95, (2, 2, 1), 0, H); top = b - H + 30; s.a[(s.y < top) & m & (np.abs(s.dx(cx)) < 40)] = 0; d = s.y - top; s.tone((np.abs(s.dx(cx)) < 32) & (np.abs(d) < 3), 1. + 0 * d, (1, 3))
        for k, (o, L) in enumerate(((-12, 90), (6, 170), (20, 70))): c = s.dx(cx + o * (1 + d / 60)) - 5 * np.sin(d / 11 + k); s.put((np.abs(c) < 4) & (d > 0) & (d < L), 1); s.put((np.abs(c) < 2) & (d > 0) & (d < L), 3)
    s.slope(s.ridge(30, 10, 9), (2, 2, 1), .1, 1.0, .5); return s
def sea(w, h):
    s = Scene(w, h, 15); b = s.h; d = (s.x + s.y * .5) % 128; s.tone((d < 26) & (s.y < 260), .28 * (1 - s.y / 260) + 0 * d, (0, 3)); n = noise(s.w, s.h, (5, 5), 8); s.slope(s.ridge(120, 26, 5), (0, 1), .5, 1.0, .2, 60)
    t = s.ridge(56, 24, 9); s.tone(s.y > t[None], .5 + .9 * np.sin(s.x / 7. + 5 * n) * .5 - np.clip((s.y - t[None]) / 60, 0, 1) * .4 + .7 * n, (1, 2, 2))
    for x in range(20, 512, 48):                                                            # kelp: a stalk with leaves either side
        T = b - 60 - (x * 7 % 5) * 22; c = s.dx(x) - 5 * np.sin(s.y / 14 + x); s.put((np.abs(c) < 1.6) & (s.y > T), 2); L = (s.y % 16) / 16; k = np.where((s.y // 16) % 2 < 1, 1, -1); s.put((c * k > 0) & (c * k < 9 * np.sin(np.pi * L) ** .7) & (np.abs(c * k - L * 9) < 3.4) & (s.y > T + 4), 2)
    for x, y in ((60, 110), (64, 92), (180, 190), (186, 170), (300, 90), (306, 130), (420, 200), (424, 182), (480, 80)): q = np.hypot(s.dx(x), s.y - y); s.put((q < 5) & (q > 3.8), 3); s.put(np.hypot(s.dx(x - 2), s.y - y + 2) < 1.2, 3)
    return s
def airship(w, h): s = Scene(w, h, 28); sky(s, (60, 74, 1.1), (190, 130, 1.0), (70, 196, .8)); return s
# ------------------------------------------------------------------ indoors and underground
def cave(w, h):
    s = Scene(w, h, 16); z = np.full(s.a.shape, 99.); e = z.copy(); who = np.zeros(s.a.shape); r = s.r
    for k in range(9):                                                  # boulders: each stone nearest to its own middle
        px, py = r.uniform(0, 64, 2); X = (s.x - px + 32) % 64 - 32; Y = (s.y - py + 32) % 64 - 32; q = np.hypot(X, Y * 1.25); m = q < z; e = np.where(m, z, np.minimum(e, q)); who = np.where(m, -.5 * X / 14 - .8 * Y / 14, who); z = np.where(m, q, z)
    s.tone(s.y > 0, np.where(e - z < 1.6, 0, 1.15 + .75 * who + .25 * noise(64, 64, 2, 5)), (2, 0, 1)); return s
def castle(w, h):
    """a great hall: round pillars under arches, tall windows with the sun coming in, torches and banners"""
    s = Scene(w, h, 17); R = (0, 2, 1); s.stones(s.y > 0, .78 + 0 * s.y, R, 32, 16, 3, .78, .22)
    for f in (0, 216):                                                  # two floors, the same
        Y = s.y - f; on = (Y >= 0) & (Y < 216)
        for x in range(64, 512, 128):
            X = s.dx(x); win = lambda g: on & (((np.abs(X) < 20 - g) & (Y > 84) & (Y < 152 - g)) | ((X / (20 - g)) ** 2 + ((Y - 84) / (28 - g)) ** 2 < 1) & (Y <= 84)); s.tone(win(-5), 1.9 - .5 * (X > 0) - .6 * ((Y % 16) < 1), R); s.put(win(0), 0)
            s.tone(win(2), 1.1 - np.clip((Y - 60) / 90, 0, 1) * .25, (1, 3)); s.put(win(0) & ((np.abs(X) < 1) | (np.abs(Y - 84) < 1) | (np.abs(Y - 118) < 1)), 0); s.put(win(2) & ((np.abs(np.abs(X) - 9) < .6)), 1)
            s.tone(on & (np.abs(X) < 29) & (Y > 152) & (Y < 159), 2 - (Y - 152) / 5, R)
        for x in range(0, 512, 128):
            X = s.dx(x); u = X / 14; l = np.clip(-.62 * u + .78 * np.sqrt(np.clip(1 - u * u, 0, 1)), 0, 1); s.tone(on & (np.abs(u) < 1) & (Y > 40), l * 2.1 - .5 * (Y % 48 < 1), R)
            for a, c, W in ((40, 48, 20), (48, 53, 17), (190, 200, 20)): s.tone(on & (np.abs(X) < W) & (Y > a) & (Y < c), 1.6 - X / W * .6 - (Y - a) / 14, R)
            s.box(x - 2, f + 112, x + 2, f + 128, 0); s.box(x - 5, f + 110, x + 5, f + 113, 0); q = s.dx(x) / (5.5 * np.clip((Y - 92) / 12, 0, 1) + .2); s.put(on & (np.abs(q) < 1) & (Y > 92) & (Y < 110), 3)
        for x in range(64, 512, 128):                                   # pointed arches from pillar to pillar
            X = s.dx(x); d = np.maximum(np.hypot(X - 14, Y - 62), np.hypot(X + 14, Y - 62)); m = on & (Y < 46) & (np.abs(X) < 64); k = np.floor(np.arctan2(Y - 62, X) * 8) % 2
            s.stones(m & (d > 66), 1.15 + 0 * Y, R, 16, 8, 4, .8, .2); s.tone(m & (d > 58) & (d <= 66), 2.0 - .55 * k - (d < 60) * .9, R); s.tone(m & (d > 54) & (d <= 58), .35 + 0 * Y, R)
        s.tone(on & (Y > 200) & (Y < 206), 2 - (Y - 200) / 8, R); s.stones(on & (Y > 206), .9 + 0 * Y, R, 16, 8, 5, .9, .2)
    return s
def ghost(w, h):
    s = Scene(w, h, 18); u = (s.x % 32 - 16) / 16; v = ((s.y + 16 * (s.x // 32 % 2)) % 32 - 16) / 16; q = np.abs(u) + np.abs(v); s.tone(s.y > 0, .06 + .3 * (np.abs(q - .8) < .13) + .3 * (q < .3), (0, 1)); s.tone((s.y > 250) & (s.y < 256), 1.8 - (s.y - 250) / 4, (2, 1)); s.tone(s.y > 256, .75 - .9 * ((s.x % 32 < 2) | (s.y % 64 < 2)) + .6 * ((s.x % 32 > 30) | (s.y % 64 > 62)), (0, 2, 1))
    for x in range(64, 512, 128):
        s.box(x - 22, 98, x + 22, 164, 1); s.box(x - 20, 164, x + 20, 167, 2); s.tone((np.abs(s.dx(x)) < 18) & (s.y > 102) & (s.y < 160), .9 - (s.y - 102) / 120, (1, 3)); s.box(x - 1, 100, x + 1, 160, 2); s.box(x - 18, 130, x + 18, 132, 2)
        c = np.abs(s.dx(x)); s.tone((c > 11 - (s.y - 96) * .05 + 3 * np.sin(s.y / 20)) & (c < 27) & (s.y > 92) & (s.y < 176), .9 + 1.0 * np.sin(c * 2 * np.pi / 8), (2, 1)); s.tone((c < 30) & (s.y > 88) & (s.y < 94), 1.3 - (s.y - 88) / 6, (2, 1))
    for x in range(0, 512, 128): s.ell(x, 130, 15, 20, 1); s.ell(x, 130, 12, 17, 2); s.ell(x, 130, 11, 16, 0); s.ell(x, 126, 5, 6, 2); s.ell(x - 1, 125, 3, 4, 1); s.put((s.dx(x) / 9) ** 2 + ((s.y - 143) / 9) ** 2 < np.where(s.y < 143, 1, 0), 2)
    return s
def fort(w, h): s = Scene(w, h, 19); s.stones(s.y > 0, 1.0 + 0 * s.y, (2, 0, 1), 64, 32, 3, 1.0, .2); s.tone((s.x % 64 > 60) | (s.y % 32 > 30), .6 + 0 * s.y, (2, 0)); return s
def dungeon(w, h):
    s = Scene(w, h, 20); R = (2, 0, 1); s.stones(s.y > 0, .85 + 0 * s.y, R, 32, 16, 3, .85, .2)
    for x in range(64, 512, 128):
        for y in (100, 260): s.stones((np.abs(s.dx(x)) < 20) & (s.y > y - 6) & (s.y < y + 50), 1.6 + 0 * s.y, R, 8, 8, 6); s.box(x - 14, y, x + 14, y + 44, 2); [s.tone((np.abs(s.dx(x + o)) < 2) & (s.y > y) & (s.y < y + 44), 1.2 - s.dx(x + o) / 2, R) for o in (-8, 0, 8)]
    for x in range(0, 512, 128): d = np.hypot(s.dx(x), (s.y - 140) * .9); s.tone(d < 30, 2.05 - d / 28 - .8 * ((s.y % 16 < 1) | ((s.x + (s.y // 16 % 2) * 16) % 32 < 1)), R); s.box(x - 2, 150, x + 2, 170, 2); s.box(x - 5, 148, x + 5, 151, 2); s.put((np.abs(s.dx(x)) < 5.5 * np.clip((s.y - 128) / 14, 0, 1)) & (s.y < 148), 3)
    return s
def sandbricks(w, h): s = Scene(w, h, 21); s.stones(s.y > 0, 1.0 + 0 * s.y, (2, 0, 1), 32, 16, 4, 1.0, .25); return s
def ice(w, h):                                                          # a wall of ice: facets, each turned its own way, with glints
    s = Scene(w, h, 30); T = s.w; z = np.full(s.a.shape, 999.); z2 = z.copy(); who = np.zeros(s.a.shape); r = s.r
    for k in range(11):
        px, py, g, t = r.uniform(0, T), r.uniform(0, s.h), r.uniform(.25, 1.25), r.uniform(0, 6.28); X = (s.x - px + T / 2) % T - T / 2; Y = (s.y - py + s.h / 2) % s.h - s.h / 2; q = np.abs(X + .5 * Y) + np.abs(Y) * .8; m = q < z
        z2 = np.where(m, z, np.minimum(z2, q)); who = np.where(m, g + (X * np.cos(t) + Y * np.sin(t)) / 46, who); z = np.where(m, q, z)
    s.tone(s.y > 0, who, (2, 0, 1)); s.put(z2 - z < 1.3, 1); s.put((z2 - z < 1.3) & (who > 1.15), 3); return s
def metal(w, h):                                                        # plates: a bevel, a brushed face, rivets
    s = Scene(w, h, 31); s.tone(s.y > 0, 1.1 - s.y / 32 * .55 + .18 * ((s.y // 2) % 3 == 0), (2, 0, 1)); s.put((s.x < 1) | (s.y < 1), 1); s.put((s.x > 31) | (s.y > 31), 2)
    for x in (5, 26):
        for y in (5, 26): s.ell(x + 1, y + 1, 2, 2, 2); s.ell(x, y, 1.6, 1.6, 1); s.put((np.abs(s.x - x + .5) < 1) & (np.abs(s.y - y + .5) < 1), 3)
    return s
def bonus(w, h):                                                        # a coffered ceiling: deep square panels with a gold stud
    s = Scene(w, h, 32); x, y = s.x % 32 - 16, s.y % 32 - 16; d = np.maximum(np.abs(x), np.abs(y)); up = (y < -np.abs(x)) | (x < -np.abs(y)); s.tone(s.y > 0, 1.0 - (x + y) / 60, (2, 0, 1))
    s.tone((d > 9) & (d < 13), np.where(up, .15, 1.75), (2, 0, 1)); s.put((d >= 13) & (d < 14), 2); s.tone(d >= 14, 1.5 + 0 * d, (2, 0, 1))
    q = np.hypot(x, y); s.put(q < 5, 2); s.put(q < 4, 3); s.put((q < 4) & (x + y > 3), 1); return s
def house(w, h):
    """a log cabin: round logs, a window on the evening, a shelf"""
    s = Scene(w, h, 33); v = (s.y % 16 - 8) / 8; g = noise(s.w, s.h, (2, 24), 6); s.tone(s.y > 0, 2.0 * np.clip(.78 * np.sqrt(np.clip(1 - v * v, 0, 1)) - .5 * v, 0, 1) + .28 * g - .15, (2, 0, 1))
    x = 64; s.box(x - 30, 66, x + 30, 128, 2); s.tone((np.abs(s.dx(x)) < 28) & (np.abs(s.y - 97) < 29), 1.6 - .5 * (s.y > 120), (2, 0, 1)); s.box(x - 23, 73, x + 23, 121, 2); s.tone((np.abs(s.dx(x)) < 22) & (s.y > 74) & (s.y < 120), 1.2 - (s.y - 74) / 90, (2, 3)); s.box(x - 1.5, 74, x + 1.5, 120, 1); s.box(x - 22, 95, x + 22, 98, 1)
    s.box(150, 112, 234, 118, 1); s.box(150, 118, 234, 120, 2); [s.box(x, 120, x + 5, 130, 1) for x in (160, 218)]
    for x, hh, ww, c in ((158, 20, 6, 1), (166, 24, 7, 0), (174, 18, 6, 1), (181, 22, 8, 0)): s.box(x - 1, 111 - hh, x + ww + 1, 112, 2); s.box(x, 112 - hh, x + ww, 112, c); s.box(x, 116 - hh, x + ww, 118 - hh, 3)
    s.ell(212, 103, 9, 9, 2); s.tone(((s.x - 212) / 8) ** 2 + ((s.y - 103) / 8) ** 2 < 1, 1.2 - (s.x - 212) / 9, (2, 0, 1)); s.box(208, 92, 216, 96, 1); return s
def fair(w, h):                                                         # a stage: heavy curtains under a gold-edged valance
    s = Scene(w, h, 34); f = np.sin(s.x * 2 * np.pi / 32) * .75 + .35 * np.sin(s.x * 2 * np.pi / 16 + 1); s.tone(s.y > 0, .95 + f, (2, 0, 1)); e = 30 + 10 * np.abs(np.sin(s.x * np.pi / 32)); s.tone(s.y < e + 5, .15 + 0 * f, (2, 0))
    s.tone(s.y < e, 1.05 + .8 * np.cos(s.x * 2 * np.pi / 32 - np.pi) * (s.y / e) - .3 * (s.y / e), (2, 0, 1)); s.put((s.y > e - 4) & (s.y < e), 3); s.put((s.y > e - 1.2) & (s.y < e), 1); s.put(s.y < 4, 3); s.put((s.y > 3) & (s.y < 5), 2); return s
def pipes(w, h):
    s = Scene(w, h, 24); lit = lambda u: 2.1 * np.clip(-.62 * u + .78 * np.sqrt(np.clip(1 - u * u, 0, 1)), 0, 1)
    for x in range(32, 512, 128):
        u = s.dx(x + 56) / 7; s.tone(np.abs(u) < 1, lit(u) * .5, (0, 2)); u = s.dx(x) / 14; s.tone(np.abs(u) < 1, lit(u), (0, 2, 1)); s.put(np.abs(s.dx(x - 7)) < 1, 3)
        for y in range(40 + x % 64, s.h, 128): u = s.dx(x) / 19; s.tone((np.abs(u) < 1) & (s.y > y) & (s.y < y + 16), lit(u) - .8 * (s.y > y + 13) + .4 * (s.y < y + 2), (0, 2, 1)); [s.ell(x + o, y + 8, 1.6, 1.6, 0) for o in (-11, 0, 11)]
    return s
# theme: (painter, the sky, colour 1, colour 2, colour 3)
THEMES = {
    "CLASSIC": (classic, 0x21, 0x29, 0x0A, 0x30), "HILLS": (hills, 0x21, 0x29, 0x0A, 0x30), "SKY HILLS": (skyhills, 0x21, 0x29, 0x07, 0x30), "CASTLE GARDEN": (garden, 0x21, 0x18, 0x0A, 0x37),
    "MOUNTAIN": (mountain, 0x21, 0x00, 0x0C, 0x30), "CLOUDS": (clouds, 0x21, 0x31, 0x11, 0x30), "FOREST": (forest, 0x31, 0x19, 0x0A, 0x30), "DESERT": (desert, 0x21, 0x27, 0x17, 0x37), "SNOW": (snow, 0x11, 0x21, 0x0C, 0x30),
    "SNOW HILLS": (snow, 0x21, 0x31, 0x0C, 0x30), "STARRY NIGHT": (night, 0x01, 0x11, 0x0F, 0x38), "STORM": (storm, 0x11, 0x00, 0x2D, 0x31), "WATERFALL": (waterfall, 0x21, 0x19, 0x0C, 0x30), "CAVE ENTRANCE": (cavemouth, 0x21, 0x29, 0x0A, 0x30),
    "VOLCANO": (volcano, 0x05, 0x16, 0x0F, 0x27), "UNDERWATER": (sea, 0x11, 0x01, 0x1B, 0x31), "CAVE": (cave, 0x07, 0x17, 0x0F, 0x27), "BLUE CAVE": (cave, 0x01, 0x11, 0x0F, 0x21), "CASTLE": (castle, 0x0F, 0x10, 0x2D, 0x37),
    "GHOST": (ghost, 0x0C, 0x1B, 0x0B, 0x38), "FORT": (fort, 0x00, 0x10, 0x2D, 0x30), "DUNGEON": (dungeon, 0x01, 0x11, 0x0F, 0x27), "DESERT BRICKS": (sandbricks, 0x17, 0x27, 0x07, 0x37), "ICE": (ice, 0x1C, 0x2C, 0x0C, 0x30), "METAL": (metal, 0x00, 0x10, 0x0F, 0x30),
    "PIPES": (pipes, 0x0B, 0x2A, 0x1A, 0x30), "BONUS": (bonus, 0x02, 0x12, 0x0F, 0x28), "HOUSE": (house, 0x07, 0x17, 0x0F, 0x21), "MINIGAME": (fair, 0x04, 0x14, 0x0F, 0x28), "AIRSHIP": (airship, 0x21, 0x31, 0x11, 0x30)}

# ------------------------------------------------------------------ fitting a picture into the cartridge: 96 tiles, 256 pieces
TONES = np.array([[v] * 3 for v in (0, .36, .68, 1.)])                   # the picture's four colours as they look (apply sets them)
def features(U, n, sigma, k): L = TONES[U].reshape(-1, n, n, 3); F = np.stack([gaussian_filter(t, (sigma, sigma, 0), mode="nearest") for t in L]).reshape(len(U), -1); return np.c_[F, L.reshape(len(U), -1) * k]
def dist(F): q = (F ** 2).sum(1); return np.maximum(0, q[:, None] + q[None] - 2 * F @ F.T)
def squeeze(c, n=95):
    H, W = c.shape; T = c.reshape(H // 8, 8, W // 8, 8).swapaxes(1, 2).reshape(-1, 64); U, inv, cnt = np.unique(T, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel(); was = len(U)
    if was <= n: return c, was
    D = dist(features(U, 8, .9, .45)); Wt = np.minimum(cnt, 8); med = [int(np.where((U == 0).all(1))[0][0]) if (U == 0).all(1).any() else int(cnt.argmax())]; d = D[:, med[0]].copy()
    while len(med) < n: k = int((np.minimum(d[None], D) * Wt[None]).sum(1).argmin()); med.append(k); d = np.minimum(d, D[:, k])
    for _ in range(8):
        lab = D[:, med].argmin(1); new = [med[0]]
        for j in range(1, n): I = np.where(lab == j)[0]; new.append(int(I[(D[np.ix_(I, I)] * Wt[I][None]).sum(1).argmin()]) if len(I) else med[j])
        if new == med: break
        med = new
    return U[med][D[:, med].argmin(1)][inv].reshape(H // 8, W // 8, 8, 8).swapaxes(1, 2).reshape(H, W), was
def pieces(c, n=255):
    H, W = c.shape; T = c.reshape(H // 16, 16, W // 16, 16).swapaxes(1, 2).reshape(-1, 256); U, inv, cnt = np.unique(T, axis=0, return_inverse=True, return_counts=True); inv = inv.ravel(); live = len(U)
    if live <= n: return c
    D = dist(features(U, 16, 1.2, 0)); np.fill_diagonal(D, 1e9); m = np.arange(len(U))
    while live > n:
        a, b = np.unravel_index(D.argmin(), D.shape); a, b = (b, a) if cnt[a] < cnt[b] else (a, b); m[m == b] = a; cnt[a] += cnt[b]; D[b] = 1e9; D[:, b] = 1e9; live -= 1
    return U[m[inv]].reshape(H // 16, W // 16, 16, 16).swapaxes(1, 2).reshape(H, W)
def fit(job):
    """paint one theme's picture and fit it: (name, width, height in pieces, what its four colours look like)"""
    name, w, h, tones = job; TONES[:] = tones; a, was = squeeze(THEMES[name][0](w, h).a[:h * 16, :w * 16]); return name, pieces(a), was
def jobs(m): return [(b["name"], b["w"], b["h"], [[(v / 255) ** .8 for v in m["nes_rgb"][p]] for p in THEMES[b["name"]][1:]]) for b in m["backdrops"]]
def apply(s, say=False):
    with ProcessPoolExecutor(4) as pool:
        for name, a, was in pool.map(fit, jobs(s.m)):
            s.set_backdrop(name, a.tolist()); s.set_theme_palette(name, 0, list(THEMES[name][1:]))
            if say and was > 95: print("  %s: %d tiles fitted into 95" % (name, was))
