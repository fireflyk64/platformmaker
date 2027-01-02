; The level in memory and on the screen.
;
; A level section is a row of columns.  Each column is  [n] [n tokens] [n]  where a token below $C0 is a cell
; and $C0+k repeats the cell before it k+1 more times; cells after the last token are air.  The length at both
; ends lets us step to the next column and to the one before.  In ROM a column never crosses an 8 KB bank:
; an $FF where a length should be (or reaching $BFFF) means "go on in the next bank", and the last byte of a
; bank says how many bytes before it are unused.
;
; `win` holds the 32 x 16 cells around the camera, indexed by the low bits of the cell coordinates.
; The name table holds 14 cell rows (wrapping at 224 lines, see kernel.s) and 32 columns.

.segment "CODE"

.assert <win = 0, error, "win must start on a page"

; ------------------------------------------------------------------ banks of column data
.proc map_cbank
    lda cbank
    bmi :+
    cmp r7_cur
    beq :+
    jmp set_r7
:   rts
.endproc

; p0 points where a column should begin: move on to the next bank if this one ends here
.proc col_fixup
    lda cbank
    bmi @ok
    lda p0+1
    cmp #$BF
    bne :+
    lda p0
    cmp #$FF
    beq @nextbank
:   ldy #0
    lda (p0),y
    cmp #$FF
    bne @ok
@nextbank:
    inc cbank
    lda #$00
    sta p0
    lda #$A0
    sta p0+1
    jmp map_cbank
@ok:
    rts
.endproc

; p0/cbank: from one column to the next
.proc col_next
    ldy #0
    lda (p0),y
    clc
    adc #2
    bcc :+
    inc p0+1
    clc
:   adc p0
    sta p0
    bcc :+
    inc p0+1
:   jmp col_fixup
.endproc

; p0/cbank: from one column to the one before
.proc col_prev
    lda cbank
    bmi @go
    lda p0
    bne @go
    lda p0+1
    cmp #$A0
    bne @go
    dec cbank
    jsr map_cbank
    lda #$FF
    sec
    sbc $BFFF
    sta p0
    lda #$BF
    sta p0+1
@go:
    dec16 p0
    ldy #0
    lda (p0),y                  ; the length at the end of the column before
    sta d0
    lda p0
    clc                         ; minus (length + 1)
    sbc d0
    sta p0
    bcs :+
    dec p0+1
:   rts
.endproc

; ------------------------------------------------------------------ opening a section
; A = bank ($FF for battery RAM), X/Y = address of the section header
;   0 width, 2 height, 4 theme, 5 music, 6 flags, 7 start x, 9 start y, 11 number of warps, 12.. warps (11 bytes each)
.proc level_open
    sta cbank
    sta lvl_hbank
    stx p0
    sty p0+1
    jsr map_cbank
    ldy #11
:   lda (p0),y
    sta lvl_w,y
    dey
    bpl :-
    lda p0
    clc
    adc #12
    sta p0
    sta lvl_warps
    bcc :+
    inc p0+1
:   lda p0+1
    sta lvl_warps+1
    ldx lvl_nwarp
    beq @cols
:   lda p0
    clc
    adc #11
    sta p0
    bcc :+
    inc p0+1
:   dex
    bne :--
@cols:
    jsr col_fixup
    lda cbank
    sta lvl_bank
    mov16 lvl_cols, p0
    rts
.endproc
.assert lvl_h = lvl_w + 2 && lvl_theme = lvl_w + 4 && lvl_sx = lvl_w + 7 && lvl_nwarp = lvl_w + 11, error, "header layout"

; ------------------------------------------------------------------ decoding
; wp = address of window row (A & 15)
.proc win_row
    and #15
    sta wy
    lsr
    lsr
    lsr
    clc
    adc #>win
    sta wp+1
    lda wy
    and #7
    asl
    asl
    asl
    asl
    asl
    sta wp
    rts
.endproc

; store A in the window at the current row, column dc_slot, and step down a row
.proc emit1
    ldy dc_slot
    sta (wp),y
    lda wy
    cmp #15
    beq @wrap
    inc wy
    lda wp
    clc
    adc #32
    sta wp
    bcc :+
    inc wp+1
:   rts
@wrap:
    lda #0
    sta wy
    sta wp
    lda #>win
    sta wp+1
    rts
