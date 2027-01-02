"""The cell codes of a level: the one list the assembler, the art tool and the level converter share.

A level is a grid of cells, one byte each (0..191).  A cell is terrain, a block, scenery or a
"spawner" that turns into a moving thing when it scrolls into view.

Each entry: (code, NAME, class, arg, gfx)
  class  what the engine does with it (CL_* below)
  arg    for blocks: what is inside (IT_*); for spawners: the actor type is code - SPAWN
  gfx    where its 16x16 background picture comes from (see below and art.py), or None for nothing
"""
CL = dict(AIR=0, SOLID=1, TOP=2, HURT=3, KILL=4, COIN=5, BLOCK=6, HIDDEN=7, CLIMB=8, SPAWN=9,
          SPRING=10, GOAL=11, CHECK=12, AXE=13, NOTE=14, ICE=15, BRICK=16, DOOR=17)
IT = dict(NONE=0, COIN=1, MUSH=2, FLOWER=3, STAR=4, ONEUP=5, MULTI=6, VINE=7, POISON=8)
SPAWN = 0x60
NCELL = 0xC0

# where a cell's picture comes from (tools/art.py reads these from the PC game's art)
SP = lambda name, frame=0, part=0: dict(src=("spr", name, frame, part))     # a sprite; part: which 16 lines of a tall one, from the top
TS = lambda slot: dict(src=("slot", slot))                                   # a slot "column,row" of the tileset
AUTO = lambda name=None, nth=0: dict(src=("auto", name, nth))                # the tileset slot the levels use most for this cell (or for `name`)

