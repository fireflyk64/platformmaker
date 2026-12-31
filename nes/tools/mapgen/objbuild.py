import os; _T=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); _ED=os.path.expanduser('~/dev/mario_editor')
import json,sys,collections
sys.path.insert(0,_T); sys.dont_write_bytecode=True
import tiles as NT
st=json.load(open('stats.json')); O=st['O']
ITEM={'MUSHROOM':'MUSH','FIRE FLOWER':'FLOWER','STAR':'STAR','1UP':'1UP','3UP':'1UP','BEANSTALK':'VINE','POISON SHROOM':'POISON'}
POWER=['LEAF','BEE SHROOM','SUPER CROWN','CLOUD FLOWER','SUPER FLOWER','CARROT','PENGUIN SUIT','BOOMERANG FLOWER','ROCK SHROOM','FROG SUIT','ICE FLOWER','PYRE FLOWER','BOMB SHROOM','PROPELLER SHROOM','SWOOPER SUIT','KARATE SUIT','TANOOKI SUIT','SHELL SUIT','ACORN','NINJA SUIT','HAMMER SUIT','WALL JUMP SHROOM',
       'RED YOSHI','GREEN YOSHI','YELLOW YOSHI','BLUE YOSHI','JUGEMU SHOE','KURIBO SHOE','BABURU SHOE']
OTHER=['SPRING','SUPER SPRING','P-SWITCH','KEY','E-SWITCH','PROPELLER BLOCK']       # things, not power-ups: the block just gives a coin
def mods(prefix, have, coin):
    m={}
    for k,v in ITEM.items(): m[k]=prefix+'_'+v if v in have else coin
    for k in POWER: m[k]=prefix+'_MUSH'
    for k in OTHER: m[k]=coin
    return m
Q=mods('Q',{'MUSH','FLOWER','STAR','1UP','VINE','POISON'},'Q_COIN')
BR=mods('BRICK',{'MUSH','FLOWER','STAR','1UP','VINE'},'BRICK_COIN'); BR['POISON SHROOM']='BRICK'
HID=mods('HID',{'MUSH','FLOWER','STAR','1UP','VINE'},'HID_COIN')
FREE={k:'MUSHROOM' for k in list(ITEM)+POWER}; FREE.update({'1UP':'ONEUP','3UP':'ONEUP','POISON SHROOM':None,'BEANSTALK':None})
M={}
def o(names,cell,note='',mods=None):
    for n in names.split('|'):
        assert n not in M, n
        M[n]=dict(cell=cell,mods=dict(mods or {}),note=note)