.endproc

; rows dc_y .. dc_y+dc_n-1 of the column at p0 (bank mapped) into window column dc_slot.  Uses up dc_y, dc_n.
.proc decode_col
    lda dc_y
    jsr win_row
    ldy #0
    lda (p0),y
    sta dc_len
    lda #1
    sta dc_tok
    lda #C_AIR
    sta dc_cur
    lda dc_y+1
    bpl @tok
@neg:                           ; rows above the level are air
    lda #C_AIR
    jsr emit1
    dec dc_n
    beq @done
    inc dc_y
    bne @neg
    inc dc_y+1
@tok:
    lda dc_len
    beq @rest
    dec dc_len
    ldy dc_tok
    inc dc_tok
    lda (p0),y
    cmp #$C0
    bcs @rep
    sta dc_cur
    lda #1
    bne @run
@rep:
    sbc #$BF
@run:
    sta dc_run
    lda dc_y+1                  ; dc_y now counts the rows still to skip
    beq @lo
    lda dc_y
    sec
    sbc dc_run
    sta dc_y
    bcs @tok
    dec dc_y+1
    jmp @tok
@lo:
    lda dc_y
    beq @emit
    cmp dc_run
    bcc @part
    sbc dc_run
    sta dc_y
    jmp @tok
@part:
    lda dc_run
    sec
    sbc dc_y
    sta dc_run
    lda #0
    sta dc_y
@emit:
    lda dc_cur
    jsr emit1
    dec dc_n
    beq @done
    dec dc_run
    bne @emit
    beq @tok
@rest:
    lda #C_AIR
    jsr emit1
    dec dc_n
    bne @rest
@done:
    rts
.endproc

; is cell column fc_x inside the level?  carry clear = yes
.proc col_in_level
    lda fc_x+1
    bmi @no
    lda fc_x
    cmp lvl_w
    lda fc_x+1
    sbc lvl_w+1
    rts                         ; carry set when fc_x >= width
@no:
    sec
    rts
.endproc

; fill window column fc_x (all 16 rows).  p0/cbank must point at its data if it is inside the level.
.proc fill_col
    lda fc_x
    and #31
    sta dc_slot
    jsr col_in_level
    bcc @data
    lda win_top                 ; outside: a wall nobody sees
    jsr win_row
    lda #16
    sta dc_n
:   lda #C_STONE
    jsr emit1
    dec dc_n
    bne :-
    rts
@data:
    ldx dc_slot
    lda p0
    sta colp_lo,x
    lda p0+1
    sta colp_hi,x
    lda cbank
    sta colp_bk,x
    jsr map_cbank
    mov16 dc_y, win_top
    lda #16
    sta dc_n
    jsr decode_col
    jsr ml_apply_col
    lda spawn_on
    beq :+
    jmp spawn_scan_col
:   rts
.endproc

; p0/cbank = data of the window column in slot X
.proc colp_get
    lda colp_lo,x
    sta p0
    lda colp_hi,x
    sta p0+1
    lda colp_bk,x
    sta cbank
    jmp map_cbank
.endproc

; the window moved right: read in column fc_x (= the old right edge + 1)
.proc fill_col_right
    jsr col_in_level
    bcs @fill
    lda fc_x
    ora fc_x+1
    bne :+
    jsr col_first
    jmp @fill
:   lda fc_x
    sec
    sbc #1
    and #31
    tax
    jsr colp_get
    jsr col_next
@fill:
    jmp fill_col
.endproc
.proc fill_col_left
    jsr col_in_level
    bcs @fill
    lda fc_x
    clc
    adc #1
    and #31
    tax
    jsr colp_get
    jsr col_prev
@fill:
    jmp fill_col
.endproc
.proc col_first
    lda lvl_bank
    sta cbank
    mov16 p0, lvl_cols
    jmp map_cbank
.endproc

; ------------------------------------------------------------------ the change log
; cells the game has changed (blocks hit, coins taken, spawners used up) are kept here and laid over the
; level data whenever it is read again.
.proc ml_clear
    lda #0
    sta ml_count
    sta ml_next
    rts
.endproc

; lay the log over window column fc_x
.proc ml_apply_col
    ldx ml_count
    beq @done
    lda fc_x+1
    and #$0F
    sta d1
