"""Finds a way through sections of THE LONG NIGHT with the pad alone, by search: it keeps an emulator save for every
cell the player has stood in, goes back to one near the front, tries a few random moves from there, and keeps
whatever new ground that reaches.  Slower to write down than tools/t_bot.py but it gets past the places that need
timing (plants, hammer throwers, fire bars).  A section it gets through is passable; one it gives up on is not
proved either way.
    python3 tools/t_route.py [section names or numbers, comma separated; default all] [frames per section]
ROM=build/sunny.nes in the environment: that cartridge's levels (full path)."""
import sys, os, json, subprocess, random, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t_play import *
here = os.path.dirname(os.path.abspath(__file__))
js = r'''
const L=require("./level.js"),fs=require("fs"),p=require("path"),rd=f=>JSON.parse(fs.readFileSync(f));
const b=p.join("..","build");
const t={tiles:rd(b+"/tiles.json"),tilemap:rd(b+"/tilemap.json"),objmap:rd(b+"/objmap.json"),collision:rd("tile_collision.json")};
const B=new Uint8Array(fs.readFileSync(process.env.ROM||p.join(b,"game.nes"))),A=16+3*8192;
const J=L.fromJSON(rd(p.join("..","levels","THE LONG NIGHT.json")),t,"X");const f=L.unpackRom(B.subarray(A,A+L.LEVEL_BANKS*8192),3,t.tiles.font).find(x=>x.sections.length===J.sections.length);f.sections.forEach((s,i)=>s.name=J.sections[i].name);const N={};for(const c of t.tiles.cells)N[c.code]=c.name;
console.log(JSON.stringify(f.sections.map(s=>{const sp=[];for(let x=0;x<s.w;x++)for(let y=0;y<s.h;y++){const n=N[s.cells[x*s.h+y]];if(n==="AXE"||n==="POLE_TOP")sp.push([n,x,y]);}
return {name:s.name,w:s.w,h:s.h,warps:s.warps,special:sp,water:s.flags&1};})));'''
secs = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True, cwd=here).stdout)
road = [0]
while True:
    nxt = [w for w in secs[road[-1]]["warps"] if w["sec"] > road[-1]]
    if not nxt: break
    road.append(max(w["sec"] for w in nxt))
names = {s["name"]: i for i, s in enumerate(secs)}
want = [names[v] if v in names else int(v) for v in sys.argv[1].split(",") if v] if len(sys.argv) > 1 and sys.argv[1] != "all" else road
budget = int(sys.argv[2]) if len(sys.argv) > 2 else 150000
random.seed(int(os.environ.get("SEED", "1")))
g = G(os.environ.get("ROM")); g.n.keep_video = False
g.run(n=40); g.run(START, 2); g.run(n=60)
def way_on(sec):
    s = secs[sec]
    return max((w for w in s["warps"] if w["sec"] > sec), key=lambda w: w["sec"])
def carry(sec):
    """carried through section sec's way on, the way tools/t_chain.py does"""
    w = way_on(sec)
    if w["kind"] == 0: g.fly(w["x"] * 16 + 8, (w["y"] - 1) * 16); g.run(n=20); g.run(DOWN, 6)
    else: g.fly(w["x"] * 16, (w["y"] + 1) * 16); g.run(n=20); g.run(UP, 6)
    for i in range(200):
        g.run(n=1)
        if g.r('cur_sec') != sec: break
    g.run(n=40)
