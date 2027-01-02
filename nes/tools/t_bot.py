"""A player that actually plays THE LONG NIGHT: no carrying, no invincibility, only the pad.  It runs right, jumps
when it is blocked or on a whim, and when it dies or sticks it goes back to an earlier moment (an emulator save)
and tries something else.  It shows which sections a pad can get through; it is slow and gives up on a section
after a budget of frames.     python3 tools/t_bot.py [first section] [last section] [frames per section]"""
import sys, os, json, subprocess, random, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t_play import *
here = os.path.dirname(os.path.abspath(__file__))
js = r'''
const L=require("./level.js"),fs=require("fs"),p=require("path"),rd=f=>JSON.parse(fs.readFileSync(f));
const b=p.join("..","build");
const t={tiles:rd(b+"/tiles.json"),tilemap:rd(b+"/tilemap.json"),objmap:rd(b+"/objmap.json"),collision:rd("tile_collision.json")};
const f=L.fromJSON(rd(p.join("..","levels","THE LONG NIGHT.json")),t,"X");const N={};for(const c of t.tiles.cells)N[c.code]=c.name;
console.log(JSON.stringify(f.sections.map(s=>{const sp=[];for(let x=0;x<s.w;x++)for(let y=0;y<s.h;y++){const n=N[s.cells[x*s.h+y]];if(n==="AXE"||n==="POLE_TOP")sp.push([n,x,y]);}
const cl={};for(const c of t.tiles.cells)cl[c.code]=c.cls;
const ch=(c)=>{const k=cl[c];return k==="SOLID"||k==="BLOCK"||k==="BRICK"||k==="NOTE"||k==="ICE"?"#":k==="TOP"?"-":k==="HURT"||k==="KILL"?"x":".";};
const grid=[];for(let x=0;x<s.w;x++){let col="";for(let y=0;y<s.h;y++)col+=ch(s.cells[x*s.h+y]);grid.push(col);}
return {name:s.name,w:s.w,h:s.h,warps:s.warps,special:sp,grid:grid,water:s.flags&1};})));'''
secs = json.loads(subprocess.run(["node", "-e", js], capture_output=True, text=True, check=True, cwd=here).stdout)
only = [int(v) for v in sys.argv[1].split(",") if v] if len(sys.argv) > 1 and "," in sys.argv[1] else None    # "5,8,": just these sections
first = 0 if only else int(sys.argv[1]) if len(sys.argv) > 1 else 0
last = len(secs) - 1 if only else int(sys.argv[2]) if len(sys.argv) > 2 else len(secs) - 1
budget = int(sys.argv[3]) if len(sys.argv) > 3 else 60000
random.seed(1)
g = G(); g.n.keep_video = False
def tap(b, n=1, gap=3):
    for i in range(n): g.run(b, 2); g.run(n=gap)
g.run(n=40); tap(START); g.run(n=60)
road = [0]
while True:
    nxt = [w for w in secs[road[-1]]["warps"] if w["sec"] > road[-1]]
    if not nxt: break
    road.append(max(w["sec"] for w in nxt))
def carry_to(sec):
    """(to start the bot at a later section: carried there the way tools/t_chain.py does)"""
    cur = 0
    while cur != sec:
        s = secs[cur]; w = max((w for w in s["warps"] if w["sec"] > cur), key=lambda w: w["sec"]); k = w["kind"]
        if k == 0: g.fly(w["x"] * 16 + 8, (w["y"] - 1) * 16); g.run(n=20); g.run(DOWN, 6)
        elif k == 4: g.fly(w["x"] * 16, (w["y"] + 1) * 16); g.run(n=20); g.run(UP, 6)
        for i in range(200):
            g.run(n=1)
            if g.r('cur_sec') != cur: break
        g.run(n=40); cur = g.r('cur_sec')