@loop:
    dex
    lda ml_xl,x
    cmp fc_x
    bne @next
    lda ml_hi,x
    and #$0F
    cmp d1
    bne @next
    lda ml_cell,x
    cmp #$FF
    beq @next
    jsr ml_put
@next:
    cpx #0
    bne @loop
@done:
    rts
.endproc

; lay the log over window row rj_y
.proc ml_apply_row
    ldx ml_count
    beq @done
    lda rj_y+1
    asl
    asl
    asl
    asl
    sta d1
@loop:
    dex
    lda ml_yl,x
    cmp rj_y
    bne @next
    lda ml_hi,x
    and #$F0
    cmp d1
    bne @next
    lda ml_cell,x
    cmp #$FF
    beq @next
    jsr ml_put
@next:
    cpx #0
    bne @loop
@done:
    rts
.endproc

; entry X of the log into the window, if its cell is inside.  Keeps X.
.proc ml_put
    lda ml_hi,x
    and #$0F
    sta d3
    lda ml_xl,x
    sec
    sbc win_left
    sta d2
    lda d3
    sbc win_left+1
    bne @out
    lda d2
    cmp #32
    bcs @out
    lda ml_hi,x
    lsr
    lsr
    lsr
    lsr
    sta d3
    lda ml_yl,x
    sec
    sbc win_top
    sta d2
    lda d3
    sbc win_top+1
    bne @out
    lda d2
    cmp #16
    bcs @out
    lda ml_yl,x
    jsr win_row
    lda ml_xl,x
    and #31
    tay
    lda ml_cell,x
    sta (wp),y
@out:
    rts
.endproc

; note that cell (gx, gy) is now A.  Returns X = the entry.
.proc ml_add
    sta d4
    lda gy+1
    asl
    asl
    asl
    asl
    sta d5
    lda gx+1
    and #$0F
    ora d5
    sta d5
    ldx ml_count
    beq @new
@find:
    dex
    lda ml_xl,x
    cmp gx
    bne @nf
    lda ml_yl,x
    cmp gy
    bne @nf
    lda ml_hi,x
    cmp d5
    bne @nf
    lda ml_cell,x
    cmp #$FF
    bne @set
@nf:
    cpx #0
    bne @find
@new:
    ldx ml_next
    cpx #255
    bne :+
    ldx #0
    stx ml_next
:   inc ml_next
    lda ml_count
    cmp #255
    beq :+
    cpx ml_count
    bcc :+
    inc ml_count
:   lda gx
    sta ml_xl,x
    lda gy
    sta ml_yl,x
    lda d5
    sta ml_hi,x
@set:
    lda d4
    sta ml_cell,x
    rts
.endproc

; ------------------------------------------------------------------ cells
; A = the cell at (gx, gy), which must be inside the window
.proc get_cell
    lda gy
    jsr win_row
    lda gx
    and #31
    tay
    lda (wp),y
    rts
.endproc

; A = what is left at cell (gx, gy) when what was there goes (a coin, a brick, a creature setting out): in a room
; with its dark wall (WINDOW) filled in, seen by the cell above, that wall; else nothing, and the backdrop shows
.proc bare_cell
    lda gy
    beq @air
    sec
    sbc #1
    jsr win_row
    lda gx
    and #31
    tay
    lda (wp),y
    cmp #C_WINDOW
    beq @out
    cmp #C_COIN_DARK            ; (a coin above in such a room)
    beq @dark
@air:
    lda #C_AIR
@out:
    rts
@dark:
    lda #C_WINDOW
    rts
.endproc

; make cell (gx, gy) A: in the window, in the log and on the screen
.proc set_cell
    pha
    lda gy
    jsr win_row
    lda gx
    and #31
    tay
    pla
    sta (wp),y
    jsr ml_add
    jmp draw_cell
.endproc

