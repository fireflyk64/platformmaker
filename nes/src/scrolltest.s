; test build: fly the camera over the first level with the pad (B = fast)
.segment "CODE"
spawn_scan_col:
spawn_scan_row:
    rts
test_pal:
    .byte $21,$07,$17,$29, $21,$07,$17,$27, $21,$0A,$1A,$2A, $21,$0F,$10,$30
    .byte $21,$0F,$16,$36, $21,$0F,$1A,$36, $21,$0F,$27,$30, $21,$0F,$10,$30
hud_text: .byte $23, $82, "SCROLL TEST  0123456789", $FF
.proc main
    jsr screen_off
    jsr clear_nt
    ldx #0                      ; the first theme's backdrop behind the cells
    jsr bd_open
    lda #CHR_CELLS
    sta chr_view
    ldx #31
:   lda test_pal,x
    sta palette,x
    dex
    bpl :-
    lda #<hud_text
    ldy #>hud_text
    jsr put_text
    lda #$23
    sta PPUADDR
    lda #$F8
    sta PPUADDR
    lda #$FF
    ldx #8
:   sta PPUDATA
    dex
    bne :-
    ; first level, first section: directory at $A000 in the first level bank
    lda #BANK_LEVELS
    jsr set_r7
    lda $A003+17
    pha
    lda $A003+18
    sta p0
    lda $A003+19
    sta p0+1
    pla
    jsr set_r7
    ldy #0
    lda (p0),y
    pha
    iny
    lda (p0),y
    tax
    iny
    lda (p0),y
    tay
    pla
    jsr level_open
    jsr ml_clear
    lda #0
    sta camx
    sta camx+1
    sta camy
    sta camy+1
    sta spawn_on
    jsr view_init
    jsr screen_start
@loop:
    jsr read_pads
    lda #1
    sta t4
    lda pad
    and #BTN_B
    beq :+
    lda #7
    sta t4
:   lda pad
    and #BTN_RIGHT
    beq :+
    lda camx
    clc
    adc t4
    sta camx
    bcc :+
    inc camx+1
:   lda pad
    and #BTN_LEFT
    beq :+
    lda camx
    sec
    sbc t4
    sta camx
    bcs :+
    dec camx+1
:   lda pad
    and #BTN_DOWN
    beq :+
    lda camy
    clc
    adc t4
    sta camy
    bcc :+
    inc camy+1
:   lda pad
    and #BTN_UP
    beq :+
    lda camy
    sec
    sbc t4
    sta camy
    bcs :+
    dec camy+1
:   ; keep inside the level
    lda camx+1
    bpl :+
    lda #0
    sta camx
    sta camx+1
:   lda camy+1
    bpl :+
    lda #0
    sta camy
    sta camy+1
:   jsr scroll_update
    jsr wait_frame
    jmp @loop
.endproc