alive = lambda: g.r('a_state') in (1, 4, 5, 6)
def play(sec):
    s = secs[sec]; pole = [v for v in s["special"] if v[0] == "POLE_TOP"]
    w = None if pole else way_on(sec)
    if pole: tx, ty, kind = pole[0][1] * 16 - 2, None, 9
    elif w["kind"] == 0: tx, ty, kind = w["x"] * 16 + 8, (w["y"] - 1) * 16, 0
    else: tx, ty, kind = w["x"] * 16, (w["y"] + 1) * 16, 4
    lives0 = g.r('lives'); used = 0
    arch = {}                                   # cell -> [x, save, times tried, frames it took to get here]
    def note(frames):
        x, y = g.pos()
        if not alive() or g.r('lives') < lives0 or g.r('a_state') != 1: return
        if not (g.r('p_ground') or s["water"]): return
        c = (x // 16, y // 16)
        if c not in arch: arch[c] = [x, g.n.save(), 0, frames, y]
        elif frames < arch[c][3] or random.random() < 0.15: arch[c][0], arch[c][1], arch[c][3], arch[c][4] = x, g.n.save(), frames, y
    def won():
        if kind == 9: return g.r('a_state') == 5 or g.r('play_exit') == 1
        return g.r('cur_sec') != sec and g.r('cur_sec') == w["sec"]
    def step(pad, n):
        """-> 'won', 'lost' or None"""
        nonlocal used
        for i in range(n):
            g.run(pad, 1); used += 1
            if won(): return 'won'
            if g.r('cur_sec') != sec or not alive() or g.r('lives') < lives0: return 'lost'
        return None
    def land(pad, most=70):
        nonlocal used
        for i in range(most):
            if g.r('p_ground'): return None
            r = step(pad, 1)
            if r: return r
        return None
    def move(frames):
        x, y = g.pos(); r = random.random()
        if kind != 9 and abs(x - tx) < 48 and random.random() < 0.7:          # at the way on: stand on it and go in
            for i in range(40):                                               # over it
                x = g.pos()[0]
                if abs(x - tx) <= 3: break
                r = step(RIGHT if x < tx else LEFT, 1)
                if r: return r
            x, y = g.pos()
            if abs(x - tx) > 3: return None
            if y == ty: return step(DOWN if kind == 0 else UP, 8)
            if s["water"]: return step(0, random.randint(10, 60)) if y < ty else step(A, 2) or step(0, 6)      # sink onto it, or swim up to it
            return step(A, random.randint(4, 26)) or land(0)
        if s["water"]:
            if r < 0.5: return step(RIGHT | A, 2) or step(RIGHT, random.randint(4, 20))
            if r < 0.8: return step(RIGHT, random.randint(5, 40))
            if r < 0.9: return step(0, random.randint(5, 40))
            return step(LEFT | A, 2) or step(LEFT, random.randint(4, 20))
        if r < 0.30: return step(RIGHT | B, random.randint(4, 40))
        if r < 0.60:
            h = random.randint(2, 28); return step(RIGHT | B | A, h) or land(RIGHT | B)
        if r < 0.68:
            h = random.randint(2, 28); return step(RIGHT | A, h) or land(RIGHT)
        if r < 0.74: return step(RIGHT, random.randint(4, 30))
        if r < 0.86: return step(0, random.randint(4, 70))
        if r < 0.91: return step(LEFT | B, random.randint(4, 30))
        if r < 0.95:
            h = random.randint(2, 28); return step(LEFT | A, h) or land(LEFT)
        h = random.randint(2, 28); return step(A, h) or land(0)
    note(0); tell = 0
    for i in range(400):                        # still coming out of the pipe or door, or falling to the ground
        if arch: break
        g.run(0, 1); note(0)
    if not arch: return 0, False, g.pos()[0] // 16
    while used < budget:
        cells = sorted(arch, key=lambda c: (abs(arch[c][0] - tx) // 16, abs(arch[c][4] - ty) if ty is not None else 0))    # nearest the way on first
        if random.random() < 0.75:
            front = cells[:8]; c = random.choices(front, weights=[1.0 / (1 + arch[k][2]) for k in front])[0]
        else: c = random.choice(cells)
        e = arch[c]; e[2] += 1; g.n.load(e[1]); frames = e[3]
        for i in range(random.randint(1, 4)):
            u0 = used; r = move(frames); frames += used - u0
            if r == 'won': return used, True, max(v[0] for v in arch.values()) // 16
            if r == 'lost': break
            note(frames)
        if used - tell > 20000 and os.environ.get("ROUTELOG"):
            tell = used; n = arch[cells[0]]; print("   %s: %d frames, front at column %d, %d cells; nearest the way on (%d, %s): (%d, %d) tried %d times" % (s["name"], used, max(v[0] for v in arch.values()) // 16, len(arch), tx, ty, n[0], n[4], n[2]), flush=True)
    return used, False, max(v[0] for v in arch.values()) // 16
t0 = time.time(); done = 0; bad = []
for sec in road:
    if sec not in want:
        if sec != road[-1]: carry(sec)
        continue
    start = g.n.save()
    used, ok, far = play(sec)
    print("%-8s %s  %6d frames  (%d s so far)" % (secs[sec]["name"], "through" if ok else "GAVE UP at column %d of %d" % (far, secs[sec]["w"]), used, time.time() - t0), flush=True)
    if ok: done += 1; g.run(n=60)
    else:
        bad.append(secs[sec]["name"])
        if sec != road[-1]: g.n.load(start); carry(sec)
print("through %d of %d sections%s" % (done, len(want), "" if not bad else "; not through: " + " ".join(bad)))
sys.exit(1 if bad else 0)