CELLS = [
    (0x00, "AIR", "AIR", 0, None),
    (0x01, "GROUND_TOP", "SOLID", 0, TS("1,4")),
    (0x02, "GROUND", "SOLID", 0, TS("1,5")),
    (0x03, "STONE", "SOLID", 0, SP("block_bump")),
    (0x04, "USED", "SOLID", 0, SP("qblock_empty")),
    (0x05, "SEMI", "TOP", 0, AUTO()),
    (0x06, "BRIDGE", "SOLID", 0, SP("bridge")),
    (0x07, "SPIKE", "HURT", 0, AUTO()),
    (0x08, "LAVA_TOP", "KILL", 0, SP("lava")),
    (0x09, "LAVA", "KILL", 0, AUTO()),
    (0x0A, "NOTE", "NOTE", 0, SP("noteblock")),
    (0x0B, "ICE", "ICE", 0, AUTO()),
    (0x0C, "CLOUD", "TOP", 0, AUTO()),
    (0x0D, "SPRING", "SPRING", 0, SP("spring")),
    (0x0E, "VINE", "CLIMB", 0, AUTO()),
    (0x0F, "COIN", "COIN", 0, SP("coin")),
    (0x10, "BRICK", "BRICK", "NONE", SP("brick")),
    (0x11, "BRICK_MULTI", "BRICK", "MULTI", SP("brick")),
    (0x12, "BRICK_MUSH", "BRICK", "MUSH", SP("brick")),
    (0x13, "BRICK_FLOWER", "BRICK", "FLOWER", SP("brick")),
    (0x14, "BRICK_STAR", "BRICK", "STAR", SP("brick")),
    (0x15, "BRICK_1UP", "BRICK", "ONEUP", SP("brick")),
    (0x16, "BRICK_VINE", "BRICK", "VINE", SP("brick")),
    (0x17, "BRICK_COIN", "BRICK", "COIN", SP("brick")),
    (0x18, "Q_COIN", "BLOCK", "COIN", SP("qblock")),
    (0x19, "Q_MUSH", "BLOCK", "MUSH", SP("qblock")),
    (0x1A, "Q_FLOWER", "BLOCK", "FLOWER", SP("qblock")),
    (0x1B, "Q_STAR", "BLOCK", "STAR", SP("qblock")),
    (0x1C, "Q_1UP", "BLOCK", "ONEUP", SP("qblock")),
    (0x1D, "Q_MULTI", "BLOCK", "MULTI", SP("qblock")),
    (0x1E, "Q_VINE", "BLOCK", "VINE", SP("qblock")),
    (0x1F, "Q_POISON", "BLOCK", "POISON", SP("qblock")),
    (0x20, "HID_COIN", "HIDDEN", "COIN", None),
    (0x21, "HID_MUSH", "HIDDEN", "MUSH", None),
    (0x22, "HID_FLOWER", "HIDDEN", "FLOWER", None),
    (0x23, "HID_STAR", "HIDDEN", "STAR", None),
    (0x24, "HID_1UP", "HIDDEN", "ONEUP", None),
    (0x25, "HID_VINE", "HIDDEN", "VINE", None),
    (0x26, "BRICK_BLUE", "BRICK", "NONE", SP("bluebrick")),
    (0x28, "PIPE_TL", "SOLID", 0, AUTO()),
    (0x29, "PIPE_TR", "SOLID", 0, AUTO()),
    (0x2A, "PIPE_L", "SOLID", 0, AUTO()),
    (0x2B, "PIPE_R", "SOLID", 0, AUTO()),
    (0x2C, "PIPE_BL", "SOLID", 0, AUTO()),
    (0x2D, "PIPE_BR", "SOLID", 0, AUTO()),
    (0x2E, "HPIPE_LT", "SOLID", 0, AUTO()),
    (0x2F, "HPIPE_LB", "SOLID", 0, AUTO()),
    (0x30, "HPIPE_T", "SOLID", 0, AUTO()),
    (0x31, "HPIPE_B", "SOLID", 0, AUTO()),
    (0x32, "HPIPE_RT", "SOLID", 0, AUTO()),
    (0x33, "HPIPE_RB", "SOLID", 0, AUTO()),
    (0x34, "POLE_TOP", "GOAL", 0, SP("flagpole", part=0)),
    (0x35, "POLE", "GOAL", 0, SP("flagpole", part=1)),
    (0x36, "CHECKPOINT", "CHECK", 0, SP("checkpoint", part=2)),
    (0x37, "AXE", "AXE", 0, SP("axe")),
    (0x38, "DOOR_TOP", "DOOR", 0, SP("door", part=0)),
    (0x39, "DOOR_BOT", "DOOR", 0, SP("door", part=1)),
    (0x3A, "CANNON", "SOLID", 0, AUTO()),
    (0x3B, "CASTLE", "SOLID", 0, AUTO()),
    (0x3C, "CHECK_ON", "AIR", 0, SP("checkpoint", part=0)),
    (0x3D, "WATER_TOP", "AIR", 0, SP("watertop")),
    (0x40, "BUSH", "AIR", 0, AUTO()),
    (0x41, "CLOUD_DECO", "AIR", 0, AUTO()),
    (0x42, "TREE_TOP", "AIR", 0, AUTO()),
    (0x43, "TREE_TRUNK", "AIR", 0, AUTO()),
    (0x44, "GRASS", "AIR", 0, AUTO()),
    (0x45, "FLOWER_DECO", "AIR", 0, AUTO()),
    (0x46, "FENCE", "AIR", 0, AUTO()),
    (0x47, "PINE", "AIR", 0, AUTO("TREE_TOP", 1)),
    (0x48, "MUSH_DECO", "AIR", 0, AUTO()),
    (0x49, "CACTUS", "AIR", 0, AUTO()),
    (0x4A, "SIGN", "AIR", 0, AUTO()),
    (0x4B, "CASTLE_BG", "AIR", 0, AUTO()),
    (0x4C, "CASTLE_TOP", "AIR", 0, AUTO("CASTLE_BG", 3)),
    (0x4D, "WINDOW", "AIR", 0, AUTO()),
    # spawners: code - SPAWN is the actor type (see actors.s)
    (0x60, "START", "SPAWN", 0, None),
    (0x61, "GOOMBA", "SPAWN", 0, None),
    (0x62, "KOOPA", "SPAWN", 0, None),
    (0x63, "KOOPA_RED", "SPAWN", 0, None),
    (0x64, "PARAGOOMBA", "SPAWN", 0, None),
    (0x65, "PARAKOOPA", "SPAWN", 0, None),
    (0x66, "PARAKOOPA_RED", "SPAWN", 0, None),
    (0x67, "BUZZY", "SPAWN", 0, None),
    (0x68, "SPINY", "SPAWN", 0, None),
    (0x69, "PIRANHA", "SPAWN", 0, None),
    (0x6A, "CHEEP", "SPAWN", 0, None),
    (0x6B, "BLOOPER", "SPAWN", 0, None),
    (0x6C, "BULLET", "SPAWN", 0, None),
    (0x6D, "PODOBOO", "SPAWN", 0, None),
    (0x6E, "FIREBAR_CW", "SPAWN", 0, None),
    (0x6F, "FIREBAR_CCW", "SPAWN", 0, None),
    (0x70, "HAMMER_BRO", "SPAWN", 0, None),
    (0x71, "LAKITU", "SPAWN", 0, None),
    (0x72, "PLATFORM_H", "SPAWN", 0, None),
    (0x73, "PLATFORM_V", "SPAWN", 0, None),
    (0x74, "PLATFORM_FALL", "SPAWN", 0, None),
    (0x75, "BOSS", "SPAWN", 0, None),
    (0x76, "THWOMP", "SPAWN", 0, None),
    (0x77, "BOO", "SPAWN", 0, None),
    (0x78, "MUSHROOM", "SPAWN", 0, None),
    (0x79, "ONEUP", "SPAWN", 0, None),
    (0x7A, "PIRANHA_DOWN", "SPAWN", 0, None),
    (0xBE, "COIN_DARK", "COIN", 0, SP("coin")),        # a coin in a room filled with the dark wall (WINDOW): see tools/skin.py see_through
    (0xBF, "LINK", "AIR", 0, None),
]
BYNAME = {c[1]: c[0] for c in CELLS}