W='walker'
# ---- blocks
o('QUESTION BLOCK','Q_COIN','1 cell.',Q)
o('WINGED BLOCK','Q_COIN','A question block that flies about; here it stays put.',Q)
o('ROULETTE BLOCK','Q_MUSH','Gives whichever item is showing when hit.',Q)
o('LARGE BLOCK','Q_COIN','32x32 sprite: 2x2 cells, anchor = top-left cell. One item. Suggest the mapped cell at the anchor and USED/STONE in the other three.',Q)
o('TRIPLE BLOCK','Q_COIN','48x16 sprite: 3 cells wide, anchor = left cell (x..x+2). One item for the whole block. Suggest the item cell in the middle (x+1) and Q_COIN either side.',Q)
o('TRIPLE HIDDEN BLOCK','HID_COIN','48x16 sprite: 3 cells wide, anchor = left cell (x..x+2), invisible until hit. One item.',HID)
o('HIDDEN BLOCK','HID_COIN','No HID_POISON cell: poison becomes a coin.',HID)
o('HIDDEN NOTE BLOCK|HIDDEN YELLOW NOTE BLOCK|HIDDEN WARP NOTE BLOCK','HID_COIN','Invisible note block; nearest is an invisible coin block (stays passable until hit).',HID)
o('BRICK','BRICK','No BRICK_POISON cell: poison becomes a plain brick.',BR)
o('BLUE BRICK|GREEN BRICK|RED BRICK','BRICK','Coloured brick.',BR)
o('BOMB BRICK','BRICK','Explodes and sets off its neighbours when hit; here a plain brick.',BR)
o('FLIP BLOCK','BRICK','Spins when hit and lets things through for a moment; nearest is a brick.',BR)
o('BRICK GOOMBA','GOOMBA','A walker hiding under a brick (16x19 sprite, 1 cell).')
o('BUMP BLOCK','STONE','Plain solid block. Any TEXT/DESTINATION modifier on its cell belongs to a warp marker on the same cell, not to the block.')
o('MULTICOIN BLOCK','Q_MULTI'); o('MULTICOIN SHROOM BLOCK','Q_MULTI','Many coins, then a mushroom.'); o('COIN CHAIN BLOCK','Q_MULTI','Lets out a trail of coins.')
o('NOTE BLOCK|YELLOW NOTE BLOCK','NOTE','A modifier is what it holds; NOTE has no contents.')
o('WARP NOTE BLOCK','NOTE','Bounces the hero to another section: 2 of 29 carry TEXT:ID,SECTION and are warp entrances like a WARP MARKER.')
o('GRAY BOMB BLOCK|GRAY BOOMERANG BLOCK|GRAY FEMALE BLOCK|GRAY FLOWER BLOCK|GRAY LEAF BLOCK|GRAY SHELL BLOCK|GRAY SHOE BLOCK|GRAY STAR BLOCK|GRAY SWITCH BLOCK','BRICK','UNSURE. Solid block that only the named power-up (or switch) removes. BRICK keeps it breakable; use STONE if they should be walls.')
o('ON OFF BLOCK','STONE','UNSURE. The switch that flips ON OFF PLATFORMs; here just a solid block.')
o('ON OFF PLATFORM','STONE','UNSURE. Solid only in one switch state (starting state not determined); 914 uses.')
o('P-PLATFORM',None,'Exists only while a P-switch runs.')
o('SPIKED BLOCK','SPIKE','32x32 sprite with origin 8,8 = one 16x16 block with spikes sticking out all round.')
o('ICE COIN','ICE','A coin frozen in a solid ice block.'); o('ICE MUNCHER','ICE','A frozen biter: a safe solid ice block.')
o('RIGHT CONVEYOR BELT','STONE','Solid; the belt movement is lost.')
o('DIG SAND',None,'UNSURE. Sand the hero digs down through; solid until dug. AIR keeps the way open; GROUND would close it.')
o('QUICKSAND',None,'UNSURE. Not solid: the hero sinks slowly and dies at the bottom. No such cell.')
o('COLLAPSING BRIDGE','BRIDGE','Sprite origin 0,8; 1 cell.')
o('DONUT','PLATFORM_FALL','1 cell; drops after being stood on.')
# ---- pickups
o('COIN','COIN'); o('P-COIN','COIN','UNSURE. A coin tied to the P-switch (becomes a block / only appears while it runs).')
o('BUBBLE COIN','COIN','32x32 bubble, anchor = top-left cell; the coin is one cell.')
o('BUBBLE ITEM','MUSHROOM','32x32 bubble, anchor = top-left cell, holding the modifier item (free pickup).',FREE)
o('3UP MOON','ONEUP','Free pickup worth three lives.')
o('KEY',None,'Opens LOCKED DOOR markers.'); o('P-SWITCH',None,'Switch.'); o('BLUE POW BLOCK',None,'Carried and thrown.'); o('PROPELLER BLOCK',None,'Carried item.')
o('BOMB TURNIP|LARGE TURNIP|STAR TURNIP',None,'Pulled out of the ground and thrown.')
# ---- player, goals
o('MARIO','START','16x32 sprite, anchor = TOP cell: he stands on the cell below the anchor (feet row = y+1).')
o('JUMP MARIO','START','Alternative start (hero jumps in). Occurs once.')
o('CHECKPOINT','CHECKPOINT','16x48 sprite: 3 cells tall, anchor = TOP cell; the ground is under y+2 (207 of 215). Put the cell at y+2.')
o('FLAGPOLE','POLE_TOP','16x160 sprite: 10 cells tall, anchor = TOP cell; fill POLE below it (y+1..y+9). kit.py puts the anchor 11 rows above the ground row.')
o('END CASTLE',None,'Scenery, 96x80 sprite with origin 48,64: 6 cells wide, 5 tall; anchor = bottom row, 4th column (covers x-3..x+2, y-4..y); ground is directly under the anchor row. Could be built from CASTLE_BG/CASTLE_TOP/DOOR cells.')
o('TOAD HOUSE',None,'Scenery/bonus house, 96x112 sprite with origin 40,80. Occurs once.')
o('AXE','AXE','20x19 sprite, 1 cell.')
o('VINE','VINE')
# ---- walkers
o('GOOMBA|GALOOMBA|SHY GUY|BLUE SHY GUY|BOBOMB|BOMB GUY|FLURRY|MECHAKOOPA|MONTY MOLE|NINJI|RED NINJI|SHOE GOOMBA|SNIFIT|GREY SNIFIT|WIGGLER|DINO TORCH|NIPPER|DRY BONES|CHARGING CHUCK|GOLD BOWSER STATUE','GOOMBA','Walker (or hopper) that can be stomped.')
o('REX|BIG SHY GUY|BIG BLUE SHY GUY','GOOMBA','32x32 sprite, anchor = TOP cell (stands on y+1), centred on the anchor cell\'s left edge.')
o('KOOPA|HYPER KOOPA|NOKOBON','KOOPA','16x32 sprite, anchor = feet cell.')
o('RED KOOPA','KOOPA_RED','16x32 sprite, anchor = feet cell.')
o('PARAGOOMBA|PARACHUTE GALOOMBA|BUBBLE GOOMBA|SWOOPER','PARAGOOMBA','Airborne and stompable.')
o('PARAKOOPA|JUMPING KOOPA|HYPER PARAKOOPA','PARAKOOPA'); o('RED PARAKOOPA','PARAKOOPA_RED')
o('NET KOOPA|HYPER NET KOOPA','PARAKOOPA','UNSURE. Climbs about on fence tiles (slots 34-36,27-31); a flyer is the nearest thing that stays in the air.')
o('RED NET KOOPA','PARAKOOPA_RED','UNSURE. As NET KOOPA.')
o('BUZZY BEETLE|BONY BEETLE','BUZZY'); o('SPINY|PORCUPO','SPINY'); o('CEILING SPINY','SPINY','Walks on the ceiling and drops.')
o('POKEY|GREEN POKEY','SPINY','UNSURE. A tall cactus that cannot be stomped.'); o('CHAIN CHOMP','SPINY','UNSURE. Tethered, lunges, cannot be stomped.')
# ---- plants and things that stay put
o('PIRANHA PLANT','PIRANHA','16x32 sprite; placed on the cell above the LEFT cell of a 2-wide pipe mouth (kit.py), drawn centred on the pipe.')
o('FIRE PIRANHA PLANT|JUMP PIRANHA PLANT','PIRANHA'); o('DOWN RED FIRE PIRANHA PLANT','PIRANHA_DOWN','Hangs from a pipe mouth pointing down.')
o('ROCKY WRENCH','PIRANHA','UNSURE. Pops up out of a hole and throws.')
o('JELECTRO','SPIKE','Still water hazard.'); o('URCHIN','SPIKE','UNSURE. 32x32 moving water hazard, anchor top-left.')
o('FALLING SPIKE','SPIKE','Hangs under a ceiling and drops when the hero is near.')
o('MOVING SAW|LINE GRINDER','SPIKE','UNSURE. Moving saw; here a still hazard.')
# ---- water
o('CHEEP CHEEP|GREEN CHEEP CHEEP|SPIKED CHEEP CHEEP|FISHBONE|RIP VAN FISH|PORCU PUFFER','CHEEP'); o('BLOOPER','BLOOPER')
# ---- shooters, fire
o('BULLET GENERATOR|BULLET BILL|HOMING BULLET BILL|DIAGONAL CANNON|BOBOMB CANNON','BULLET','1 cell.')
o('QUAD CANNON|LARGE CANNONBALL|TORPEDO TED','BULLET','32x32 launcher, anchor = top-left cell.')
o('BOWSER STATUE','BULLET','UNSURE. A statue that breathes a flame sideways.')
o('BOUNCE PODOBOO|FIRE SNAKE','PODOBOO'); o('LAVA LOTUS|VULCANO LOTUS','PODOBOO','UNSURE. Sits on the floor and throws fire upwards.')
o('UP ENGINE','PODOBOO','UNSURE. Airship burner: a 16x48 flame that shoots up from the anchor cell at intervals.')
o('FIREBAR|LARGE FIREBAR','FIREBAR_CW','Direction comes from a CLOCKWISE/COUNTERCLOCKWISE marker on the same cell.'); o('ROTODISC|BALL & CHAIN','FIREBAR_CW','Circles a centre.')
o('LAVA','LAVA_TOP','1 cell; fill LAVA below it to the bottom of the section.'); o('LAVA LEFT SLOPE|LAVA LEFT STEEP SLOPE','LAVA_TOP','Sloped lava surface (32x32 / 16x32 sprite, anchor top-left). One use each.')
o('HAMMER BRO|FIRE BRO|BOOMERANG BRO|AMAZING FLYING HAMMER BRO','HAMMER_BRO','16x32 sprite, anchor = feet cell.'); o('SLEDGE BRO','HAMMER_BRO','24x32 sprite, anchor = TOP cell (stands on y+1).')
o('MAGIKOOPA|RED PANSER','HAMMER_BRO','UNSURE. Stands and shoots.')
o('BOWSER','BOSS','32x48 sprite: 3 cells tall, anchor = TOP cell, centred on the anchor cell\'s left edge.')
o('BOOM BOOM|WENDY KOOPA|LUDWIG VON KOOPA|END BOSS','BOSS','32x32 or 48x32 sprite, anchor = TOP cell (stands on y+1).')
o('THWOMP','THWOMP','32x32 sprite: 2x2 cells, anchor = top-left.'); o('THWIMP','THWOMP','UNSURE. A 1-cell thwomp that hops in arcs.')
o('BOO|BOO CIRCLE','BOO'); o('BIG BOO','BOO','64x64 sprite: 4x4 cells, anchor = top-left.')
# ---- platforms, springs
o('MOVING PLATFORM|TOUCH-START MOVING PLATFORM','PLATFORM_H','48x16 sprite: 3 cells wide, anchor = left cell. Direction from an UP/DOWN/LEFT/RIGHT marker.')
o('ARROW PLATFORM','PLATFORM_H','32x16, anchor = left cell.'); o('SKULL RAFT','PLATFORM_H','1-cell raft that rides on lava.'); o('SPINNING PLATFORM','PLATFORM_H','UNSURE. 56x56 wheel of platforms.')
o('MOVING PIPE','PLATFORM_V','32x16 pipe mouth that rises and sinks, anchor = left cell.')
o('FALLING PLATFORM','PLATFORM_FALL','48x16 sprite: 3 cells wide, anchor = left cell.'); o('TIMED PLATFORM','PLATFORM_FALL','32x16; vanishes after the time in its TEXT modifier.')
o('SPRING|SUPER SPRING|TIMED SPRING','SPRING'); o('HIDDEN SPRING','SPRING','UNSURE. Invisible until touched.'); o('BOUNCER','SPRING','UNSURE. 40x32 bouncing thing.')
# ---- nothing sensible
o('BLUE TOAD NPC|GREEN TOAD NPC|RED TOAD NPC|YELLOW TOAD NPC|LUIGI NPC|PEACH NPC|ROSALINA NPC|WALUIGI NPC|BOWSER NPC|NONE NPC',None,'Talks (MESSAGE modifier).')
o('MESSAGE BLOCK',None,'Shows its MESSAGE modifier when hit.'); o('STORM GENERATOR',None,'Weather.'); o('ANGRY SUN',None,'Swoops across the screen.')
o('PHANTO',None,'Chases whoever holds the key.'); o('BIG SPARK|NET SPARK',None,'Runs round walls / fence.')
o('TOP BLOWPIPE|BOTTOM BLOWPIPE|RIGHT BLOWPIPE',None,'UNSURE. 32x16 (16x32) pipe mouth that blows a current.'); o('TOP FLIPPERS|BOTTOM FLIPPERS|LEFT FLIPPERS',None,'UNSURE. 64x32 (32x64) one-way gate.')
o('LEFT WALL TRIANGLE|RIGHT WALL TRIANGLE',None,'Lets the hero run up a wall.'); o('MOVING ROPE|TOUCH-START MOVING ROPE',None,'A rope to hang from that travels.')
assert set(M)==set(O),(set(O)-set(M),set(M)-set(O))
for k,v in M.items():
    for c in [v['cell']]+list(v['mods'].values()): assert c is None or c in NT.BYNAME,(k,c)
    v['mods']={a:b for a,b in v['mods'].items() if b}
    if not v['note']: v['note']='1 cell.'
out={k:M[k] for k in sorted(M)}
json.dump(out,open(_T+'/objmap.json','w'),indent=1)
c=collections.Counter(str(v['cell']) for v in M.values()); print(len(M),dict(c.most_common()))
print('UNSURE:',[k for k,v in M.items() if 'UNSURE' in v['note']])
