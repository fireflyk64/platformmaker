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
