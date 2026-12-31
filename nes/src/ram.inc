; all variables
.segment "ZEROPAGE"
t0: .res 1
t1: .res 1
t2: .res 1
t3: .res 1
t4: .res 1
t5: .res 1
t6: .res 1
t7: .res 1
p0: .res 2
p1: .res 2
p2: .res 2
; interrupts
frame_ready: .res 1     ; main sets it when a frame's updates are ready; the NMI clears it
nmi_count:   .res 1
screen_on:   .res 1
pal_dirty:   .res 1
irq_stage:   .res 1
irq_vec:     .res 2
jv:          .res 2
irq_vlo:     .res 4     ; this frame's four interrupt handlers
irq_vhi:     .res 4
irq_latch:   .res 3     ; [1],[2]: the scanline count to load for the interrupt after a split
sp_w1:       .res 3     ; [1] the split to the level, [2] the split where the level wraps in the name table
sp_w2:       .res 3
sp_w4:       .res 3
sp_w3:       .res 1
irq_dbl:     .res 1     ; lines after the first split at which the wrap follows (1..3), or 0
vq_len:      .res 1
vq_n:        .res 1
repaint:     .res 1     ; some writes were dropped: columns are redrawn one a frame
repaint_x:   .res 2
pend_n:      .res 1     ; cells waiting to be drawn
mmc3_sel:    .res 1
r6_cur:      .res 1
r7_cur:      .res 1
far_a:       .res 1
far_bank:    .res 1
pad:         .res 2
pad_new:     .res 2
pad_old:     .res 2
; camera and what is drawn
camx:        .res 2
camy:        .res 2
cam_col:     .res 2     ; camx / 16
cam_row:     .res 2     ; camy / 16
cam_rowm:    .res 1     ; cam_row mod 14: the name table row of the top cell row
col_lo:      .res 2     ; cell columns the name table holds: col_lo..col_hi
col_hi:      .res 2
win_left:    .res 2     ; the window: cells [win_left, +31] x [win_top, +15] are in `win`
win_top:     .res 2
rj_left:     .res 1     ; window slots still to read for the row being read in (0 = none)
rj_y:        .res 2
row_drawn:   .res 1
; the level
lvl_w:       .res 2
lvl_h:       .res 2
lvl_theme:   .res 1
lvl_music:   .res 1
lvl_flags:   .res 1
lvl_sx:      .res 2     ; start cell
lvl_sy:      .res 2
lvl_nwarp:   .res 1
lvl_warps:   .res 2     ; pointer to the warp table (same bank as the columns begin in)
lvl_bank:    .res 1     ; bank of column 0 ($FF: battery RAM, no banking)
lvl_hbank:   .res 1     ; bank of the header and warp table
lvl_cols:    .res 2
cbank:       .res 1     ; bank of the column p0 points into
; column decoding
dc_slot:     .res 1
dc_cell:     .res 1
; the backdrop: what an empty cell shows (see bd_open in scroll.s)
chr_view:    .res 1     ; the 2 KB picture page the level's cells are in, put in at the status bar's split
chr_back:    .res 1     ; the 2 KB picture page of the backdrop (tiles 128..), put back at the split
chr_hud:     .res 1     ; ... and what is there while the status bar is drawn: the same, or the editor's brush pictures
bdp:         .res 2     ; the map row
bdt0:        .res 2     ; the four tables: piece -> its four tiles
bdt1:        .res 2
bdt2:        .res 2
bdt3:        .res 2
bd_y:        .res 2     ; level row asked for
bd_bank:     .res 1
bd_save:     .res 2     ; the bank and X to put back
bd_wmask:    .res 1     ; cells across - 1
bd_shift:    .res 1     ; log2 of cells across
bd_h:        .res 1     ; cells down
bd_rep:      .res 1     ; 1: the picture repeats up and down; 0, 2: it stands on the level's bottom
bd_blank:    .res 1     ; the row asked for is above a sky
bd_maphi:    .res 1
bq:          .res 4     ; a cell's four tiles
dc_y:        .res 2
dc_n:        .res 1
dc_len:      .res 1
dc_cur:      .res 1
dc_run:      .res 1
dc_tok:      .res 1
wp:          .res 2
wy:          .res 1
fc_x:        .res 2
ml_count:    .res 1     ; entries used in the change log
ml_next:     .res 1
gx:          .res 2     ; cell coordinates for set_cell and friends
gy:          .res 2
oam_i:       .res 1
tgt_col:     .res 2
tgt_row:     .res 2
d0:          .res 1     ; scratch of the drawing routines
d1:          .res 1
d2:          .res 1
d3:          .res 1
d4:          .res 1
d5:          .res 1
d6:          .res 1
d7:          .res 1
vi_n:        .res 1
sp_n:        .res 1
spawn_on:    .res 1     ; spawners turn into actors as they scroll in (off in the editor)
nmi_late:    .res 1     ; debug: times the NMI's PPU work ran past the blank
; play
px:          .res 2     ; probe point, in pixels
py:          .res 2
pcell:       .res 1     ; the cell found there
phys:        .res 1     ; result of a move: bit 0 on the ground, bit 1 hit a wall, bit 2 hit the ceiling
cur:         .res 1     ; actor slot being worked on
plr:         .res 1     ; player being worked on (0, 1)
dxl:         .res 1
dxh:         .res 1
dyl:         .res 1
dyh:         .res 1
scrx:        .res 1
scry:        .res 1
spr_attr:    .res 1
spr_f:       .res 1
spr_f2:      .res 1     ; the right half of a picture two cells wide
spr_x0:      .res 1
spr_y0:      .res 1
spr_ysave:   .res 1
box_h:       .res 1     ; height of the box being moved (14 or 28)
rng:         .res 2
gstate:      .res 1
frame:       .res 1

