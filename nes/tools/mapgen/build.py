import os; _T=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); _ED=os.path.expanduser('~/dev/mario_editor')
import json,collections,sys
import numpy as np
from PIL import Image
sys.path.insert(0,_T); sys.dont_write_bytecode=True
import tiles as NT
col=json.load(open(_ED+'/mod/levels/tile_collision.json'))
st=json.load(open('stats.json')); T=st['T'];B=st['B']
alpha=np.array(Image.open('orig_tiles.png'))[:,:,3]>127
def op(x,y): return float(alpha[y*16:y*16+16,x*16:x*16+16].mean())
def kinds(x,y): return [n for n,a,b in col.get(f'{x},{y}',[]) if (a,b)==(0,0)]
R=lambda a,b: range(a,b+1)
OV={}; WHY={}
def put(cell,xs,ys,why=''):
    for x in ([xs] if isinstance(xs,int) else xs):
        for y in ([ys] if isinstance(ys,int) else ys): OV[x,y]=cell; WHY[x,y]=why
# ---------- pipes
for r0 in (16,18):
    for c0 in (18,22,26,30):
        for (dx,dy),c in {(0,0):'PIPE_TL',(1,0):'PIPE_TR',(0,1):'PIPE_L',(1,1):'PIPE_R',(2,0):'HPIPE_LT',(2,1):'HPIPE_LB',(3,0):'HPIPE_T',(3,1):'HPIPE_B'}.items(): put(c,c0+dx,r0+dy,'pipe')
for x in R(34,37): put('PIPE_L' if x%2==0 else 'PIPE_R',x,(16,17),'pipe junction box')
for r0 in (20,22,24,26):
    for c0 in (20,27):
        for dx in range(4): put('PIPE_L' if dx%2==0 else 'PIPE_R',c0+dx,(r0,r0+1),'pipe elbow/cross')
        put('HPIPE_LT',c0+4,r0,'thin pipe'); put('HPIPE_T',c0+5,r0,'thin pipe'); put('HPIPE_RT',c0+6,r0,'thin pipe')
        put('PIPE_TL',c0+4,r0+1,'thin pipe'); put('PIPE_L',c0+5,r0+1,'thin pipe'); put('PIPE_BL',c0+6,r0+1,'thin pipe')
