"""THE LONG NIGHT from its first section to its last, the player carried to each way on (not played: this checks that
every pipe and door of the main road leads where the PC level says, that the axe lets the game go on, and that
the pole at the end wins it).   python3 tools/t_chain.py"""
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from t_play import *
here = os.path.dirname(os.path.abspath(__file__))
js = r'''
const L=require("./level.js"),fs=require("fs"),p=require("path"),rd=f=>JSON.parse(fs.readFileSync(f));
const b=p.join(__dirname,"..","build");
const t={tiles:rd(b+"/tiles.json"),tilemap:rd(b+"/tilemap.json"),objmap:rd(b+"/objmap.json"),collision:rd(p.join(__dirname,"tile_collision.json"))};
const f=L.fromJSON(rd(p.join(__dirname,"..","levels","THE LONG NIGHT.json")),t,"X");const N={};for(const c of t.tiles.cells)N[c.code]=c.name;
console.log(JSON.stringify(f.sections.map(s=>{const sp=[];for(let x=0;x<s.w;x++)for(let y=0;y<s.h;y++){const n=N[s.cells[x*s.h+y]];if(n==="AXE"||n==="POLE_TOP")sp.push([n,x,y]);}
return {name:s.name,w:s.w,h:s.h,warps:s.warps,special:sp};})));'''
secs = json.loads(subprocess.run(["node", "-e", js.replace("__dirname", json.dumps(here))], capture_output=True, text=True, check=True, cwd=here).stdout)
g = G()
def tap(b, n=1, gap=3):
    for i in range(n): g.run(b, 2); g.run(n=gap)
g.run(n=40); tap(START); g.run(n=60)
cur = 0; bad = 0; seen = [0]
while True:
    s = secs[cur]; assert g.r('cur_sec') == cur, (g.r('cur_sec'), cur)
    axe = [v for v in s["special"] if v[0] == "AXE"]
    if axe:
        _, x, y = axe[0]
        bosses = lambda: sum(1 for k in range(2, 14) if g.r('a_type', k) == g.lb.get('T_BOSS', 0x15))
        g.fly((x - 4) * 16, (y - 1) * 16); g.run(n=30); nb = sum(1 for k in range(2, 14) if g.r('a_type', k) == 0x15)
        g.fly(x * 16, y * 16); g.run(n=20)
        na = sum(1 for k in range(2, 14) if g.r('a_type', k) == 0x15)
        ok = g.r('gstate') == 1 and g.r('cur_sec') == cur and g.info()['st'] == 1 and na == 0
        print("  axe in", s["name"], "bosses", nb, "->", na, "the game goes on" if ok else "FAIL"); bad += not ok
    pole = [v for v in s["special"] if v[0] == "POLE_TOP"]
    if pole:
        _, x, y = pole[0]
        g.fly(x * 16 - 24, (y + 3) * 16); g.run(RIGHT, 40)
        touched = g.r('a_state') == 5 or g.r('play_exit') == 1
        for i in range(1500):                                  # (the tune plays out, then the title: its camera is at 0, 0)
            g.run(n=1)
            if g.r16('camx') == 0 and g.r16('camy') == 0: break
        won = touched and i < 1499
        print("pole in", s["name"], "touched" if touched else "NOT touched", ": the game is won and back at the title" if won else ": FAIL", "after", i, "frames", g.info()); bad += not won
        break
    nxt = [w for w in s["warps"] if w["sec"] > cur]
    if not nxt: print("no way on from", s["name"]); bad += 1; break
    w = max(nxt, key=lambda w: w["sec"])                      # the way on (the other one leads to a coin room)
    k = w["kind"]
    if k == 0: g.fly(w["x"] * 16 + 8, (w["y"] - 1) * 16); g.run(n=20); g.run(DOWN, 6)
    elif k == 4: g.fly(w["x"] * 16, (w["y"] + 1) * 16); g.run(n=20); g.run(UP, 6)
    elif k == 2: g.fly((w["x"] - 1) * 16, (w["y"] + 1) * 16); g.run(n=20); g.run(RIGHT, 20)
    else: print("kind", k, "not handled"); bad += 1; break
    for i in range(200):
        g.run(n=1)
        if g.r('cur_sec') != cur: break
    g.run(n=40)
    ok = g.r('cur_sec') == w["sec"] and g.info()['st'] == 1
    print(s["name"], "->", secs[w["sec"]]["name"], "ok" if ok else "FAIL (in section %d, state %s)" % (g.r('cur_sec'), g.info()))
    if not ok: bad += 1; break
    cur = w["sec"]; seen.append(cur)
# the coin rooms: down the first pipe of a section that has one, and back
print("sections on the road:", len(seen), "of", len(secs), "; failures:", bad)
print("CHAIN", "ok" if bad == 0 else "FAIL")