.segment "OAM"
oam: .res 256

.segment "BSS"
win:      .res 512      ; win[(y & 15) * 32 + (x & 31)]
vq:       .res VQ_SIZE + 34  ; (34 spare: where a write that does not fit is dropped)  queued name table writes: [addr hi | $80 if downwards] [addr lo] [n] [n bytes] ... 0
palette:  .res 32
pend_xl:  .res PEND_MAX
pend_xh:  .res PEND_MAX
pend_yl:  .res PEND_MAX
pend_yh:  .res PEND_MAX
nx_vlo:   .res 4        ; next frame's split values, worked out by the main program, taken over by the NMI
nx_vhi:   .res 4
nx_latch: .res 3
nx_w1:    .res 3
nx_w2:    .res 3
nx_w4:    .res 3
nx_w3:    .res 1
nx_dbl:   .res 1
NX_SIZE = 22

NA = 14                 ; actor slots; 0 and 1 are the players
a_type:  .res NA
a_state: .res NA
a_xs:    .res NA        ; position: sub-pixel, pixel low, pixel high
a_xl:    .res NA
a_xh:    .res NA
a_ys:    .res NA
a_yl:    .res NA
a_yh:    .res NA
a_vxl:   .res NA        ; speed, 8.8 pixels a frame
a_vxh:   .res NA
a_vyl:   .res NA
a_vyh:   .res NA
a_timer: .res NA
a_dir:   .res NA        ; $40 = facing left (the sprite flip bit)
a_aux:   .res NA        ; change log entry of the spawner it came from, or $FF
a_anim:  .res NA
; players (index 0, 1)
p_pow:    .res 2        ; 0 small, 1 big, 2 fire
p_nowarp: .res 2        ; just out of a pipe or door: no going in again until the d-pad has been let go
p_inv:    .res 2        ; frames of blinking after a hit
p_star:   .res 2        ; star time left, in 4-frame steps
p_ground: .res 2
p_duck:   .res 2
p_joined: .res 2
p_climb:  .res 2
p_ride:   .res 2        ; slot of the platform stood on + 1
p_jump:   .res 2        ; rising with the button held
lives:    .res 1
coins:    .res 1
timer:    .res 2        ; seconds left, binary
timer_f:  .res 1
hud_dirty:.res 1
cur_file: .res 1        ; level in the directory; $FF = the level in battery RAM
cur_sec:  .res 1
nsec:     .res 1
sectab:   .res 3        ; bank, address of the file's section table
cp_on:    .res 1        ; checkpoint: section and cell
cp_sec:   .res 1
cp_x:     .res 2
cp_y:     .res 2
multi_x:  .res 1        ; the many-coin block being emptied
multi_y:  .res 1
multi_n:  .res 1
warp_i:   .res 1        ; warp taken (index + 1)
warp_t:   .res 1
play_exit:.res 1        ; why play ended: 1 cleared, 2 out of lives, 3 back to the editor/menu
from_edit:.res 1
two_p:    .res 1
fireballs:.res 1
cam_tx:   .res 2
cam_ty:   .res 2

.segment "WBSS"
; ---- $6000-$67FF: work memory (not kept).  Saved levels start at SAVE_BASE.
ml_xl:    .res 256      ; the change log: cells that are not what the level data says any more
ml_yl:    .res 256
ml_hi:    .res 256      ; x bits 8-11 in the low nibble, y bits 8-11 in the high one
ml_cell:  .res 256      ; $FF = free entry
colp_lo:  .res 32       ; where each window column's data begins
colp_hi:  .res 32
colp_bk:  .res 32
attr_sh:  .res 128      ; copy of both attribute tables
SAVE_BASE = $6800
SAVE_LEVEL = SAVE_BASE + 16    ; the level made in the editor (one section), after a small header
