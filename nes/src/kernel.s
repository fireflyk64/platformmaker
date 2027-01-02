; The kernel: start-up, the two interrupts, bank switching, the queue of name table writes, pads.
; Always mapped ($C000-$FFFF).

.segment "CODE"

; ------------------------------------------------------------------ start-up
.proc reset
    sei
    cld
    ldx #$FF
    txs
    inx
    stx PPUCTRL
    stx PPUMASK
    stx $4010
    lda #$40
    sta JOY2                    ; no APU frame interrupt
    sta MMC3_IRQOFF
    bit PPUSTAT
:   bit PPUSTAT
    bpl :-
    txa
:   sta $00,x
    sta $0100,x
    sta $0200,x
    sta $0300,x
    sta $0400,x
    sta $0500,x
    sta $0600,x
    sta $0700,x
    inx
    bne :-
:   bit PPUSTAT
    bpl :-
    lda #0
    sta MMC3_MIRR               ; name tables side by side
    lda #$80
    sta MMC3_RAM                ; battery RAM on, writable
    ; pictures: the font, the first backdrop, the hero's two pages, the creatures' two
    ldx #5
:   stx MMC3_SEL
    lda chr_init,x
    sta MMC3_DATA
    dex
    bpl :-
    lda #CHR_FONT
    sta chr_view
    lda #CHR_HERO_S
    sta hero_bk
    lda #CHR_HERO_B
    sta hero_bk+1
    lda #BANK_SOUND
    jsr set_r6
    jsr snd_boot
    lda #BANK_GAME
    jsr set_r6
    lda #BANK_LEVELS
    jsr set_r7
    jsr hide_sprites
    lda #CTRL_BASE
    sta PPUCTRL
    cli
    jmp main
.endproc
chr_init: .byte CHR_FONT, 16, CHR_HERO_S, CHR_HERO_B, CHR_EN, CHR_EN+1

; ------------------------------------------------------------------ banks
; A = bank to show at $8000 / $A000.  Safe against the NMI, which puts both registers back.
.proc set_r6
    sta r6_cur
    ldx #6
    stx mmc3_sel
    stx MMC3_SEL
    sta MMC3_DATA
    rts
.endproc
.proc set_r7
    sta r7_cur
    ldx #7
    stx mmc3_sel
    stx MMC3_SEL
    sta MMC3_DATA
    rts
.endproc
; picture page: X = MMC3 register 0..5, A = 1 KB page
.proc set_chr
    stx mmc3_sel
    stx MMC3_SEL
    sta MMC3_DATA
    rts
.endproc
; call Y:X in bank A (at $8000), return to the caller's bank.  The routine gets no arguments in registers.
.proc far_call
    stx jv
    sty jv+1
    ldx r6_cur
    stx far_bank
    jsr set_r6
    lda far_bank
    pha
    jsr @go
    pla
    jmp set_r6
@go: jmp (jv)
.endproc

; ------------------------------------------------------------------ frame handshake
; hand the frame's sprite and name table updates to the NMI and wait until it has taken them
.proc wait_frame
    lda #0
    ldx vq_len
    sta vq,x                    ; end mark
    lda #1
    sta frame_ready
:   lda frame_ready
    bne :-
    lda #0
    sta vq_len
    inc frame
    rts
.endproc

; picture off (after the next vblank), for writing to the PPU directly
.proc screen_off
    lda #0
    sta screen_on
    jsr wait_frame
    rts
.endproc
.proc screen_start
    lda #1
    sta screen_on
    sta pal_dirty
    jmp wait_frame
.endproc

; ------------------------------------------------------------------ NMI
.proc nmi
    pha
    txa
    pha
    tya
    pha
    inc nmi_count
    lda screen_on
    bne :+
    sta PPUMASK
    sta MMC3_IRQOFF
    lda frame_ready
    beq @jsound
    lda #0
    sta frame_ready
@jsound:
    jmp @sound
:   lda frame_ready
    beq @show
    ; sprites
    lda #0
    sta OAMADDR
    lda #>oam
    sta OAMDMA
    ; colours
    lda pal_dirty
    beq @nopal
    lda #CTRL_BASE
    sta PPUCTRL
    lda #$3F
    sta PPUADDR
    lda #0
    sta PPUADDR
    tax
:   lda palette,x
    sta PPUDATA
    inx
    cpx #32
    bne :-
    lda #0
    sta pal_dirty
