; An original NES platformer with a built-in level editor.  MMC3, 8 KB battery RAM.
.p02
.include "defs.inc"
.include "tiles.inc"
.include "sprites.inc"
.include "ram.inc"
.include "sound_ids.inc"

.segment "HEADER"
    .byte $4E, $45, $53, $1A      ; "NES" (the font character map must not touch this)
    .byte 32                    ; 32 x 16 KB PRG
    .byte 16                    ; 16 x 8 KB CHR
    .byte $42, $00              ; mapper 4, battery
    .byte 0, 0, 0, 0, 0, 0, 0, 0

.segment "CHR"
    .incbin "chr.bin"

.segment "LEVELS"
    .incbin "levels.bin"
.segment "BACKDROP"
    .incbin "backdrops.bin"

.segment "VECTORS"
    .word nmi, reset, irq

.include "kernel.s"
.include "scroll.s"
.segment "CODE"
CELL_TABLES
SPRITE_TABLES
THEME_TABLES

.ifdef SCROLLTEST
.include "scrolltest.s"
.else
.include "actors.s"
.include "game.s"
.include "player.s"
.include "edit.s"
.endif

.segment "SOUND"
.ifdef NOSOUND
snd_song_req = $0100
snd_sfx_req = $0101
snd_pause = $0102
snd_active = $0103
snd_boot:
snd_update:
    rts
.else
.include "sound_glue.s"
.endif

; Variables added later go here, after all the others: the sound bank's bytes (which the browser's importer checks)
; hold the addresses of those before.
.segment "ZEROPAGE"
hero_bk:  .res 2        ; nx_hero, taken over by the NMI with the frame's sprites
.segment "BSS"
nx_hero:  .res 2        ; the picture pages of player 1's and player 2's pose
p_af:     .res 2        ; distance gone since the last step (sub-pixel, pixels),
p_ad:     .res 2
p_as:     .res 2        ; the step of the walk, run or stroke he is at,
p_throw:  .res 2        ; frames left of throwing a fire ball
p_grow:   .res 2        ; ... and of growing
p_slide:  .res 2        ; sliding down the goal pole
warp_e:   .res 2        ; the pipe being gone into: where its mouth is (y, or x if it lies on its side),
warp_c:   .res 2        ; x of a player in the middle of it
w_side:   .res 1        ; coming out of a pipe on its side: 2 to the left, 3 to the right, else 0
flag_on:  .res 1        ; a goal pole has been seen: its flag's place and, once the goal is reached, the foot of the pole
flag_x:   .res 2
flag_y:   .res 2
flag_end: .res 2
ed_tap:   .res 1        ; SELECT is down and nothing else has been pressed with it
ed_hold:  .res 1        ; frames it has been held
ed_keys:  .res 1        ; 1 = the status line shows what goes with SELECT
ed_offer: .res 1        ; START has been offered out of turn
ed_say:   .res 1        ; whose name the status line shows: 0 the brush, 1 the tune, 2 the backdrop
ed_q:     .res 1