; ------------------------------------------------------------------ the backdrop
; A cell with no picture of its own shows the theme's backdrop: a picture 2..32 cells across and up to 27 down,
; made of at most 256 16x16 pieces.  It stands on the bottom of the level (above it there is nothing if it is a
; sky, and its top two rows go on if it is a wall: theme_repeat 0 and 2), or, a small pattern, repeats in both
; directions (theme_repeat 1).  Its data is in a bank of its own, at $A000:
;   four tables of 256 (the top left, top right, bottom left, bottom right tile of each piece), then the map.
; X = theme: note where its backdrop is, and put its tiles in the second half of the background's pictures
.proc bd_open
    lda theme_bank,x
    sta bd_bank
    lda theme_wmask,x
    sta bd_wmask
    lda theme_shift,x
    sta bd_shift
    lda theme_h,x
    sta bd_h
    lda theme_repeat,x
    sta bd_rep
    lda #0
    sta bdt0
    sta bdt1
    sta bdt2
    sta bdt3
    lda theme_hi,x
    sta bdt0+1
    clc
    adc #1
    sta bdt1+1
    adc #1
    sta bdt2+1
    adc #1
    sta bdt3+1
    adc #1
    sta bd_maphi
    lda theme_chr,x
    sta chr_back
    sta chr_hud
    lda theme_cells,x
    sta chr_view
    ldx #1
    jmp set_chr
.endproc
; the backdrop's bank in (keeps X), and the bank that was there back
.proc bd_in
    stx bd_save+1
    lda r7_cur
    sta bd_save
    lda bd_bank
    jsr set_r7
    ldx bd_save+1
    rts
.endproc
.proc bd_out
    stx bd_save+1
    lda bd_save
    jsr set_r7
    ldx bd_save+1
    rts
.endproc
; bdp = the map row for level row bd_y.  Keeps Y.
.proc bd_row
    lda #0
    sta bd_blank
    lda bd_rep
    cmp #1
    bne @stand
    ldx bd_h
    dex
    txa
    and bd_y
    jmp @have
@stand:
    lda bd_y                    ; row = bd_y + bd_h - lvl_h
    clc
    adc bd_h
    sta bdp
    lda bd_y+1
    adc #0
    sta bdp+1
    lda bdp
    sec
    sbc lvl_h
    tax
    lda bdp+1
    sbc lvl_h+1
    bmi @above
    bne @below
    cpx bd_h
    bcs @below
    txa
    jmp @have
@below:
    ldx bd_h
    dex
    txa
    jmp @have
@above:
    lda bd_rep
    bne :+
    inc bd_blank                ; a sky: nothing above the picture
    lda #0
    beq @have
:   lda bd_y                    ; a wall: its top two rows go on
    and #1
@have:
    sta bdp
    lda #0
    sta bdp+1
    ldx bd_shift
:   asl bdp
    rol bdp+1
    dex
    bne :-
    lda bdp+1
    clc
    adc bd_maphi
    sta bdp+1
    rts
.endproc
; bq = the four tiles of the backdrop at column A of the row bd_row was called for
.proc bd_get
    ldy bd_blank
    beq :+
    lda #0
    sta bq
    sta bq+1
    sta bq+2
    sta bq+3
    rts
:   and bd_wmask
    tay
    lda (bdp),y
    tay
    lda (bdt0),y
    sta bq
    lda (bdt1),y
    sta bq+1
    lda (bdt2),y
    sta bq+2
    lda (bdt3),y
    sta bq+3
    rts
.endproc

; ------------------------------------------------------------------ drawing into the name table
attr_keep: .byte %11111100, %11110011, %11001111, %00111111
attr_bits:                      ; [quadrant * 4 + palette]
    .byte $00,$01,$02,$03, $00,$04,$08,$0C, $00,$10,$20,$30, $00,$40,$80,$C0

; put palette of cell Y into the attribute copy.  d1 = name table row k, d0 = cell column (low byte).
; Returns X = index of the attribute byte in attr_sh.
.proc attr_set
    lda cell_pal,y
    sta d7
    lda d1
    and #1
    asl
    sta d6
    lda d0
    and #1
    ora d6
    sta d6                      ; quadrant 0..3
    asl
    asl
    ora d7
    sta d7                      ; index into attr_bits
    lda d1
    lsr
    asl
    asl
    asl
    sta d5
    lda d0
    and #15
    lsr
    ora d5
    sta d5
    lda d0
    and #16
    asl
    asl                         ; 64 for the second name table
    ora d5
    tax
    ldy d6
    lda attr_sh,x
    and attr_keep,y
    ldy d7
    ora attr_bits,y
    sta attr_sh,x
    rts
.endproc

