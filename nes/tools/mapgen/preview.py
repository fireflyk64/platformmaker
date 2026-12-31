import os; _T=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); _ED=os.path.expanduser('~/dev/mario_editor')
import json,sys
from PIL import Image, ImageDraw
sys.path.insert(0,_T); sys.dont_write_bytecode=True
import tiles as NT
m=json.load(open(_T+'/tilemap.json'))
im=Image.open(_ED+'/reskin/art/gen_bg/bg_tiles.png').convert('RGBA')
S=3; C=16*S; MX,MY=22,14; LEG=70
CLS={c[1]:c[2] for c in NT.CELLS}
SCEN={c[1] for c in NT.CELLS if 0x40<=c[0]<0x60}|{'WATER_TOP'}
def group(cell):
    if cell=='AIR': return 'air'
    if 'PIPE' in cell: return 'pipe'
    if cell in SCEN: return 'scenery'
    if cell in('ICE',): return 'ice'
    if cell in('SEMI','CLOUD'): return 'one-way'
    if cell in('SPIKE','LAVA','LAVA_TOP'): return 'danger'
    if cell=='VINE': return 'climb'
    return 'solid'
COL={'solid':(220,50,50),'one-way':(40,120,255),'pipe':(30,200,60),'ice':(0,220,230),'danger':(255,0,255),'climb':(255,160,0),'scenery':(255,235,0),'air':(150,150,150)}
AB={'GROUND':'GND','CASTLE':'CSTL','STONE':'STON','CANNON':'CANN','SEMI':'SEMI','CLOUD':'CLD','SPIKE':'SPIK','LAVA':'LAVA','VINE':'VINE','ICE':'ICE','AIR':'air','BUSH':'BUSH','CLOUD_DECO':'cldD','TREE_TOP':'TREE','TREE_TRUNK':'TRNK','GRASS':'GRAS','FLOWER_DECO':'FLWR','FENCE':'FENC','MUSH_DECO':'MUSH','CACTUS':'CACT','SIGN':'SIGN','CASTLE_BG':'cBG','WINDOW':'WIND','WATER_TOP':'WATR',
    'PIPE_TL':'pTL','PIPE_TR':'pTR','PIPE_L':'pL','PIPE_R':'pR','PIPE_BL':'pBL','PIPE_BR':'pBR','HPIPE_LT':'hLT','HPIPE_LB':'hLB','HPIPE_T':'hT','HPIPE_B':'hB','HPIPE_RT':'hRT','HPIPE_RB':'hRB'}
o=Image.new('RGB',(MX+51*C,MY+32*C+LEG),(20,20,30)); d=ImageDraw.Draw(o)
for y in range(32):
    d.text((2,MY+y*C+18),str(y),fill=(255,255,255))
    for x in range(51):
        if y==0: d.text((MX+x*C+16,1),str(x),fill=(255,255,255))
        t=im.crop((x*16,y*16,x*16+16,y*16+16)).resize((C,C),Image.NEAREST)
        px,py=MX+x*C,MY+y*C; k=f'{x},{y}'
        if k not in m:
            base=Image.new('RGB',(C,C),(20,20,30)); base.paste(t,(0,0),t); base=Image.blend(base,Image.new('RGB',(C,C),(20,20,30)),0.75); o.paste(base,(px,py)); continue
        g=group(m[k]); c=COL[g]
        base=Image.new('RGB',(C,C),(60,70,100)); base.paste(t,(0,0),t)
        base=Image.blend(base,Image.new('RGB',(C,C),c),0.30 if g!='air' else 0.15); o.paste(base,(px,py))
        d.rectangle((px,py,px+C-1,py+C-1),outline=c)
        lab=AB[m[k]]; w=d.textlength(lab)
        d.rectangle((px+1,py+C-12,px+3+w,py+C-2),fill=(0,0,0)); d.text((px+2,py+C-13),lab,fill=c)
x=MX; y=MY+32*C+8
d.text((x,y),'tilemap.json over the tileset (3x).  Tint/outline = what the slot becomes; label = cell.  Dim slots are not mapped (never used, no collision).',fill=(255,255,255)); y+=16
for g,c in COL.items():
    d.rectangle((x,y,x+12,y+12),fill=c); d.text((x+16,y),g,fill=(255,255,255)); x+=110
y+=18; x=MX
items=[f'{v}={k}' for k,v in AB.items() if k in set(m.values())]
d.text((x,y),'  '.join(items[:19]),fill=(200,200,200)); d.text((x,y+14),'  '.join(items[19:]),fill=(200,200,200))
o.save(_T+'/tilemap_preview.png'); print(o.size)
