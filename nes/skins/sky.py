"""A backdrop for each of the 30 themes of the Sunny skin.  Colours of a picture: 0 the sky (or wall), 1..3 as in THEMES."""
import numpy as np
from scipy.ndimage import gaussian_filter
class Scene:
    """a picture that joins up with itself left and right"""
    def __init__(s, w, h, seed=1): s.w, s.h = w * 16, h * 16; s.a = np.zeros((s.h, s.w), int); s.y, s.x = np.mgrid[0:s.h, 0:s.w] + .5; s.r = np.random.default_rng(seed)
    def dx(s, cx): return (s.x - cx + s.w / 2) % s.w - s.w / 2
    def put(s, m, v): s.a[m] = v; return m
    def ell(s, cx, cy, rx, ry, v): return s.put((s.dx(cx) / rx) ** 2 + ((s.y - cy) / ry) ** 2 <= 1, v)
    def box(s, x0, y0, x1, y1, v): return s.put((s.dx((x0 + x1) / 2).__abs__() < (x1 - x0) / 2) & (s.y > y0) & (s.y < y1), v)
    def hill(s, cx, top, half, v, edge=None, spots=None):
        """a round hill with straight sides; edge: a line along its rim; spots: grass tufts on it"""
        d = np.abs(s.dx(cx)); y = top + np.where(d < half * .5, d ** 2 / (half * 1.0), half * .25 + (d - half * .5) * 1.0); m = s.y > y; s.put(m, v)
        if edge is not None: s.put(m & (s.y < y + 2), edge)
        if spots is not None:
            for k in range(3):
                for side in (-1, 1): s.ell(cx + side * (4 + 9 * k) + 2, top + 14 + 15 * k, 2.2, 3.4, spots)
    def cloud(s, cx, cy, n=3, v=3, shade=None):
        for i in range(n): s.ell(cx + (i - (n - 1) / 2) * 13, cy - (5 if 0 < i < n - 1 else 0), 10, 9, v)
        w = n * 6.5 + 4; s.box(cx - w, cy, cx + w, cy + 8, v)
        if shade is not None: s.box(cx - w + 4, cy + 5, cx + w - 4, cy + 7, shade)
    def tree(s, cx, base, v, trunk, size=1.0, light=None):
        s.box(cx - 3, base - 30 * size, cx + 3, base, trunk)
        for ox, oy, r in ((0, -44, 15), (-11, -34, 11), (11, -34, 11)): s.ell(cx + ox * size, base + oy * size, r * size, r * size, v)
        if light is not None: s.ell(cx - 5 * size, base - 49 * size, 4 * size, 3 * size, light)
    def stars(s, n, top, bottom, v=3):
        for _ in range(n):
            x, y = s.r.integers(0, s.w // 8) * 8, s.r.integers(top // 8, bottom // 8) * 8
            if not s.a[y:y + 8, x:x + 8].any(): s.a[y + 3, x + 3] = v; (s.r.random() < .3) and s.a.__setitem__((slice(y + 2, y + 5), x + 3), v)
    def bricks(s, v, bw=32, bh=16):
        r = (s.y // bh).astype(int); s.put(((s.y % bh) < 1) | (((s.x + (r % 2) * bw / 2) % bw) < 1), v)
def meadow(w, h, seed, hills=True, low=224):
    s = Scene(w, h, seed); b = s.h
    for x, y, n in ((70, low - 150, 3), (200, low - 110, 4), (330, low - 165, 3), (440, low - 100, 3)): s.cloud(x % s.w, max(44, y), n, 3)
    if hills:
        for x, t in ((60, 150), (210, 120), (350, 160), (470, 125)): s.hill(x % s.w, b - t, 70, 1)
        for x, t in ((130, 92), (290, 108), (430, 84)): s.hill(x % s.w, b - t, 62, 2, None, 1)
    return s
def classic(w, h):                                                      # low hills: the title's menu is written over this one
    s = meadow(w, h, 1, False); b = s.h
    for x, t in ((60, 104), (210, 84), (350, 110), (470, 88)): s.hill(x, b - t, 62, 1)
    for x, t in ((130, 64), (290, 74), (430, 60)): s.hill(x, b - t, 56, 2, None, 1)
    return s
def hills(w, h):
    s = meadow(w, h, 2)
    for x in (20, 230, 370): s.tree(x, s.h - 32, 2, 2, .9, 1)
    return s
def skyhills(w, h):
    s = Scene(w, h, 3)
    for x, y, n in ((50, 70, 3), (180, 120, 4), (310, 60, 3), (430, 150, 4)): s.cloud(x, y, n)
    for x, y, r in ((110, 250, 46), (270, 290, 60), (430, 240, 50)):                        # islands in the air
        m = s.put((np.abs(s.dx(x)) < r - np.clip(s.y - y, 0, 99) * 1.1) & (s.y > y), 2); s.put(m & (s.y < y + 9), 1); s.tree(x, y, 1, 2, .7)
    for x in range(0, 512, 64): s.cloud(x + 20, s.h - 40, 4)
    return s
def garden(w, h):
    s = meadow(w, h, 4, False); b = s.h
    for x in (96, 352):                                                                     # a toy castle with pennants
        s.box(x - 44, b - 120, x + 44, b, 1)
        for o in (-44, 0, 44): s.box(x + o - 13, b - 160 - (o == 0) * 28, x + o + 13, b, 1); s.put((np.abs(s.dx(x + o)) < (s.y - (b - 190 - (o == 0) * 28)) * .55) & (s.y < b - 158 - (o == 0) * 28), 2); s.ell(x + o, b - 128 - (o == 0) * 24, 4, 7, 3)
        s.ell(x, b - 44, 13, 22, 3); s.box(x - 13, b - 44, x + 13, b, 3)
    for x in range(0, 512, 40): s.ell(x + 20, b - 34, 24, 18, 2)
    return s
def mountain(w, h):
    s = Scene(w, h, 5); b = s.h
    for x, y, n in ((120, 60, 3), (380, 80, 4)): s.cloud(x, y, n)
    for x, t, v in ((60, 250, 1), (220, 290, 1), (400, 260, 1), (140, 170, 2), (310, 190, 2), (480, 160, 2)):
        m = s.put(s.y > b - t + np.abs(s.dx(x)) * 1.25, v); cap = m & (s.y < b - t + 44 + 7 * np.cos(s.dx(x) / 3.2)); (v == 1) and s.put(cap, 3)
    return s
def clouds(w, h):
    s = Scene(w, h, 6)
    for x, y, n in ((60, 70, 3), (190, 110, 4), (330, 64, 3), (450, 130, 3), (110, 190, 4), (260, 220, 3), (400, 200, 4)): s.cloud(x, y, n, 3, 1)
    for x in range(0, 512, 64): s.cloud(x + 8, s.h - 84, 4, 1)
    for x in range(0, 512, 64): s.cloud(x + 40, s.h - 44, 5, 3)
    s.box(0, s.h - 38, 511.9, s.h, 3); return s
def forest(w, h):
    s = Scene(w, h, 7); b = s.h
    for x in range(0, 512, 64): s.tree(x + 30, b - 20, 1, 1, 2.6)
    for x in range(0, 512, 128): s.tree(x + 64, b - 8, 2, 2, 2.2, 1); s.tree(x + 8, b - 8, 2, 2, 1.5, 1)
    for x in range(0, 512, 32): s.ell(x + 16, b - 20, 20, 16, 2)
    return s
def desert(w, h):
    s = Scene(w, h, 8); b = s.h; s.ell(400, 90, 26, 26, 3)
    for x, t in ((80, 150), (300, 170)): m = s.put(s.y > b - t + np.abs(s.dx(x)) * 1.0, 1); s.put(m & (s.dx(x) > 0), 2)
    for x, t in ((190, 80), (420, 90), (20, 70)): s.hill(x, b - t, 90, 1)
    return s
def pines(s, v, snow, b):
    for x in (30, 150, 250, 390, 470):
        for k in range(3): s.put((np.abs(s.dx(x)) < (s.y - (b - 104 + k * 20)) * .6) & (s.y > b - 104 + k * 20) & (s.y < b - 74 + k * 22), v); s.put((np.abs(s.dx(x)) < (s.y - (b - 104 + k * 20)) * .6) & (s.y < b - 97 + k * 20), snow)
        s.box(x - 3, b - 32, x + 3, b - 20, v)
def snow(w, h):
    s = Scene(w, h, 9); b = s.h
    for x, t in ((90, 130), (260, 150), (420, 120)): s.hill(x, b - t, 90, 1)
    pines(s, 2, 3, b - 14)
    for x, t in ((170, 56), (350, 62), (10, 50)): s.hill(x, b - t, 130, 3)
    s.stars(46, 40, b - 150); return s
def night(w, h):
    s = Scene(w, h, 10); b = s.h; s.ell(390, 80, 30, 30, 3); s.ell(403, 72, 27, 27, 0)
    for x, t in ((60, 150), (210, 120), (350, 160), (470, 125)): s.hill(x, b - t, 70, 1)
    for x, t in ((130, 92), (290, 108), (430, 84)): s.hill(x, b - t, 62, 2, None, 1)
    s.stars(60, 32, b - 130); return s
def storm(w, h):
    s = Scene(w, h, 11)
    for x in range(0, 512, 64): s.box(x, 0, x + 64, 34, 1); s.ell(x + 16, 34, 20, 12, 1); s.ell(x + 46, 34, 22, 20, 1)
    s.put((s.y > 84) & ((s.x + s.y * .5) % 32 < 1) & ((s.y + (s.x // 32) * 24) % 64 < 20), 3); return s
def waterfall(w, h):
    s = meadow(w, h, 12); b = s.h
    for x in (256,): s.box(x - 52, 110, x + 52, b, 1); s.box(x - 36, 100, x + 36, b, 2); s.put((np.abs(s.dx(x)) < 36) & (s.y > 100) & ((s.x % 16) < 2) & ((s.y + (s.x // 16) * 20) % 48 < 30), 3); [s.ell(x + o, b - 36, 14, 11, 3) for o in (-30, -10, 10, 30)]
    return s
def cavemouth(w, h):
    s = meadow(w, h, 13); drop = 52 + 14 * np.cos(s.x * 2 * np.pi / 128) + 8 * np.cos(s.x * 2 * np.pi / 64); m = s.put(s.y < drop, 2); s.put(m & (s.y > drop - 4), 1); return s
def volcano(w, h):
    s = Scene(w, h, 14); b = s.h
    for x, t in ((130, 260), (400, 220)):
        m = s.put((s.y > b - t + np.abs(s.dx(x)) * .95) & (s.y > b - t + 30), 2); s.put(m & (s.y < b - t + 44 + 6 * np.cos(s.dx(x) / 4)), 3); s.put(m & (np.abs(s.dx(x) - 5 * np.sin(s.y / 11)) < 3.4) & (s.y < b - t + 130), 1)
        for k, (ox, oy, r) in enumerate(((0, -6, 17), (16, -26, 20), (-8, -44, 16))): s.ell(x + ox, b - t + 18 + oy, r, r * .7, 1)
    for x in range(0, 512, 64): s.ell(x + 32, b - 26, 42, 20, 2)
    return s
def sea(w, h):
    s = Scene(w, h, 15); b = s.h
    for x, t in ((70, 90), (230, 120), (400, 100)): s.hill(x, b - t, 80, 1)
    for x in range(20, 512, 62):
        t = 60 + (x * 7 % 5) * 16; s.put((np.abs(s.dx(x) - 5 * np.sin(s.y / 9 + x)) < 3.6) & (s.y > b - t - 20), 2)
    for x, y in ((60, 110), (64, 92), (180, 190), (186, 170), (300, 90), (306, 130), (420, 200), (424, 182), (480, 80)): q = np.hypot(s.dx(x), s.y - y); s.put((q < 6) & (q > 4.4), 3); s.put(np.hypot(s.dx(x - 2), s.y - y + 2) < 1.2, 3)
    return s
def cave(w, h):
    s = Scene(w, h, 16); [s.put(((s.dx(x)) / rx) ** 2 + ((s.y - y) / ry) ** 2 <= 1, v) for x, y, rx, ry, v in ((16, 18, 12, 9, 2), (46, 44, 13, 10, 2), (14, 52, 7, 5, 2), (48, 12, 7, 5, 2), (13, 15, 5, 2, 1), (43, 40, 5, 2, 1))]; return s
def castle(w, h):
    s = Scene(w, h, 17); s.bricks(2)
    for x in range(64, 512, 128):
        for y in (110, 290): s.ell(x, y, 16, 20, 2); s.box(x - 16, y, x + 16, y + 40, 2); s.ell(x, y, 11, 15, 1); s.box(x - 11, y, x + 11, y + 36, 1); s.box(x - 1, y - 14, x + 1, y + 36, 2); s.box(x - 11, y + 8, x + 11, y + 10, 2)
    for x in range(0, 512, 128): s.box(x - 9, 60, x + 9, 150, 1); s.put((np.abs(s.dx(x)) < 9) & (s.y >= 150) & (s.y < 160 - np.abs(s.dx(x))), 1); s.ell(x, 100, 5, 5, 3)
    return s
def ghost(w, h):
    s = Scene(w, h, 18); s.put(s.x % 32 < 1, 2); s.box(0, 250, 511.9, 254, 1); s.put((s.y > 254) & (s.x % 16 < 1), 2)
    for x in range(64, 512, 128): s.box(x - 20, 100, x + 20, 160, 1); s.box(x - 16, 104, x + 16, 156, 3); s.box(x - 1, 100, x + 1, 160, 1); s.box(x - 20, 129, x + 20, 131, 1)
    for x in range(0, 512, 128): s.ell(x, 130, 15, 20, 1); s.ell(x, 130, 11, 16, 0); s.ell(x, 126, 5, 6, 2); s.ell(x, 140, 8, 7, 2)
    return s
def fort(w, h): s = Scene(w, h, 19); s.bricks(2, 64, 32); [s.ell(x, y, 2, 2, 1) for x in range(8, 512, 32) for y in range(8, s.h, 32)]; return s
def dungeon(w, h):
    s = Scene(w, h, 20); s.bricks(2)
    for x in range(64, 512, 128):
        for y in (100, 260): s.box(x - 14, y, x + 14, y + 44, 1); [s.box(x + o - 2, y + 3, x + o + 2, y + 41, 2) for o in (-7, 0, 7)]
    for x in range(0, 512, 128): s.box(x - 2, 150, x + 2, 172, 1); s.ell(x, 142, 6, 9, 3)
    return s
def sandbricks(w, h): s = Scene(w, h, 21); s.bricks(2); s.put((s.y % 16 > 1) & (s.y % 16 < 3) & (s.x % 32 > 20) & (s.x % 32 < 28), 1); return s
def ice(w, h): s = Scene(w, h, 22); s.put((s.x + s.y) % 64 < 1.4, 1); s.put((s.x - s.y) % 64 < 1.4, 1); [s.ell(x, y, 2.4, 2.4, 3) for x, y in ((32, 32), (96, 96))]; return s
def metal(w, h): s = Scene(w, h, 23); s.put((s.x < 1) | (s.y < 1), 2); s.put(((s.x > 1) & (s.x < 2)) | ((s.y > 1) & (s.y < 2)), 1); [s.ell(x, y, 1.4, 1.4, 1) for x in (6, 27) for y in (6, 27)]; return s
def pipes(w, h):
    s = Scene(w, h, 24)
    for x in range(32, 512, 96):
        s.box(x - 12, 0, x + 12, s.h, 2); s.box(x - 7, 0, x - 3, s.h, 1)
        for y in range(40 + x % 64, s.h, 128): s.box(x - 16, y, x + 16, y + 14, 2); s.box(x - 16, y, x + 16, y + 1, 0); s.box(x - 16, y + 13, x + 16, y + 14, 0); s.box(x - 9, y + 2, x - 4, y + 12, 1)
    return s
def bonus(w, h): s = Scene(w, h, 25); s.put(np.abs(s.dx(32)) + np.abs(s.y - 32) < 16, 1); s.put(np.abs(s.dx(0)) + np.minimum(s.y, 64 - s.y) < 16, 2); return s
def house(w, h):
    s = Scene(w, h, 26); b = s.h; s.put((s.x % 32 < 12) & (s.y < b - 90), 2); s.box(0, b - 90, 255.9, b - 84, 1); s.put((s.y > b - 84) & (s.x % 32 < 2), 2); s.put((s.y < b - 100) & ((s.x + 16) % 64 > 5) & ((s.x + 16) % 64 < 8) & (s.y % 48 < 4), 1)
    s.box(90, 70, 154, 140, 1); s.box(95, 75, 149, 135, 3); s.box(120, 70, 124, 140, 1); s.box(90, 102, 154, 106, 1); return s
def fair(w, h): s = Scene(w, h, 27); s.put((s.x % 64 < 32), 2); d = np.abs(s.x % 32 - 16); s.put(s.y < 20 + np.sqrt(np.clip(256 - d ** 2, 0, None)), 1); s.put((s.y < 20 + np.sqrt(np.clip(256 - d ** 2, 0, None))) & (s.x % 64 < 32), 3); return s
def airship(w, h):
    s = Scene(w, h, 28); s.cloud(50, 60, 3); s.cloud(190, 110, 4); s.cloud(90, 170, 3); return s
# theme: (painter, the sky, colour 1, colour 2, colour 3)
THEMES = {
    "CLASSIC": (classic, 0x21, 0x2A, 0x1A, 0x30), "HILLS": (hills, 0x21, 0x2B, 0x1B, 0x30), "SKY HILLS": (skyhills, 0x21, 0x2A, 0x17, 0x30), "CASTLE GARDEN": (garden, 0x21, 0x25, 0x1A, 0x30),
    "MOUNTAIN": (mountain, 0x22, 0x13, 0x03, 0x30), "CLOUDS": (clouds, 0x21, 0x31, 0x11, 0x30), "FOREST": (forest, 0x1C, 0x1A, 0x0A, 0x30), "DESERT": (desert, 0x21, 0x28, 0x18, 0x30), "SNOW": (snow, 0x11, 0x21, 0x1B, 0x30),
    "SNOW HILLS": (snow, 0x21, 0x31, 0x1C, 0x30), "STARRY NIGHT": (night, 0x01, 0x11, 0x02, 0x38), "STORM": (storm, 0x11, 0x00, 0x01, 0x31), "WATERFALL": (waterfall, 0x21, 0x1A, 0x1C, 0x30), "CAVE ENTRANCE": (cavemouth, 0x21, 0x2A, 0x1A, 0x30),
    "VOLCANO": (volcano, 0x05, 0x16, 0x06, 0x27), "UNDERWATER": (sea, 0x11, 0x01, 0x1B, 0x31), "CAVE": (cave, 0x0C, 0x1C, 0x01, 0x2C), "BLUE CAVE": (cave, 0x01, 0x11, 0x02, 0x21), "CASTLE": (castle, 0x05, 0x15, 0x0F, 0x38),
    "GHOST": (ghost, 0x0C, 0x1B, 0x0B, 0x38), "FORT": (fort, 0x00, 0x10, 0x0F, 0x30), "DUNGEON": (dungeon, 0x01, 0x11, 0x0F, 0x27), "DESERT BRICKS": (sandbricks, 0x18, 0x28, 0x08, 0x38), "ICE": (ice, 0x1C, 0x2C, 0x0C, 0x30), "METAL": (metal, 0x00, 0x10, 0x0F, 0x30),
    "PIPES": (pipes, 0x0B, 0x2A, 0x1A, 0x30), "BONUS": (bonus, 0x15, 0x25, 0x05, 0x35), "HOUSE": (house, 0x06, 0x17, 0x07, 0x21), "MINIGAME": (fair, 0x04, 0x15, 0x05, 0x27), "AIRSHIP": (airship, 0x22, 0x31, 0x11, 0x30)}

# ------------------------------------------------------------------ fitting a picture into the cartridge: 96 tiles, 256 pieces
LUM = np.array([0, .36, .68, 1.])
def features(U, n, sigma, k): L = LUM[U].reshape(-1, n, n); F = np.stack([gaussian_filter(t, sigma, mode="nearest") for t in L]).reshape(len(U), -1); return np.c_[F, L.reshape(len(U), -1) * k]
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
def apply(s, say=False):
    for b in s.m["backdrops"]:
        f, *pal = THEMES[b["name"]]; a, was = squeeze(f(b["w"], b["h"]).a[:b["h"] * 16, :b["w"] * 16]); s.set_backdrop(b["name"], pieces(a).tolist()); s.set_theme_palette(b["name"], 0, pal)
        if say and was > 95: print("  %s: %d tiles fitted into 95" % (b["name"], was))