; name table address of cell column d0, row d1 (0..13): d2 = hi, d3 = lo
.proc cell_addr
    lda d0
    and #16
    lsr
    lsr
    sta d2
    lda d1
    lsr
    lsr
    ora d2
    ora #$20
    sta d2
    lda d1
    and #3
    lsr
    ror
    ror
    sta d3                      ; (k & 3) << 6
    lda d0
    and #15
    asl
    ora d3
    sta d3
    rts
.endproc

; name table row of level row gy, if it is one of the 14 shown: carry clear and A = row
.proc row_on_nt
    lda gy
    sec
    sbc cam_row
    tax
    lda gy+1
    sbc cam_row+1
    bne @no
    cpx #NT_ROWS
    bcs @no
    txa
    clc
    adc cam_rowm
    cmp #NT_ROWS
    bcc :+
    sbc #NT_ROWS
:   clc
    rts
@no:
    sec
    rts
.endproc

; redraw cell (gx, gy) if the name table holds it
.proc draw_cell
    lda vq_len                  ; the vblank has time for a row or a column and little more:
    cmp #VQ_BUSY                ; when one is queued already, the cell waits for a later frame
    bcc draw_cell_now
    ldx pend_n
    cpx #PEND_MAX
    bcc :+
    lda #1                      ; too many waiting: repaint the lot instead
    sta repaint
    rts
:   lda gx
    sta pend_xl,x
    lda gx+1
    sta pend_xh,x
    lda gy
    sta pend_yl,x
    lda gy+1
    sta pend_yh,x
    inc pend_n
    rts
.endproc
.proc draw_cell_now
    jsr row_on_nt
    bcc *+5
    jmp @out
    sta d1
    lda gx                      ; col_lo <= gx <= col_hi ?
    sec
    sbc col_lo
    lda gx+1
    sbc col_lo+1
    bpl *+5
    jmp @out
    lda col_hi
    sec
    sbc gx
    lda col_hi+1
    sbc gx+1
    bpl *+5
    jmp @out
    lda gx
    sta d0
    jsr cell_addr
    jsr get_cell
    sta d4
    tay
    lda cell_bd,y
    beq @pic
    mov16 bd_y, gy              ; an empty cell: the backdrop
    jsr bd_in
    jsr bd_row
    lda gx
    jsr bd_get
    jsr bd_out
    jmp @put
@pic:
    lda cell_tl,y
    sta bq
    lda cell_tr,y
    sta bq+1
    lda cell_bl,y
    sta bq+2
    lda cell_br,y
    sta bq+3
@put:
    lda d2
    ldy d3
    ldx #2
    jsr vq_begin
    lda bq
    sta vq,x
    lda bq+1
    sta vq+1,x
    lda d3
    ora #$20
    tay
    lda d2
    ldx #2
    jsr vq_begin
    lda bq+2
    sta vq,x
    lda bq+3
    sta vq+1,x
    ldy d4
    jsr attr_set                ; X = attribute index
    stx d5
    txa
    and #$3F
    ora #$C0
    tay
    lda d5
    and #$40
    lsr
    lsr
    lsr
    lsr
    ora #$23
    ldx #1
    jsr vq_begin
    ldy d5
    lda attr_sh,y
    sta vq,x
@out:
    rts
.endproc

; draw cell column fc_x, all 14 rows, from the window
.proc draw_col
    lda fc_x
    sta d0
    and #31
    sta dc_slot
    lda #0
    sta d1
    jsr cell_addr               ; address of the top of the column
    lda d2
    ora #$80
    ldy d3
    ldx #28
    jsr vq_begin
    stx t0                      ; left tiles
    inc d3
    lda d2
    ora #$80
    ldy d3
    ldx #28
    jsr vq_begin
    stx t1                      ; right tiles
    lda cam_rowm
    sta d1                      ; name table row
    mov16 bd_y, cam_row
    jsr bd_in
    lda cam_row
    jsr win_row
    lda #NT_ROWS
    sta t2
@row:
    ldy dc_slot
    lda (wp),y
    tay
    sty dc_cell
    lda cell_bd,y
    beq @pic
    jsr bd_row                  ; an empty cell: the backdrop
    lda d0
    jsr bd_get
    jmp @put