@nopal:
    jsr flush_vq
    ; this frame's split values
    ldx #NX_SIZE-1
:   lda nx_vlo,x
    sta irq_vlo,x
    dex
    bpl :-
    lda nx_hero
    sta hero_bk
    lda nx_hero+1
    sta hero_bk+1
    lda #0
    sta frame_ready
@show:
    bit PPUSTAT
    lda #CTRL_BASE
    sta PPUCTRL
    lda #0
    sta PPUSCRL
    lda #HUD_SCROLL_Y
    sta PPUSCRL
    lda #%00010100              ; sprites only, until the status bar begins
    sta PPUMASK
    lda #0                      ; the status bar's letters; the split puts the level's cells there (chr_view)
    sta MMC3_SEL                ; (the select register is put back at the end of the NMI)
    lda #CHR_FONT
    sta MMC3_DATA
    lda #1                      ; tiles 128..: the backdrop, or in the editor the brush pictures
    sta MMC3_SEL
    lda chr_hud
    sta MMC3_DATA
    sta MMC3_IRQOFF
    lda #8                      ; fires at the end of line 7
    sta MMC3_LATCH
    sta MMC3_RELOAD
    sta MMC3_IRQON
    lda #0
    sta irq_stage
@sound:
    ; The splits must not wait for the music, so interrupts are on from here.  The split writes the MMC3's select
    ; register and puts back what mmc3_sel says: every select written here goes into mmc3_sel first.
    lda mmc3_sel
    pha                         ; what the interrupted code had selected
    lda #2
    sta mmc3_sel
    sta MMC3_SEL
    cli
    lda hero_bk                 ; the two players' poses (no sprite is as high up as this may run into the picture)
    sta MMC3_DATA
    lda #3
    sta mmc3_sel
    sta MMC3_SEL
    lda hero_bk+1
    sta MMC3_DATA
    lda #6
    sta mmc3_sel
    sta MMC3_SEL
    lda #BANK_SOUND
    sta MMC3_DATA
    jsr snd_update              ; (maps the song's bank at $A000 itself: register 7, through mmc3_sel)
    lda #7
    sta mmc3_sel
    sta MMC3_SEL
    lda r7_cur                  ; the game's own bank back at $A000 (set_r7 stores r7_cur before it writes)
    sta MMC3_DATA
    lda #6
    sta mmc3_sel
    sta MMC3_SEL
    lda r6_cur
    sta MMC3_DATA
    pla
    sta mmc3_sel
    sta MMC3_SEL
    pla
    tay
    pla
    tax
    pla
    rti
.endproc

; ------------------------------------------------------------------ scanline interrupts
; Four a frame, in irq_vlo/irq_vhi: background on (line 8), split to the level (line 24),
; split where the level wraps inside the name table (if it does), picture off (line 232).
; A split is four writes; the last two must land in the horizontal blank of the line before
; the one that shows the new scroll.  The cycle counts on the right are from the handler's first instruction.
.proc irq
    pha                         ; 3
    txa                         ; 5
    pha                         ; 8
    tya                         ; 10
    pha                         ; 13
    sta MMC3_IRQOFF             ; 17  acknowledge
    sta MMC3_IRQON              ; 21
    ldx irq_stage               ; 24
    inc irq_stage               ; 29
    lda irq_vlo,x               ; 33
    sta irq_vec                 ; 36
    lda irq_vhi,x               ; 40
    sta irq_vec+1               ; 43
    jmp (irq_vec)               ; 48
.endproc

.proc irq_bgon
    lda #%00011110
    sta PPUMASK
    lda #14                     ; next: 14 lines on, at the end of line 22
    sta MMC3_LATCH
irq_exit:
    pla
    tay
    pla
    tax
    pla
    rti
.endproc
irq_exit = irq_bgon::irq_exit

.proc irq_split
    lda irq_latch,x             ; 52
    sta MMC3_LATCH              ; 56
    lda sp_w1,x                 ; 60
    sta PPUADDR                 ; 64
    lda sp_w2,x                 ; 68
    sta PPUSCRL                 ; 72
    lda sp_w3                   ; 75
    ldy sp_w4,x                 ; 79
    ldx #1                      ; 81
    stx MMC3_SEL                ; 85
    ldx chr_back                ; 88
    stx MMC3_DATA               ; 92: the backdrop's tiles back (two thirds along the status bar's last line: the
    ldx #0                      ; 94  editor's brush picture, which is why they were away, is at its left end)
    stx MMC3_SEL                ; 98: picture register 0, for the write below
    nop                         ; 100
    nop                         ; 102
    sta PPUSCRL                 ; 106
    sty PPUADDR                 ; 110: in the blank of the next line
    lda chr_view                ; 113
    sta MMC3_DATA               ; 117: the level's cells in place of the status bar's letters, still in the blank
    lda mmc3_sel                ; 120
    sta MMC3_SEL                ; 124: the select register as the interrupted code left it
    ldy irq_dbl                 ; 127  (cycles now counted from the PPUADDR write above: 17)
    beq irq_exit                ; 19
    ; the level wraps 1..3 lines below its first line: do that split here too
    inc irq_stage               ; 24
    lda sp_w1+2                 ; 27
    sta PPUADDR                 ; 31
    lda #0                      ; 33
    sta PPUSCRL                 ; 37
    lda sp_w3                   ; 40
    ldx sp_w4+2                 ; 43
    ; wait (y lines of 113.67 cycles) less what is spent around the loop
    dey                         ; 45
    beq @last                   ; 47 (+1 taken)
@line:
    jsr delay100                ; 100
    nop                         ;
    nop                         ;
    nop                         ; 106
    bit t0                      ; 109
    dey                         ; 111
    bne @line                   ; 114 (113 on the way out)
    nop                         ; evens out the taken branch above
@last:
    jsr delay12                 ; from 48: 60
    jsr delay12                 ; 72
    jsr delay12                 ; 84
    jsr delay12                 ; 96
    nop                         ; 98
    nop                         ; 100
    nop                         ; 102
    nop                         ; 104
    nop                         ; 106
    sta PPUSCRL                 ; 110
    stx PPUADDR                 ; 114
    jmp irq_exit
.endproc

.proc irq_end
    jsr delay12                 ; one line more, so that the picture goes off in the blank after a whole line
    jsr delay12                 ; and not part of the way along one
    jsr delay12
    jsr delay12
    jsr delay12
    lda #0
    sta PPUMASK
    sta MMC3_IRQOFF
    jmp irq_exit
.endproc

delay100:                       ; jsr + this = 100 cycles
    jsr delay12
    jsr delay12
    jsr delay12
    jsr delay12
    jsr delay12
    jsr delay12
    jsr delay12                 ; 84 + 12 (own jsr/rts) = 96
    nop
    nop
delay12:
    rts

; ------------------------------------------------------------------ the split values for the next frame
; from camx, camy and cam_rowm.  Called once per frame by whoever moves the camera.
.proc set_scroll
    lda camy
    and #15
    sta t0
    lda cam_rowm
    asl
    asl
    asl
    asl
    ora t0                      ; y0: 0..223, the name table line at the top of the view
    sta nx_w2+1
    sta t0
    lda camx+1
    and #1
    asl
    asl
    sta nx_w1+1
    sta nx_w1+2
    lda camx
    sta nx_w3
    lsr
    lsr
    lsr
    sta nx_w4+2                 ; wrap: line 0, same column
    sta t1
    lda t0
    and #$F8
    asl
    asl
    ora t1
    sta nx_w4+1
    lda #0
    sta nx_w2+2
    sta nx_dbl
    ; which interrupts
    st16 t2, irq_end
    lda #<irq_bgon
    sta nx_vlo
    lda #>irq_bgon
    sta nx_vhi
    lda #<irq_split
    sta nx_vlo+1
    lda #>irq_split
    sta nx_vhi+1
    lda t2
    sta nx_vlo+2
    sta nx_vlo+3
    lda t3
    sta nx_vhi+2
    sta nx_vhi+3
    lda #208                    ; from line 23 to the end of line 231
    sta nx_latch+1
    lda t0
    cmp #17
    bcc @done                   ; the view ends before the name table does
    cmp #221
    bcc @two
    lda #224
    sec
    sbc t0
    sta nx_dbl                  ; wraps within three lines: one handler does both
    bne @done
@two:
    lda #<irq_split
    sta nx_vlo+2
    lda #>irq_split
    sta nx_vhi+2
    lda #223
    sec
    sbc t0
    sta nx_latch+1              ; second split at the end of line 246 - y0
    lda t0
    sec
    sbc #16
    sta nx_latch+2              ; then on to line 231
@done:
    rts
.endproc

; ------------------------------------------------------------------ name table queue
; entry: [addr hi, bit 7 = write downwards] [addr lo] [n 1..32] [n bytes]; a 0 ends the list
flush_vq:
    ldx #0
flush_next:
    lda vq,x
    beq flush_done
    bpl flush_across
    ldy #CTRL_BASE | 4
    sty PPUCTRL
    and #$7F
    bne flush_addr
flush_across:
    ldy #CTRL_BASE
    sty PPUCTRL
flush_addr:
    sta PPUADDR
    lda vq+1,x
    sta PPUADDR
    ldy vq+2,x
    inx
    inx
    inx
    lda vq_copy_lo,y
    sta jv
    lda vq_copy_hi,y
    sta jv+1
    jmp (jv)
flush_done:
    rts
vq_copy:
.repeat 32
    lda vq,x
    sta PPUDATA
    inx
.endrepeat
    jmp flush_next
vq_copy_lo:
.repeat 33, i
    .byte <(vq_copy + (32 - i) * 7)
.endrepeat
vq_copy_hi:
.repeat 33, i
    .byte >(vq_copy + (32 - i) * 7)
.endrepeat

; begin an entry: A = addr hi (| $80 downwards), Y = addr lo, X = n.  Returns X = index of the first data byte;
; the caller stores n bytes at vq,x.. itself.
.proc vq_begin
    stx vq_n
    pha
    lda vq_len                  ; no room: the write is dropped (its bytes go to the spare space after the queue)
    clc                         ; and the screen is repainted over the next frames
    adc vq_n
    bcs @full
    cmp #VQ_SIZE-4
    bcs @full
    pla
    ldx vq_len
    sta vq,x
    tya
    sta vq+1,x
    lda vq_n
    sta vq+2,x
    inx
    inx
    inx
    txa
    clc
    adc vq_n
    sta vq_len
    rts
@full:
    pla
    lda #1
    sta repaint
    ldx #VQ_SIZE
    rts
.endproc

; ------------------------------------------------------------------ pads
.proc read_pads
    lda pad
    sta pad_old
    lda pad+1
    sta pad_old+1
    ldx #1
    stx JOY1
    dex
    stx JOY1
    ldx #8
:   lda JOY1
    and #3
    cmp #1
    rol pad
    lda JOY2
    and #3
    cmp #1
    rol pad+1
    dex
    bne :-
    ldx #1
:   lda pad_old,x
    eor #$FF
    and pad,x
    sta pad_new,x
    dex
    bpl :-
    rts
.endproc

; ------------------------------------------------------------------ sprites
.proc hide_sprites
    lda #$F8
    ldx #0
:   sta oam,x
    inx
    inx
    inx
    inx
    bne :-
    stx oam_i
    lda #CHR_HERO_S             ; each player's drawing puts his own pose here
    sta nx_hero
    lda #CHR_HERO_B
    sta nx_hero+1
    rts
.endproc

; ------------------------------------------------------------------ direct PPU helpers (picture off)
; fill both name tables with tile 0 and attributes with 0; status bar rows get palette 3
.proc clear_nt
    lda #CTRL_BASE & $7F        ; no NMI needed, but harmless; keep increment 1
    lda #$20
    sta PPUADDR
    lda #0
    sta PPUADDR
    ldy #8
    tax
:   sta PPUDATA
    inx
    bne :-
    dey
    bne :-
    ; colour set 1 (greys and white) everywhere: the status bar and the menus are written in it.  The level's
    ; cells bring their own as they are drawn.
    lda #$55
    ldx #127
:   sta attr_sh,x
    dex
    bpl :-
    ldy #$23
@table:
    sty PPUADDR
    ldx #$C0
    stx PPUADDR
:   sta PPUDATA
    inx
    bne :-
    cpy #$27
    beq :+
    ldy #$27
    bne @table
:   rts
.endproc

; write the text at Y:A (ends with $FF) to the name table address that begins it (hi, lo); picture off
.proc put_text
    sta p0
    sty p0+1
    ldy #0
    lda (p0),y
    sta PPUADDR
    iny
    lda (p0),y
    sta PPUADDR
    iny
:   lda (p0),y
    cmp #$FF
    beq :+
    sta PPUDATA
    iny
    bne :-
:   rts
.endproc
