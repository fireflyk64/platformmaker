; hardware, constants and small macros
PPUCTRL = $2000
PPUMASK = $2001
PPUSTAT = $2002
OAMADDR = $2003
PPUSCRL = $2005
PPUADDR = $2006
PPUDATA = $2007
OAMDMA  = $4014
JOY1    = $4016
JOY2    = $4017

MMC3_SEL   = $8000
MMC3_DATA  = $8001
MMC3_MIRR  = $A000
MMC3_RAM   = $A001
MMC3_LATCH = $C000
MMC3_RELOAD= $C001
MMC3_IRQOFF= $E000
MMC3_IRQON = $E001

BANK_GAME  = 0
BANK_EDIT  = 1
BANK_SOUND = 2
BANK_LEVELS= 3          ; first of the level banks (at $A000)

CTRL_BASE = %10001000   ; NMI on, sprites from $1000, background from $0000

; the picture: lines 0-7 empty, 8-23 status bar, 24-231 the level (208 lines = 13 cells), 232-239 empty
HUD_SCROLL_Y = 216      ; so that line 8 shows row 224 of the name table (tile rows 28,29 hold the status bar)
VIEW_H   = 208
NT_ROWS  = 14           ; cell rows the name table holds for the level (224 pixels); the level wraps there, not at 240

BTN_A = $80
BTN_B = $40
BTN_SELECT = $20
BTN_START = $10
BTN_UP = $08
BTN_DOWN = $04
BTN_LEFT = $02
BTN_RIGHT = $01

VQ_SIZE = 176
VQ_BUSY = 80            ; with this much queued (a row or a column), single cells wait a frame
PEND_MAX = 8
VQ_SOFT = 40            ; a small update is put off when the queue already holds this much

.charmap ' ', 0
.repeat 10, i
  .charmap $30 + i, 1 + i
.endrepeat
.repeat 26, i
  .charmap $41 + i, 11 + i
.endrepeat
.charmap '-', 37
.charmap '.', 38
.charmap '!', 39
.charmap '*', 40
.charmap ':', 41
.charmap '?', 42
.charmap '/', 43
.charmap '>', 44

.macro ldax val
    lda #<(val)
    ldx #>(val)
.endmacro
.macro st16 dst, val
    lda #<(val)
    sta dst
    lda #>(val)
    sta dst+1
.endmacro
.macro mov16 dst, src
    lda src
    sta dst
    lda src+1
    sta dst+1
.endmacro
.macro inc16 v                  ; (zero page only: the branch skips a two-byte instruction)
    .assert v < $100, error, "inc16 needs a zero page variable"
    inc v
    bne *+4
    inc v+1
.endmacro
.macro dec16 v
    .assert v < $100, error, "dec16 needs a zero page variable"
    lda v
    bne *+4
    dec v+1
    dec v
.endmacro
; the same for variables outside the zero page
.macro inc16x v
    inc v
    bne *+5
    inc v+1
.endmacro
.macro dec16x v
    lda v
    bne *+5
    dec v+1
    dec v
.endmacro

; call a routine in another $8000 bank and come back to the bank we were in
.macro farcall bank, addr
    lda #bank
    ldx #<(addr)
    ldy #>(addr)
    jsr far_call
.endmacro