@pic:
    lda cell_tl,y
    sta bq
    lda cell_tr,y
    sta bq+1
    lda cell_bl,y
    sta bq+2
    lda cell_br,y
    sta bq+3
@put:
    lda d1
    asl
    sta t3
    clc
    adc t0
    tax
    lda bq
    sta vq,x
    lda bq+2
    sta vq+1,x
    lda t3
    clc
    adc t1
    tax
    lda bq+1
    sta vq,x
    lda bq+3
    sta vq+1,x
    ldy dc_cell
    jsr attr_set
    ; next row
    inc16 bd_y
    lda wy
    clc
    adc #1
    jsr win_row
    inc d1
    lda d1
    cmp #NT_ROWS
    bcc :+
    lda #0
    sta d1
:   dec t2
    beq :+
    jmp @row
:   jsr bd_out
    ; the seven attribute bytes of this column
    lda d0
    and #16
    lsr
    lsr
    ora #$23
    sta t2                      ; address hi
    lda d0
    and #15
    lsr
    sta t3
    lda d0
    and #16
    asl
    asl
    ora t3
    sta t3                      ; index of the top one in attr_sh
    lda #7
    sta t4
@attr:
    lda t3
    and #$3F
    ora #$C0
    tay
    lda t2
    ldx #1
    jsr vq_begin
    ldy t3
    lda attr_sh,y
    sta vq,x
    lda t3
    clc
    adc #8
    sta t3
    dec t4
    bne @attr
    rts
.endproc

; draw level row whose window row is A and name table row X, columns col_lo..col_hi
.proc draw_row
    pha
    sec                         ; the level row: cam_row, or the 13th below it
    sbc cam_row
    and #15
    clc
    adc cam_row
    sta bd_y
    lda cam_row+1
    adc #0
    sta bd_y+1
    pla
    stx d1
    jsr win_row
    jsr bd_in
    jsr bd_row
    lda #1
    sta row_drawn
    lda #0
    sta t5                      ; pass: 0 top halves, 1 bottom halves
@pass:
    lda col_lo
    sta d0
    lda col_hi
    sec
    sbc col_lo
    clc
    adc #1
    sta t4                      ; columns left
@seg:
    lda d0
    and #15
    eor #15
    clc
    adc #1                      ; columns to the end of this name table
    cmp t4
    bcc :+
    lda t4
:   sta t6                      ; columns in this run
    jsr cell_addr
    lda t5
    beq :+
    lda d3
    ora #$20
    sta d3
:   lda t6
    asl
    tax
    lda d2
    ldy d3
    jsr vq_begin
    stx t7
    lda t6
    sta t3
@cell:
    lda d0
    and #31
    tay
    lda (wp),y
    tay
    sty dc_cell
    lda cell_bd,y
    beq @pic
    lda d0                      ; an empty cell: the backdrop
    jsr bd_get
    ldx t7
    lda t5
    bne @bbot
    lda bq
    sta vq,x
    lda bq+1
    sta vq+1,x
    jmp @adv
@bbot:
    lda bq+2
    sta vq,x
    lda bq+3
    sta vq+1,x
    ldy dc_cell
    jsr attr_set
    jmp @adv
@pic:
    ldx t7
    lda t5
    bne @bot
    lda cell_tl,y
    sta vq,x
    lda cell_tr,y
    sta vq+1,x
    bne @adv
    beq @adv
@bot:
    lda cell_bl,y
    sta vq,x
    lda cell_br,y
    sta vq+1,x
    sty t2
    jsr attr_set
@adv:
    inc t7
    inc t7
    inc d0
    dec t3
    bne @cell
    lda t4
    sec
    sbc t6
    sta t4
    beq :+
    jmp @seg
:   inc t5
    lda t5
    cmp #2
    beq :+
    jmp @pass
:   jsr bd_out
    ; attribute bytes, in runs within a name table
    lda col_lo
    lsr
    sta t0                      ; first attribute column (of 16 across both tables)
    lda col_hi
    lsr
    sec
    sbc t0
    and #15
    clc
    adc #1
    sta t4                      ; how many
@arun:
    lda t0
    and #7
    eor #7
    clc
    adc #1
    cmp t4
    bcc :+
    lda t4