# the editor's palette, in the order SELECT with up and down steps through it
EDITOR_PALETTE = ["GROUND", "STONE", "BRICK", "Q_COIN", "Q_MUSH", "Q_FLOWER", "Q_STAR", "Q_1UP", "Q_MULTI", "Q_VINE",
                  "BRICK_MULTI", "BRICK_STAR", "BRICK_1UP", "HID_COIN", "HID_1UP", "COIN", "SEMI", "CLOUD", "BRIDGE",
                  "SPIKE", "LAVA_TOP", "NOTE", "ICE", "SPRING", "VINE", "PIPE_TL", "HPIPE_LT", "PIPE_BL", "DOOR_TOP", "LINK",
                  "CHECKPOINT", "POLE_TOP", "AXE", "CANNON", "CASTLE", "BUSH", "CLOUD_DECO", "TREE_TOP", "TREE_TRUNK",
                  "GRASS", "FLOWER_DECO", "FENCE", "PINE", "CACTUS", "SIGN", "CASTLE_BG", "CASTLE_TOP", "WINDOW",
                  "START", "GOOMBA", "KOOPA", "KOOPA_RED", "PARAGOOMBA", "PARAKOOPA", "PARAKOOPA_RED", "BUZZY", "SPINY",
                  "PIRANHA", "CHEEP", "BLOOPER", "BULLET", "PODOBOO", "FIREBAR_CW", "FIREBAR_CCW", "HAMMER_BRO",
                  "PLATFORM_H", "PLATFORM_V", "PLATFORM_FALL", "BOSS", "THWOMP", "BOO", "MUSHROOM", "ONEUP"]

# the ones SELECT alone steps through: enough for a whole level.  START comes up only while the level has none
QUICK_PALETTE = ["START", "GROUND", "BRICK", "GOOMBA", "KOOPA", "PIPE_TL", "POLE_TOP"]