if first: carry_to(first)
alive = lambda: g.r('a_state') in (1, 4, 5, 6)     # playing, in a pipe or door, at the goal, coming out of a pipe
BEST = [0]; START = [None]
def play(sec):
    """-> (frames used, True if the way on was taken)"""
    s = secs[sec]
    pole = [v for v in s["special"] if v[0] == "POLE_TOP"]
    w = None if pole else max((w for w in s["warps"] if w["sec"] > sec), key=lambda w: w["sec"])
    if pole: tx, ty, kind = pole[0][1] * 16 - 2, None, 9
    elif w["kind"] == 0: tx, ty, kind = w["x"] * 16 + 8, (w["y"] - 1) * 16, 0
    else: tx, ty, kind = w["x"] * 16, (w["y"] + 1) * 16, 4
    lives0 = g.r('lives'); used = 0; G_ = s["grid"]
    def cell(cx, cy): return "#" if cx < 0 else "." if cx >= s["w"] or cy < 0 else "x" if cy >= s["h"] else G_[cx][cy]
    def ahead(x, y):
        """what the map says is in front of his feet: 'wall' (and how high), 'gap' at the edge, 'harm', or None"""
        cx, cy = (x + 8) // 16, (y + 8) // 16                  # the cell he stands in
        for d in (1, 2):
            if cell(cx + d, cy) in "#x":
                hgt = 1
                while cell(cx + d, cy - hgt) == "#" and hgt < 6: hgt += 1
                return ("wall", hgt, d)
        if (x % 16) >= 6 and all(cell(cx + 1, yy) in ".x" for yy in range(cy + 1, cy + 4)): return ("gap", 0, 1)
        if cell(cx + 1, cy + 1) == "x": return ("gap", 0, 1)
        return None
    def enemy_near(x, y):
        for k in range(2, 14):
            if g.r('a_type', k) and g.r('a_type', k) < 0x20:
                ex, ey = g.pos(k)
                if 8 < ex - x < 44 and abs(ey - y) < 28: return True
        return False
    BEST[0] = g.pos()[0]; START[0] = g.n.save()
    cps = [(g.pos()[0], g.n.save())]; fails = 0; best = cps[0][0]; since = 0
    jump = 0; wait = 0; back = 0; pj = 0.02; depth = [(s["h"] - 8) * 16]
    while used < budget:
        x, y = g.pos(); pad = 0
        near = abs(x - tx) < 40
        if kind == 9 and (g.r('a_state') == 5 or g.r('play_exit') == 1): return used, True
        if g.r('cur_sec') != sec: return used, g.r('cur_sec') == w["sec"]
        if near and kind in (0, 4):
            pad = RIGHT if x < tx - 4 else LEFT if x > tx + 4 else 0
            if pad == 0 and y == ty: pad = DOWN if kind == 0 else UP
            elif pad == 0 and g.r('p_ground') and random.random() < 0.1: pad = random.choice([LEFT, RIGHT])
            if s["water"]:
                if y > ty + 8 and used % 8 < 2 and abs(x - tx) > 12: pad |= A
            elif jump > 0: pad |= A; jump -= 1
            elif g.r('p_ground') and y > ty and random.random() < 0.15: jump = random.randint(10, 26)
        else:
            plant = any(g.r('a_type', k) == 9 and g.r('a_state', k) != 1 and 0 < g.pos(k)[0] - x < 56 for k in range(2, 14))
            if plant and g.r('p_ground') and random.random() < 0.95: pass       # a plant is up out of the pipe ahead: let it go down
            elif back > 0: pad = LEFT; back -= 1
            elif wait > 0: wait -= 1
            else: pad = RIGHT | (B if random.random() < 0.9 else 0)
            if s["water"]:                                     # swimming: strokes keep him near a depth that changes when it fails
                if y > depth[0] and used % 8 < 2: pad |= A
            elif jump > 0: pad |= A; jump -= 1
            elif g.r('p_ground'):
                r = random.random(); a = ahead(x, y)
                if a and a[0] == "wall" and random.random() < 0.7: jump = min(26, 6 + 5 * a[1] + random.randint(0, 6))
                elif a and a[0] == "gap" and random.random() < 0.8: jump = random.randint(5, 26)      # (a short hop goes under a fire bar)
                elif enemy_near(x, y) and random.random() < 0.5: jump = random.randint(6, 18)
                elif since > 6 or r < pj: jump = random.randint(3, 24)
                elif r < pj + 0.004: wait = random.randint(5, 50)
                elif r < pj + 0.006: back = random.randint(5, 30)
        if os.environ.get("BOTLOG") and near and used % 20 == 0: print("   near", x, y, "pad", pad, "ground", g.r('p_ground'), "jump", jump, "time", g.r16('timer'), "fails", fails)
        g.run(pad, 1); used += 1
        nx = g.pos()[0]
        since = since + 1 if nx <= x and back == 0 and wait == 0 else 0
        dead = not alive() or g.r('lives') < lives0
        stuck = since > (1500 if near else 240)
        if dead or stuck:
            fails += 1
            if os.environ.get("BOTFAILS"): print("   fail", "lost" if dead else "stuck", "at column %.1f row %.1f" % (g.pos()[0] / 16, g.pos()[1] / 16), "pad", pad, "creatures", [(g.r('a_type', k), g.pos(k)[0] // 16, g.pos(k)[1] // 16) for k in range(2, 14) if g.r('a_type', k)], flush=True)
            if os.environ.get("BOTLOG") and near: print("   fail", "dead" if dead else "stuck", "state", g.r('a_state'), "lives", g.r('lives'), "at", g.pos(), "since", since, "pad", pad)
            k = min(len(cps) - 1, 1 + fails // 4)             # further back the more often it fails here
            cps = cps[:len(cps) - k] if len(cps) > k else cps[:1]
            g.n.load(cps[-1][1]); jump = wait = back = since = 0; pj = random.choice([0.01, 0.02, 0.05, 0.1]); depth[0] = random.randint(4, s["h"] - 4) * 16
            continue
        if nx > best + 24 and (g.r('p_ground') or s["water"]) and alive():
            best = nx; BEST[0] = nx; cps.append((nx, g.n.save())); fails = max(0, fails - 1)
    print("   at the end: x %d y %d, wanted x %d y %s, on the ground %d, state %d" % (g.pos() + (tx, ty, g.r('p_ground'), g.r('a_state'))))
    return used, False
t0 = time.time(); done = 0
for sec in road:
    if sec < first or sec > last: continue
    if only and sec not in only:                            # carried past it
        if sec == road[-1]: break
        w = max((w for w in secs[sec]["warps"] if w["sec"] > sec), key=lambda w: w["sec"])
        if w["kind"] == 0: g.fly(w["x"] * 16 + 8, (w["y"] - 1) * 16); g.run(n=20); g.run(DOWN, 6)
        else: g.fly(w["x"] * 16, (w["y"] + 1) * 16); g.run(n=20); g.run(UP, 6)
        g.run(n=200); continue
    used, ok = play(sec); g.run(n=60)
    print("%-8s %s  %6d frames  (%d s so far)" % (secs[sec]["name"], "through" if ok else "GAVE UP: got as far as column %d of %d" % (BEST[0] // 16, secs[sec]["w"]), used, time.time() - t0), flush=True)
    if not ok:
        nxt = [r for r in road if r > sec]
        if not nxt: break
        g.n.load(START[0])                                  # (from the section's start: he may have been lost when it gave up)
        s = secs[sec]; w = max((w for w in s["warps"] if w["sec"] > sec), key=lambda w: w["sec"])
        if w["kind"] == 0: g.fly(w["x"] * 16 + 8, (w["y"] - 1) * 16); g.run(n=20); g.run(DOWN, 6)
        else: g.fly(w["x"] * 16, (w["y"] + 1) * 16); g.run(n=20); g.run(UP, 6)
        g.run(n=200)
    else: done += 1
print("played through %d sections" % done)