:   sta t6
    lda d1
    lsr
    asl
    asl
    asl
    sta t1
    lda t0
    and #7
    ora t1
    sta t1                      ; index within the table
    ora #$C0
    tay
    lda t0
    and #8
    lsr
    ora #$23
    ldx t6
    jsr vq_begin
    lda t0
    and #8
    asl
    asl
    asl
    ora t1
    tay                         ; index in attr_sh
    lda t6
    sta t3
:   lda attr_sh,y
    sta vq,x
    iny
    inx
    dec t3
    bne :-
    lda t0
    clc
    adc t6
    sta t0
    lda t4
    sec
    sbc t6
    sta t4
    bne @arun
    rts
.endproc

; ------------------------------------------------------------------ reading a new window row, a few columns a frame
.proc row_job_step
    lda rj_left
    bne :+
    rts
:   lda #11
    sta t0
@col:
    lda #32
    sec
    sbc rj_left
    sta dc_slot                 ; window slot
    sec
    sbc win_left
    and #31
    clc
    adc win_left
    sta fc_x
    lda win_left+1
    adc #0
    sta fc_x+1                  ; the level column in that slot
    lda rj_y
    jsr win_row
    jsr col_in_level
    bcc @data
    lda #C_STONE
    ldy dc_slot
    sta (wp),y
    bne @next
@data:
    ldx dc_slot
    jsr colp_get
    mov16 dc_y, rj_y
    lda #1
    sta dc_n
    jsr decode_col
@next:
    dec rj_left
    beq @last
    dec t0
    bne @col
    rts
@last:
    jsr ml_apply_row
    lda spawn_on
    beq :+
    jmp spawn_scan_row
:   rts
.endproc
.proc row_job_finish
:   lda rj_left
    beq :+
    jsr row_job_step
    jmp :-
:   rts
.endproc

; ------------------------------------------------------------------ following the camera
; camx, camy have moved (by less than a cell): bring the window and the name table along
.proc scroll_update
    lda #0
    sta row_drawn
    ldx #0
    jsr cam_div16
    ldx #2
    jsr cam_div16
@cols:
    lda tgt_col
    cmp cam_col
    bne :+
    lda tgt_col+1
    cmp cam_col+1
    beq @rows
:   lda tgt_col
    cmp cam_col
    lda tgt_col+1
    sbc cam_col+1
    bcc @left
    lda win_left
    clc
    adc #32
    sta fc_x
    lda win_left+1
    adc #0
    sta fc_x+1
    inc16 win_left
    inc16 cam_col
    jsr fill_col_right
    jmp @cols
@left:
    dec16 win_left
    dec16 cam_col
    mov16 fc_x, win_left
    jsr fill_col_left
    jmp @cols
@rows:
    lda tgt_row
    cmp cam_row
    bne :+
    lda tgt_row+1
    cmp cam_row+1
    beq @nt
:   jsr row_job_finish
    lda tgt_row
    cmp cam_row
    lda tgt_row+1
    sbc cam_row+1
    bcc @up
    lda win_top
    clc
    adc #16
    sta rj_y
    lda win_top+1
    adc #0
    sta rj_y+1
    inc16 win_top
    inc16 cam_row
    ldx cam_rowm                ; the row that scrolled out is where the new bottom row goes
    inc cam_rowm
    lda cam_rowm
    cmp #NT_ROWS
    bcc :+
    lda #0
    sta cam_rowm
:   lda #32
    sta rj_left
    lda cam_row
    clc
    adc #NT_ROWS-1
    jsr draw_row
    jmp @rows
@up:
    dec16 win_top
    dec16 cam_row
    mov16 rj_y, win_top
    dec cam_rowm
    bpl :+
    lda #NT_ROWS-1
    sta cam_rowm
:   lda #32
    sta rj_left
    ldx cam_rowm
    lda cam_row
    jsr draw_row
    jmp @rows
@nt:
    ; the name table should hold columns cam_col-1 .. cam_col+17
    lda cam_col
    sec
    sbc #1
    sta t0
    lda cam_col+1
    sbc #0
    sta t1
    lda col_lo
    sec
    sbc t0
    lda col_lo+1
    sbc t1
    bpl :+
    mov16 col_lo, t0
:   lda cam_col
    clc
    adc #17
    sta t2
    lda cam_col+1
    adc #0
    sta t3
    lda t2
    sec
    sbc col_hi
    lda t3
    sbc col_hi+1
    bpl :+
    mov16 col_hi, t2