put('PIPE_L',(18,19),R(24,27),'thin pipe cross')
put('HPIPE_LT',43,29,'giant pipe'); put('HPIPE_LB',43,(30,31),'giant pipe'); put('HPIPE_T',R(44,46),29,'giant pipe'); put('HPIPE_B',R(44,46),(30,31),'giant pipe'); put('HPIPE_RT',47,29,'giant pipe'); put('HPIPE_RB',47,(30,31),'giant pipe')
put('PIPE_TL',(48,49),27,'giant pipe'); put('PIPE_TR',50,27,'giant pipe'); put('PIPE_L',(48,49),R(28,30),'giant pipe'); put('PIPE_R',50,R(28,30),'giant pipe'); put('PIPE_BL',(48,49),31,'giant pipe'); put('PIPE_BR',50,31,'giant pipe')
# ---------- one-way platforms that are really the top of solid-looking terrain -> GROUND (see GROUNDTOP below)
# ---------- clouds
put('CLOUD',R(9,11),29); put('CLOUD',R(2,7),31); put('CLOUD',R(12,14),31); put('CLOUD',(32,33),30)
put('CLOUD_DECO',R(9,11),28); put('CLOUD_DECO',(32,33),31); put('CLOUD_DECO',(38,39),27)
# ---------- rope bridges (deck row; the sagging pieces are slopes in the game)
put('SEMI',R(34,40),9,'rope bridge'); put('SEMI',R(35,40),12,'rope bridge'); put('SEMI',34,11,'rope bridge')
put('AIR',R(35,40),(8,10,11,13),'bridge ropes'); put('FENCE',34,(8,10),'posts with rope')
# ---------- hazards
put('SPIKE',(14,15),(25,26)); put('SPIKE',39,(24,25)); put('SPIKE',29,(30,31))
put('LAVA',23,31,'plain dark red fill under lava')
# ---------- ice
put('ICE',R(9,11),(27,30,31)); put('ICE',R(11,13),(25,26)); put('ICE',R(42,44),R(3,5),'crystal rock'); put('ICE',(41,42),(6,7),'crystal rock fill')
# ---------- castle masonry
put('CASTLE',R(16,19),23); put('CASTLE',15,31); put('CASTLE',R(0,8),R(28,30),'metal pillars'); put('CASTLE',(39,40),R(19,21),'marble column')
# ---------- single hard blocks
for x,y in [(46,16),(46,17),(44,21),(45,21),(46,21),(10,24),(11,24),(13,24),(14,24),(15,24),(16,24),(16,26),(17,26),(15,30),(8,31),(18,31),(19,31),(20,31),(26,31),(27,31),(28,31),(37,26),(38,26),(39,26),(8,19)]: put('STONE',x,y,'1x1 hard block')
put('CANNON',34,R(12,15)); put('CANNON',R(35,37),(14,15))
# ---------- climbables, water
put('VINE',43,(26,27)); put('VINE',(34,35),(27,28)); put('VINE',R(34,36),R(29,31))
put('WATER_TOP',30,14); put('AIR',30,15,'water body')
# ---------- scenery
put('SIGN',R(47,50),6); put('SIGN',50,7); put('FENCE',R(47,49),7); put('FENCE',(39,40),18,'rope stanchions')
put('FLOWER_DECO',9,7); put('FLOWER_DECO',19,7); put('FLOWER_DECO',29,15); put('GRASS',9,15); put('AIR',(29,),7,'rock'); put('AIR',19,15,'rock')
put('TREE_TOP',(6,7),(20,21),'palm'); put('TREE_TRUNK',(6,7),22,'palm trunk')
put('BUSH',R(8,15),R(20,23),'background hill'); put('BUSH',R(6,8),R(24,26),'hill cluster'); put('BUSH',(6,7),23); put('BUSH',(11,15),23); put('BUSH',16,25); put('BUSH',44,27)
put('CASTLE_BG',R(16,19),R(20,22),'pillar'); put('CASTLE_BG',(44,45),(16,17),'pillar')
put('WINDOW',9,(25,26),'dark opening'); put('WINDOW',R(43,46),(24,25),'glass dome')
put('CACTUS',42,R(26,29)); put('CACTUS',41,29); put('GRASS',44,26)
put('TREE_TOP',46,(26,27),'topiary'); put('TREE_TRUNK',46,28)
put('FLOWER_DECO',(43,44),28); put('MUSH_DECO',(45,47),28)
put('FLOWER_DECO',(30,31),(30,31)) ; OV.pop((30,30));OV.pop((31,30));OV.pop((30,31));OV.pop((31,31))   # coral is solid in the game: leave to the collision rule
# ---------- regions whose opaque no-collision slots are the inside of solid terrain
FILL=[(0,0,29,15),(30,3,50,7),(30,8,33,13),(41,8,50,15),(0,16,17,19),(0,22,5,27),(15,27,33,30),(37,27,40,31),(31,14,33,15)]
GROUNDTOP=[(0,0,29,15),(30,3,50,5),(31,14,33,14),(0,16,11,16),(9,19,11,19),(0,22,5,22),(15,27,33,28),(37,27,37,27)]
inr=lambda x,y,rs: any(a<=x<=c and b<=y<=d for a,b,c,d in rs)
GENTLE={'slope_l','slope_r','islope_l','islope_r'}
def cell(x,y):
    if (x,y) in OV: return OV[x,y],'hand: '+WHY[x,y]
    k=kinds(x,y)
    if 'hurtsolid' in k: return 'SPIKE','hurtsolid'
    if 'slippery' in k: return 'ICE','slippery'
    if 'solid' in k: return 'GROUND','solid'
    sl=[n for n in k if 'slope' in n]
    if sl:
        if sl[0] in GENTLE: return ('GROUND' if op(x,y)>0.5 else 'AIR'),'gentle slope, %d%% filled'%round(op(x,y)*100)
        return 'AIR','steep slope'
    if not k and x>0 and set(kinds(x-1,y))&GENTLE: return ('GROUND' if op(x,y)>0.5 else 'AIR'),'gentle slope (2nd half), %d%% filled'%round(op(x,y)*100)
    if k==['solidtop']: return ('GROUND','top of terrain (one-way in the game)') if inr(x,y,GROUNDTOP) else ('SEMI','solidtop')
    if 'climb' in k or 'climb_net' in k: return 'VINE','climb'
    if 'swim' in k: return 'AIR','swim'
    if inr(x,y,FILL) and op(x,y)>=0.75: return 'GROUND','inside of terrain (no collision in the game)'
    return 'AIR','no rule'
rel=sorted({tuple(map(int,k.split(','))) for k in set(T)|set(B)|set(col)},key=lambda p:(p[1],p[0]))
out={}; why={}
for x,y in rel: out[f'{x},{y}'],why[f'{x},{y}']=cell(x,y)
assert all(v in NT.BYNAME for v in out.values()), set(out.values())-set(NT.BYNAME)
assert 'GROUND_TOP' not in out.values()
json.dump(out,open(_T+'/tilemap.json','w'),indent=0,separators=(',',':'))
json.dump(why,open('why.json','w'))
cnt=collections.Counter(out.values()); print(len(out),dict(cnt.most_common()))
print('no rule:',[(k,T.get(k,0),B.get(k,0),round(op(*map(int,k.split(','))),2)) for k in out if why[k]=='no rule'])
print('unused overrides:',len([p for p in OV if f'{p[0]},{p[1]}' not in out]))