:   lda row_drawn
    bne @job
    lda col_hi
    cmp t2
    bne @right
    lda col_hi+1
    cmp t3
    beq @tryleft
@right:
    inc16 col_hi
    mov16 fc_x, col_hi
    jsr draw_col
    jmp @job
@tryleft:
    lda col_lo
    cmp t0
    bne :+
    lda col_lo+1
    cmp t1
    beq @repaint
:   dec16 col_lo
    mov16 fc_x, col_lo
    jsr draw_col
    jmp @job
@repaint:
    ; nothing to scroll in: if writes were dropped earlier, redraw the columns, one a frame
    lda repaint
    beq @job
    cmp #1
    bne :+
    mov16 repaint_x, col_lo
    lda #2
    sta repaint
:   lda vq_len
    bne @job                    ; (only into an empty queue)
    mov16 fc_x, repaint_x
    jsr draw_col
    lda repaint_x
    cmp col_hi
    bne :+
    lda repaint_x+1
    cmp col_hi+1
    bne :+
    lda #0
    sta repaint
    beq @job
:   inc16 repaint_x
@job:
    ; cells that were waiting for room in the queue
:   lda pend_n
    beq :+
    lda vq_len
    cmp #VQ_BUSY
    bcs :+
    dec pend_n
    ldx pend_n
    lda pend_xl,x
    sta gx
    lda pend_xh,x
    sta gx+1
    lda pend_yl,x
    sta gy
    lda pend_yh,x
    sta gy+1
    jsr draw_cell_now
    jmp :-
:   jsr row_job_step
    jmp set_scroll
.endproc

.proc cam_div16                 ; tgt_col / tgt_row (X = 0 / 2) = camx / camy >> 4
    lda camx+1,x
    sta t1
    lda camx,x
    lsr t1
    ror
    lsr t1
    ror
    lsr t1
    ror
    lsr t1
    ror
    sta tgt_col,x
    lda t1
    sta tgt_col+1,x
    rts
.endproc
.assert camy = camx + 2 && tgt_row = tgt_col + 2, error, "camera layout"

; ------------------------------------------------------------------ a fresh view
; camx, camy are set; the picture is off.  Reads the window and draws the whole name table.
.proc view_init
    ldx #0
    jsr cam_div16
    ldx #2
    jsr cam_div16
    mov16 cam_col, tgt_col
    mov16 cam_row, tgt_row
    ; cam_rowm = cam_row mod 14
    mov16 t0, cam_row
@m: lda t1
    bne @sub
    lda t0
    cmp #NT_ROWS
    bcc @mdone
@sub:
    lda t0
    sec
    sbc #NT_ROWS
    sta t0
    bcs @m
    dec t1
    jmp @m
@mdone:
    sta cam_rowm
    lda cam_col
    sec
    sbc #7
    sta win_left
    lda cam_col+1
    sbc #0
    sta win_left+1
    lda cam_row
    sec
    sbc #1
    sta win_top
    lda cam_row+1
    sbc #0
    sta win_top+1
    lda #0
    sta rj_left
    sta pend_n
    sta repaint
    ; find the data of the first window column that is inside the level
    jsr col_first
    lda win_left+1
    bmi @fill
    mov16 t4, win_left
@walk:
    lda t4
    ora t5
    beq @fill
    jsr col_next
    dec16 t4
    jmp @walk
@fill:
    mov16 fc_x, win_left
    lda #32
    sta vi_n
@fcol:
    jsr fill_col
    jsr col_in_level
    bcs :+
    ldx dc_slot
    jsr colp_get
    jsr col_next
:   inc16 fc_x
    dec vi_n
    bne @fcol
    ; draw
    lda cam_col
    sec
    sbc #1
    sta col_lo
    sta fc_x
    lda cam_col+1
    sbc #0
    sta col_lo+1
    sta fc_x+1
    lda #19
    sta vi_n
@dcol:
    lda #0
    sta vq_len
    jsr draw_col
    ldx vq_len
    lda #0
    sta vq,x
    sta vq_len
    jsr flush_vq
    mov16 col_hi, fc_x
    inc16 fc_x
    dec vi_n
    bne @dcol
    jmp set_scroll
.endproc
