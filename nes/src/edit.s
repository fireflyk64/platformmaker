; The title menu and the level editor.  Bank EDIT (at $8000).
;
; The level being made lives in battery RAM in the same form the game plays it (see scroll.s), so there is
; nothing to save: every change is made to the stored columns themselves, and the bytes after it move up or down.

GS_TITLE = 0
GS_PLAY  = 1
GS_EDIT  = 2

.segment "BSS"
menu_sel:  .res 1
menu_file: .res 1
nfiles:    .res 1
ed_x:      .res 2               ; the cursor's cell
ed_y:      .res 2
ed_brush:  .res 1
ed_rep:    .res 2               ; pad repeat timer (second byte)
ed_end:    .res 2               ; address after the level's last byte
ed_cell:   .res 1
ed_old:    .res 1
ed_new:    .res 1
ed_delta:  .res 2
ed_hud:    .res 1
ed_valid:  .res 1               ; the cursor has been placed
ed_link:   .res 1               ; 1 = the first end of a pipe/door link is set
ed_lx:     .res 2
ed_ly:     .res 2
ed_lkind:  .res 1
ed_ak:     .res 1               ; the waiting end: which of link_cells it is, and its cell
ed_ax:     .res 2
ed_ay:     .res 2
ed_an:     .res 1               ; the pipe or door just placed: which of link_cells
ed_ux:     .res 2               ; the pipe or door being rubbed out
ed_uy:     .res 2
ecol = a_type                   ; one column, decoded (the editor has no actors): up to 224 rows
MAX_EDIT_H = 224
SAVE_LIMIT = $7FF0

.segment "WBSS"
enc:       .res 256             ; one column, encoded

.segment "EDIT"
BRUSH_NAMES

; ------------------------------------------------------------------ battery RAM
; header at SAVE_BASE: 'P' 'E' 1, then the address after the level.  A fresh cartridge gets an empty level.
.proc save_check
    lda SAVE_BASE
    cmp #$50
    bne new_level
    lda SAVE_BASE+1
    cmp #$45
    bne new_level
    lda SAVE_BASE+2
    cmp #1
    bne new_level
    rts
.endproc
; an empty level: 192 x 27, two rows of ground
.proc new_level
    lda #$50
    sta SAVE_BASE
    lda #$45
    sta SAVE_BASE+1
    lda #1
    sta SAVE_BASE+2
    ldx #11
:   lda @head,x
    sta SAVE_LEVEL,x
    dex
    bpl :-
    st16 p0, SAVE_LEVEL+12
    ldx #192
@col:
    ldy #5
:   lda @column,y
    sta (p0),y
    dey
    bpl :-
    lda p0
    clc
    adc #6
    sta p0
    bcc :+
    inc p0+1
:   dex
    bne @col
    lda p0
    sta SAVE_BASE+3
    lda p0+1
    sta SAVE_BASE+4
    lda #0
    sta ed_valid
    rts
@head:   .byte 192, 0, 27, 0, 0, 0, 0, 2, 0, 24, 0, 0
@column: .byte 4, C_AIR, $C0+23, C_GROUND_TOP, C_GROUND, 4
.endproc

; ------------------------------------------------------------------ text helpers
; text at Y:A into the queue (while the picture is on): [addr hi] [addr lo] [n] [n bytes]
.proc vq_text
    sta p0
    sty p0+1
    ldy #2
    lda (p0),y
    tax
    ldy #0
    lda (p0),y
    pha
    iny
    lda (p0),y
    tay
    pla
    jsr vq_begin
    ldy #2
    lda (p0),y
    sta t6
    iny
:   lda (p0),y
    sta vq,x
    inx
    iny
    dec t6
    bne :-
    rts
.endproc

; ------------------------------------------------------------------ the title menu
title_texts:
    .byte $20, $29, "PLATFORM MAKER", $FF
    .byte $20, $88, "1 PLAYER GAME", $FF
    .byte $20, $C8, "2 PLAYER GAME", $FF
    .byte $21, $08, "MAKE A LEVEL", $FF
    .byte $21, $48, "PLAY MY LEVEL", $FF
    .byte $21, $A2, "LEVEL", $FF
    .byte $21, $E8              ; (the small lines are pictures: tools/art.py, LABELS)
    LABEL_PICK
    .byte $FF, $22, $08
    LABEL_JOIN
    .byte $FF
    .byte 0
; the first theme's backdrop, its bottom 13 rows, over the whole menu screen (the screen is off)
.proc title_backdrop
    lda #27
    sta lvl_h
    lda #14
    sta bd_y
    lda #0
    sta lvl_h+1
    sta bd_y+1
    sta p1
    lda #$20
    sta p1+1                    ; name table address
    jsr bd_in
@row:
    jsr bd_row
    lda #0
    sta t5                      ; 0: the cells' top halves, 1: their bottom halves
@pass:
    lda p1+1
    sta PPUADDR
    lda p1
    sta PPUADDR
    lda #0
    sta t4
@cell:
    lda t4
    jsr bd_get
    ldx t5
    beq @top
    lda bq+2
    sta PPUDATA
    lda bq+3
    sta PPUDATA
    bne @next
    beq @next
@top:
    lda bq
    sta PPUDATA
    lda bq+1
    sta PPUDATA
@next:
    inc t4
    lda t4
    cmp #16
    bne @cell
    lda p1
    clc
    adc #32
    sta p1
    bcc :+
    inc p1+1
:   inc t5
    lda t5
    cmp #2
    bne @pass
    inc bd_y
    lda bd_y
    cmp #27
    bne @row
    jmp bd_out
.endproc

.proc title_run
    jsr screen_off
    jsr clear_nt
    lda #0
    sta lvl_theme
    sta camx
    sta camx+1
    sta camy
    sta camy+1
    sta cam_rowm
    sta snd_pause
    jsr theme_palette
    lda #CHR_FONT               ; the menu is letters all the way down
    sta chr_view
    lda #SONG_TITLE
    sta snd_song_req
    lda #$30                    ; the city has two tones: its palette's third colour is the letters' white
    sta palette+3
    lda #$23
    sta PPUADDR
    lda #$C0
    sta PPUADDR
    lda #0
    ldx #64
:   sta PPUDATA
    dex
    bne :-
    jsr title_backdrop
    st16 p1, title_texts
@txt:
    ldy #0
    lda (p1),y
    beq @txdone
    lda p1
    ldy p1+1
    jsr put_text                ; leaves Y at the $FF
    iny
    tya
    clc
    adc p1
    sta p1
    bcc @txt
    inc p1+1
    bne @txt
@txdone:
    lda #BANK_LEVELS
    jsr set_r7
    lda $A002
    sta nfiles
    lda menu_file
    cmp nfiles
    bcc :+
    lda #0
    sta menu_file
:   jsr hide_sprites
    jsr set_scroll
    jsr screen_start
    jsr @name
    jsr @cursor
@loop:
    jsr wait_frame
    jsr read_pads
    inc rng
    lda pad_new
    and #BTN_DOWN|BTN_SELECT
    beq :+
    jsr @uncursor
    inc menu_sel
    lda menu_sel
    and #3
    sta menu_sel
    jsr @cursor
:   lda pad_new
    and #BTN_UP
    beq :+
    jsr @uncursor
    dec menu_sel
    lda menu_sel
    and #3
    sta menu_sel
    jsr @cursor
:   lda pad_new
    and #BTN_RIGHT
    beq :+
    inc menu_file
    lda menu_file
    cmp nfiles
    bcc @nm
    lda #0
    sta menu_file
@nm:
    jsr @name
:   lda pad_new
    and #BTN_LEFT
    beq :++
    dec menu_file
    bpl :+
    ldx nfiles
    dex
    stx menu_file
:   jsr @name
:   lda pad_new
    and #BTN_START|BTN_A
    beq @loop
    lda #SFX_COIN
    sta snd_sfx_req
    lda #0
    sta from_edit
    sta two_p
    lda menu_file
    sta cur_file
    lda #GS_PLAY
    sta gstate
    lda menu_sel
    beq @done
    cmp #1
    bne :+
    sta two_p
    rts
:   cmp #2
    bne :+
    lda #GS_EDIT
    sta gstate
    rts
:   lda #$FF
    sta cur_file
@done:
    rts

@uncursor:
    lda #0
    beq :+
@cursor:
    lda #'>'
:   pha
    lda menu_sel                ; rows 4, 6, 8, 10: address $2086 + sel * $40
    lsr
    ror
    ror
    and #$C0
    clc
    adc #$86
    tay
    lda #$20
    adc #0
    ldx #1
    jsr vq_begin
    pla
    sta vq,x
    lda #SFX_CURSOR
    sta snd_sfx_req
    rts
@name:                          ; the picked level's name, from the directory
    lda #BANK_LEVELS
    jsr set_r7
    lda menu_file
    asl
    asl
    sta t0
    lda #0
    sta p0+1
    lda t0
    asl
    rol p0+1
    asl
    rol p0+1
    clc
    adc t0
    bcc :+
    inc p0+1
:   clc
    adc #3
    sta p0
    lda p0+1
    adc #$A0
    sta p0+1
    lda #$21
    ldy #$A8
    ldx #16
    jsr vq_begin
    ldy #0
:   lda (p0),y
    sta vq,x
    inx
    iny
    cpy #16
    bne :-
    rts
.endproc

; ------------------------------------------------------------------ the editor
ed_hud_text:
    .byte $23, $80, "                                ", $FF
    .byte $23, $A5
keys_text:
    LABEL_KEYS
KEYS_N = * - keys_text
    .byte $FF
.proc edit_run
    jsr screen_off
    lda #$FF
    sta cur_file
    ldx #<SAVE_LEVEL
    ldy #>SAVE_LEVEL
    jsr level_open
    lda SAVE_BASE+3
    sta ed_end
    lda SAVE_BASE+4
    sta ed_end+1
    jsr ml_clear
    lda #0
    sta spawn_on
    sta ed_link
    sta snd_pause
    sta ed_tap
    sta ed_hold
    sta ed_keys
    sta ed_offer
    sta ed_say
    lda #$FF
    sta snd_song_req            ; quiet while making
    jsr clear_nt
    lda #<ed_hud_text
    ldy #>ed_hud_text
    jsr put_text
    lda #<(ed_hud_text+35)
    ldy #>(ed_hud_text+35)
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
    jsr theme_palette
    jsr brush_page              ; the status line shows the brush's picture
    lda ed_valid
    bne :+
    mov16 ed_x, lvl_sx
    mov16 ed_y, lvl_sy
    lda #1
    sta ed_valid
:   jsr ed_clamp
    jsr ed_camera
    mov16 camx, cam_tx
    mov16 camy, cam_ty
    jsr view_init
    lda #1
    sta ed_hud
    jsr screen_start
@loop:
    jsr read_pads
    lda #0
    sta ed_rep                  ; set when the cursor may put and rub out this frame
    ; ---- SELECT let go with nothing else pressed: the next of the brushes one needs most
    lda pad
    and #BTN_SELECT
    bne @select
    sta ed_hold
    lda ed_tap
    beq :+
    lda #0
    sta ed_tap
    jsr ed_quick
:   jmp @move
    ; ---- SELECT held: up and down step through all the brushes, right is the next backdrop, left the next tune
@select:
    lda pad_new
    and #BTN_SELECT
    beq :+
    sta ed_tap
    lda #14                     ; a direction already held does not count at once
    sta ed_rep+1
:   lda ed_hold
    cmp #HOLD_KEYS
    bcs :+
    inc ed_hold
:   lda pad_new
    and #$0F|BTN_A|BTN_B|BTN_START
    beq :+
    lda #0
    sta ed_tap
:   lda pad_new
    and #BTN_START
    beq :+
    lda #GS_TITLE               ; SELECT + START: back to the title
    sta gstate
    rts
:   lda pad_new
    and #BTN_LEFT
    beq :+
    jsr ed_next_tune
:   lda pad_new
    and #BTN_RIGHT
    beq :+
    jsr ed_next_theme
    jsr screen_off              ; the whole picture again: the new backdrop is laid out differently
    jsr view_init
    lda #1
    sta ed_hud
    jsr screen_start
:   jsr ed_dir
    lda t0
    and #BTN_UP|BTN_DOWN
    beq @scroll0
    ldx #0
    stx ed_tap
    ldx ed_brush
    and #BTN_DOWN
    beq @up
    inx
    cpx #EDPAL_N
    bcc @step
    ldx #0
    beq @step
@up:
    dex
    bpl @step
    ldx #EDPAL_N-1
@step:
    jsr ed_take
@scroll0:
    jmp @scroll
@move:
    inc ed_rep
    lda pad
    beq :+
    jsr ed_quiet                ; back to work: the tune being tried stops, the brush's name is shown again
:
    jsr ed_dir
    sta t0
    and #BTN_RIGHT
    beq :+
    inc16x ed_x
:   lda t0
    and #BTN_LEFT
    beq :+
    dec16x ed_x
:   lda t0
    and #BTN_DOWN
    beq :+
    inc16x ed_y
:   lda t0
    and #BTN_UP
    beq :+
    dec16x ed_y
:   lda t0
    beq @scroll
    inc ed_hud
    jsr ed_clamp
@scroll:
    ; the picture follows the cursor first: rows and columns scrolling in go into the queue before any changed cells
    jsr hide_sprites
    jsr ed_camera
    ldx #0
    lda #8
    jsr ed_cam_axis
    ldx #2
    lda #8
    jsr ed_cam_axis
    jsr scroll_update
    lda ed_rep
    beq @draw
    ; ---- A puts, B rubs out
    lda pad
    and #BTN_A
    beq :+
    jsr ed_place
:   lda pad
    and #BTN_B
    beq :+
    jsr ed_erase
:   lda pad_new
    and #BTN_START
    beq @draw
    lda #GS_PLAY                ; try it
    sta gstate
    lda #1
    sta from_edit
    rts
@draw:
    jsr ed_sprites
    jsr ed_hud_update
    jsr ed_keys_update
    jsr wait_frame
    jmp @loop
.endproc
HOLD_KEYS = 12                  ; frames SELECT is held before the status line says what goes with it

; brush X from now on
.proc ed_take
    stx ed_brush
    jsr ed_quiet
    lda #1
    sta ed_hud
    lda #SFX_CURSOR
    sta snd_sfx_req
    rts
.endproc

; the status line names the brush again, and a tune being tried stops
.proc ed_quiet
    lda ed_say
    beq @out
    cmp #SAY_TUNE
    bne :+
    lda #SONG_STOP
    sta snd_song_req
:   lda #0
    sta ed_say
    lda #1
    sta ed_hud
@out:
    rts
.endproc
SAY_TUNE = 1
SAY_THEME = 2

; the next of quick_brushes, enough of them to make a whole level: START first, while the level has none
.proc ed_quick
    ldx #QUICK_N-1
    lda ed_brush
:   cmp quick_brushes,x
    beq :+
    dex
    bpl :-
:   inx                         ; (none of them: the first)
    cpx #QUICK_N
    bcc :+
    ldx #0
:   stx ed_q
    lda ed_offer                ; START out of turn, once
    beq :+
    cpx #0
    bne @take
:   jsr ed_has_start
    ldx ed_q
    bcs @has
    ldx #0
    lda #1
    sta ed_offer
    bne @take
@has:
    cpx #0
    bne @take
    inx
@take:
    lda quick_brushes,x
    tax
    jmp ed_take
.endproc

; carry set: the START mark is in the level (in the stored column where the level begins)
.proc ed_has_start
    lda #<(SAVE_LEVEL+12)
    sta p0
    lda #>(SAVE_LEVEL+12)
    sta p0+1
    ldx lvl_nwarp
    beq @cols
:   lda #11
    jsr @add
    dex
    bne :-
@cols:
    mov16 t0, lvl_sx
@col:
    lda t0
    ora t1
    beq @here
    ldy #0
    lda (p0),y
    clc
    adc #2
    bcc :+
    inc p0+1
    clc
:   jsr @add
    lda t0
    bne :+
    dec t1
:   dec t0
    jmp @col
@here:
    ldy #0
    lda (p0),y
    tay
    beq @no
:   lda (p0),y
    cmp #C_START
    beq @yes
    dey
    bne :-
@no:
    clc
@yes:                           ; (equal: carry set)
    rts
@add:
    clc
    adc p0
    sta p0
    bcc :+
    inc p0+1
:   rts
.endproc

; the level's next tune, played while it is being chosen
.proc ed_next_tune
    inc lvl_music
    ldx lvl_music
    cpx #NUM_LEVEL_MUSIC
    bcc :+
    ldx #0
    stx lvl_music
:   jsr tune_again
    bcs ed_next_tune
    ldx lvl_music
    stx SAVE_LEVEL+5
    lda tune_songs,x
    sta snd_song_req
    lda #SAY_TUNE
    sta ed_say
    sta ed_hud
    rts
.endproc

; carry set: tune lvl_music sounds the same as one before it (a skin may use one tune under many names)
.segment "CODE"
tune_songs:
    LEVEL_SONGS
.proc tune_again
    lda r6_cur
    pha
    lda #BANK_SOUND
    jsr set_r6
    ldx lvl_music
    ldy tune_songs,x
    cpy #SONG_STOP
    beq @new
    lda snd_song_bank-1,y
    sta t0
    lda snd_song_lo-1,y
    sta t1
    lda snd_song_hi-1,y
    sta t2
@look:
    dex
    bmi @new
    ldy tune_songs,x
    lda snd_song_bank-1,y
    cmp t0
    bne @look
    lda snd_song_lo-1,y
    cmp t1
    bne @look
    lda snd_song_hi-1,y
    cmp t2
    bne @look
    ldy #1
    bne @back
@new:
    ldy #0
@back:
    pla
    jsr set_r6
    cpy #1
    rts
.endproc
.segment "EDIT"

; A (and t0) = the directions that count this frame: new presses, and repeats when held
.proc ed_dir
    lda pad_new
    and #$0F
    beq :+
    ldx #14
    stx ed_rep+1
    sta t0
    rts
:   lda pad
    and #$0F
    beq @none
    dec ed_rep+1
    bne @none
    ldx #3
    stx ed_rep+1
    sta t0
    rts
@none:
    lda #0
    sta t0
    rts
.endproc

.proc ed_clamp
    lda ed_x+1
    bpl :+
    lda #0
    sta ed_x
    sta ed_x+1
:   lda ed_x
    cmp lvl_w
    lda ed_x+1
    sbc lvl_w+1
    bcc :+
    lda lvl_w
    sec
    sbc #1
    sta ed_x
    lda lvl_w+1
    sbc #0
    sta ed_x+1
:   lda ed_y+1
    bpl :+
    lda #0
    sta ed_y
    sta ed_y+1
:   lda ed_y
    cmp lvl_h
    lda ed_y+1
    sbc lvl_h+1
    bcc :+
    lda lvl_h
    sec
    sbc #1
    sta ed_y
    lda lvl_h+1
    sbc #0
    sta ed_y+1
:   rts
.endproc

; cam_tx, cam_ty: the cursor in the middle, inside the level
.proc ed_camera
    ldx #0
    jsr @one
    ldx #2
@one:
    lda ed_x+1,x
    sta t1
    lda ed_x,x
    asl
    rol t1
    asl
    rol t1
    asl
    rol t1
    asl
    rol t1
    sec
    sbc ed_half,x
    sta cam_tx,x
    lda t1
    sbc #0
    sta cam_tx+1,x
    bpl :+
    lda #0
    sta cam_tx,x
    sta cam_tx+1,x
:   ; not past (size - view): size * 16 - 256 or - 208
    lda lvl_w+1,x
    sta t1
    lda lvl_w,x
    sec
    sbc ed_view,x
    bcs :+
    dec t1
:   ldy t1
    bpl :+
    lda #0
    sta t1
:   asl
    rol t1
    asl
    rol t1
    asl
    rol t1
    asl
    rol t1
    sta t0
    cmp cam_tx,x
    lda t1
    sbc cam_tx+1,x
    bcs :+
    lda t0
    sta cam_tx,x
    lda t1
    sta cam_tx+1,x
:   rts
.endproc
ed_half: .byte 120, 0, 96
ed_view: .byte 16, 0, 13
.assert ed_y = ed_x + 2, error, "cursor layout"

; camx/camy (X = 0/2) towards the target by at most A (8: the scroller takes one cell a frame)
.proc ed_cam_axis
    sta t2
    lda cam_tx,x
    sec
    sbc camx,x
    sta t0
    lda cam_tx+1,x
    sbc camx+1,x
    bmi @neg
    bne @fwd
    lda t0
    cmp t2
    bcs @fwd
    sta t2
@fwd:
    lda camx,x
    clc
    adc t2
    sta camx,x
    bcc :+
    inc camx+1,x
:   rts
@neg:
    cmp #$FF
    bne @back
    lda #0
    sec
    sbc t0
    cmp t2
    bcs @back
    sta t2
@back:
    lda camx,x
    sec
    sbc t2
    sta camx,x
    bcs :+
    dec camx+1,x
:   rts
.endproc

; the tune (a level's music number: tools/level.js MUSIC_NAMES) the editor gives each backdrop
theme_tune:
    .byte 0, 1, 2, 3, 29, 35, 30, 7, 34, 15, 15, 30, 5, 12, 29, 34, 35, 35, 20, 36, 9, 10, 22, 28, 22, 37, 21, 24, 25, 37
    .assert * - theme_tune = NTHEMES, error, "a tune for every backdrop"
; the next backdrop; kept in the level's header
; the brushes' pictures for the status line: the ones that go with the cells' page in use
.proc brush_page
    lda chr_view
    cmp #CHR_CELLS
    bne :+
    lda #CHR_BRUSH-2
:   clc
    adc #2
    sta chr_hud
    rts
.endproc

.proc ed_next_theme
    jsr ed_quiet
    lda #SAY_THEME
    sta ed_say
    ldx lvl_theme               ; a tune that is not the backdrop's was chosen for the level: it stays
    lda theme_tune,x
    eor lvl_music
    sta t3
    inc lvl_theme
    lda lvl_theme
    cmp #NTHEMES
    bcc :+
    lda #0
:   sta lvl_theme
    sta SAVE_LEVEL+4
    tax
    lda t3
    bne :+
    lda theme_tune,x
    sta SAVE_LEVEL+5            ; and a tune to go with it
    sta lvl_music
:
    lda #0
    sta lvl_flags
    lda lvl_theme
    cmp #3
    bne :+
    lda #1                      ; the sea: everything is under water
    sta lvl_flags
:   lda lvl_flags
    sta SAVE_LEVEL+6
    jsr theme_palette
    jsr brush_page
    rts
.endproc

; ------------------------------------------------------------------ the status bar: brush name, cursor cell
.proc ed_hud_update
    lda ed_hud
    bne *+5
    jmp @out
    lda vq_len
    cmp #VQ_SOFT
    bcc *+5
    jmp @out
    lda #0
    sta ed_hud
    lda #$23
    ldy #$85
    ldx #14
    jsr vq_begin
    ldy ed_say                  ; the brush's name, or the tune's or backdrop's just chosen
    lda ed_brush
    dey
    bmi :+
    lda lvl_music
    dey
    bmi :+
    lda lvl_theme
:   sta t0                      ; * 14
    lda #0
    sta t1
    sta p0
    sta p0+1
    ldy #3                      ; 2 + 4 + 8
:   asl t0
    rol t1
    lda p0
    clc
    adc t0
    sta p0
    lda p0+1
    adc t1
    sta p0+1
    dey
    bne :-
    ldy ed_say
    lda p0
    clc
    adc @names_lo,y
    sta p0
    lda p0+1
    adc @names_hi,y
    sta p0+1
    ldy #0
:   lda (p0),y
    sta vq,x
    inx
    iny
    cpy #14
    bne :-
    ; cursor cell: X at $2394, Y at $2399
    lda #$23
    ldy #$94
    ldx #4
    jsr vq_begin
    mov16 t0, ed_x
    jsr @num
    lda #$23
    ldy #$99
    ldx #4
    jsr vq_begin
    mov16 t0, ed_y
    jsr @num
    ; the brush's picture at the left end, in its own palette (the tiles are the brush page's: chr_hud)
    lda #$23
    ldy #$82
    ldx #2
    jsr vq_begin
    ldy ed_brush
    lda brush_tl,y
    sta vq,x
    lda brush_tr,y
    sta vq+1,x
    lda #$23
    ldy #$A2
    ldx #2
    jsr vq_begin
    ldy ed_brush
    lda brush_bl,y
    sta vq,x
    lda brush_br,y
    sta vq+1,x
    lda #$23
    ldy #$F8
    ldx #1
    jsr vq_begin
    ldy ed_brush
    lda brush_pal,y
    sta vq,x
@out:
    rts
@names_lo: .byte <brush_names, <tune_names, <theme_names
@names_hi: .byte >brush_names, >tune_names, >theme_names
@num:                           ; t0/t1 as four digits at vq,x
    ldy #0
@th:
    lda t0
    sec
    sbc #<1000
    sta t2
    lda t1
    sbc #>1000
    bcc :+
    sta t1
    lda t2
    sta t0
    iny
    bne @th
:   tya
    clc
    adc #1
    sta vq,x
    ldy #0
@hu:
    lda t0
    sec
    sbc #100
    sta t2
    lda t1
    sbc #0
    bcc :+
    sta t1
    lda t2
    sta t0
    iny
    bne @hu
:   tya
    clc
    adc #1
    sta vq+1,x
    lda t0
    ldy #0
:   cmp #10
    bcc :+
    sbc #10
    iny
    bne :-
:   clc
    adc #1
    sta vq+3,x
    tya
    clc
    adc #1
    sta vq+2,x
    rts
.endproc

; the reminder of the buttons: another one while SELECT is held
.proc ed_keys_update
    ldy #0
    lda ed_hold
    cmp #HOLD_KEYS
    bcc :+
    iny
:   cpy ed_keys
    beq @out
    lda vq_len
    cmp #VQ_SOFT
    bcs @out
    sty ed_keys
    lda #$23
    ldy #$A5
    ldx #KEYS_N
    jsr vq_begin
    ldy #0
    lda ed_keys
    bne @held
:   lda keys_text,y
    sta vq,x
    inx
    iny
    cpy #KEYS_N
    bne :-
@out:
    rts
@held:
:   lda held_text,y
    sta vq,x
    inx
    iny
    cpy #KEYS_N
    bne :-
    rts
.endproc
held_text:
    LABEL_HELD
.assert * - held_text = KEYS_N, error, "the two reminders are equally long"

; ------------------------------------------------------------------ sprites: the cursor, and the cells that have no picture
.proc ed_sprites
    lda #0
    sta cur
    ; the cursor: four corners, blinking
    lda ed_x
    asl
    asl
    asl
    asl
    sec
    sbc camx
    sta t0
    lda ed_y
    asl
    asl
    asl
    asl
    sec
    sbc camy
    sta t1
    lda frame
    and #8
    beq @icons
    lda #3
    jsr @corner
    lda #$43
    jsr @corner
    lda #$83
    jsr @corner
    lda #$C3
    jsr @corner
@icons:
    lda ed_link                 ; the first end of a link being made: a steady mark there
    beq :+
    lda ed_lx
    asl
    asl
    asl
    asl
    sec
    sbc camx
    sta t0
    lda ed_ly
    asl
    asl
    asl
    asl
    sec
    sbc camy
    sta t1
    lda #1
    jsr @corner
    lda #$C1
    jsr @corner
:   ; spawners and hidden blocks in view
    lda #0
    sta t4                      ; row
@row:
    lda cam_row
    clc
    adc t4
    jsr win_row
    lda t4
    asl
    asl
    asl
    asl
    sta t6
    lda camy
    and #15
    sta t7
    lda t6
    sec
    sbc t7
    bcs *+5                ; cut by the top edge
    jmp @nextrow
    cmp #VIEW_H-15
    bcc *+5
    jmp @nextrow
    sta scry
    lda #0
    sta t5                      ; column
@col:
    lda cam_col
    clc
    adc t5
    and #31
    tay
    lda (wp),y
    cmp #$20
    bcs *+5
    jmp @next
    cmp #SPAWN_BASE+T_SHELL
    bcc *+5
    jmp @next                   ; (terrain cells: the background shows them)
    cmp #SPAWN_BASE
    bcs @spawner
    cmp #$26
    bcc *+5
    jmp @next
    ; hidden block: a small coin in the cell
    jsr @x
    bcc *+5
    jmp @next
    lda scrx
    clc
    adc #4
    sta scrx
    lda scry
    pha
    clc
    adc #4
    sta scry
    lda #2
    sta spr_attr
    lda #ST_COINSM
    jsr draw8
    pla
    sta scry
    jmp @next
@spawner:
    sec
    sbc #SPAWN_BASE
    sta t3
    jsr @x
    bcs @next
    ldx t3
    beq @start
    lda t_attr,x
    and #3
    sta spr_attr
    lda t_frame,x
    bne @pic
    cpx #T_GOOMBA               ; (his picture is number 0; for the others 0 means none)
    beq @pic
    lda #EF_BULLET
    cpx #T_BULLET
    beq @pic
    lda #EF_PODOBOO
    cpx #T_PLATFORM_H
    bcc @pic
    ; platforms: two bars
    lda #3
    sta spr_attr
    lda #ST_PLAT
    jsr draw8
    lda scrx
    clc
    adc #8
    sta scrx
    lda #ST_PLAT
    jsr draw8
    jmp @next
@pic:
    sta spr_f
    jsr draw16
    jmp @next
@start:                         ; player 1 standing: tiles 0..3 of his page
    ldx oam_i
    cpx #$F0
    bcs @next
    ldy #0
:   lda scry
    clc
    adc @sy,y
    sta oam,x
    tya
    sta oam+1,x
    lda #0
    sta oam+2,x
    lda scrx
    clc
    adc @sx,y
    sta oam+3,x
    inx
    inx
    inx
    inx
    iny
    cpy #4
    bne :-
    stx oam_i
@next:
    inc t5
    lda t5
    cmp #17
    beq @nextrow
    jmp @col
@nextrow:
    inc t4
    lda t4
    cmp #14
    beq :+
    jmp @row
:   rts
@sx: .byte 0, 8, 0, 8
@sy: .byte 23, 23, 31, 31
@x:                             ; scrx for column t5; carry set if cut by the left edge
    lda t5
    asl
    asl
    asl
    asl
    sta t6
    lda camx
    and #15
    sta t7
    lda t6
    sec
    sbc t7
    bcc :+
    sta scrx
    clc
    rts
:   sec
    rts
@corner:                        ; A = attributes (flips): the corner goes to the matching corner of the cell
    sta spr_attr
    lda t0
    bit spr_attr
    bvc :+
    clc
    adc #8
:   sta scrx
    lda t1
    bit spr_attr
    bpl :+
    clc
    adc #8
:   cmp #VIEW_H
    bcs :+
    sta scry
    lda #ST_CURSOR
    jmp draw8
:   rts
.endproc

; ------------------------------------------------------------------ putting and rubbing out
; the brush at the cursor.  Some brushes are more than one cell.
.proc ed_place
    mov16 gx, ed_x
    mov16 gy, ed_y
    ldy ed_brush
    lda editor_palette,y
    cmp #C_GROUND
    beq @ground
    cmp #C_PIPE_TL
    bne *+5
    jmp @pipe
    cmp #C_HPIPE_LT
    bne *+5
    jmp @hpipe
    cmp #C_PIPE_BL
    bne *+5
    jmp @pipedown
    cmp #C_DOOR_TOP
    bne *+5
    jmp @door
    cmp #C_POLE_TOP
    bne *+5
    jmp @pole
    cmp #C_START
    bne *+5
    jmp @start
    cmp #C_LAVA_TOP
    beq @lava
    cmp #C_COIN
    beq @coin
    cmp #C_LINK
    bne :+
    jmp ed_link_click
:   jmp ed_set
@coin:                          ; in a room filled with the dark wall it is the one that goes with it
    dec16 gy
    jsr ed_get
    inc16 gy
    ldx #C_COIN_DARK
    cmp #C_WINDOW
    beq :+
    cmp #C_COIN_DARK
    beq :+
    ldx #C_COIN
:   txa
    jmp ed_set
@ground:
    ; grass on top unless there is ground above; ground below loses its grass
    dec16 gy
    jsr ed_get
    inc16 gy
    ldx #C_GROUND_TOP
    cmp #C_GROUND
    beq :+
    cmp #C_GROUND_TOP
    bne :++
:   ldx #C_GROUND
:   txa
    jsr ed_set
    inc16 gy
    jsr ed_get
    cmp #C_GROUND_TOP
    bne :+
    lda #C_GROUND
    jsr ed_set
:   rts
@lava:
    dec16 gy
    jsr ed_get
    inc16 gy
    ldx #C_LAVA_TOP
    cmp #C_LAVA
    beq :+
    cmp #C_LAVA_TOP
    bne :++
:   ldx #C_LAVA
:   txa
    jmp ed_set
@pipe:                          ; mouth here, body down to whatever is below
    lda #C_PIPE_TL
    jsr ed_set
    inc16 gx
    lda #C_PIPE_TR
    jsr ed_set
    lda #10
    sta t7
@pd:
    dec16 gx
    inc16 gy
    jsr ed_inwin
    bcs @pdone
    jsr ed_get
    cmp #C_AIR
    bne @pdone
    lda #C_PIPE_L
    jsr ed_set
    inc16 gx
    jsr ed_get
    cmp #C_AIR
    bne @pdone
    lda #C_PIPE_R
    jsr ed_set
    dec t7
    bne @pd
@pdone:
    lda #0
    sta ed_an
    jmp ed_autolink
@hpipe:
    lda #C_HPIPE_LT
    jsr ed_set
    inc16 gy
    lda #C_HPIPE_LB
    jsr ed_set
    inc16 gx
    lda #C_HPIPE_B
    jsr ed_set
    dec16 gy
    lda #C_HPIPE_T
    jsr ed_set
    lda #4
    sta ed_an
    jmp ed_autolink
@pipedown:
    lda #C_PIPE_BL
    jsr ed_set
    inc16 gx
    lda #C_PIPE_BR
    jsr ed_set
    dec16 gy
    lda #C_PIPE_R
    jsr ed_set
    dec16 gx
    lda #C_PIPE_L
    jsr ed_set
    lda #2
    sta ed_an
    jmp ed_autolink
@door:
    lda #C_DOOR_TOP
    jsr ed_set
    inc16 gy
    lda #C_DOOR_BOT
    jsr ed_set
    lda #8
    sta ed_an
    jmp ed_autolink
@pole:                          ; down to whatever is below (ed_set does the rows under the window)
    lda #C_POLE_TOP
    jsr ed_set
:   inc16 gy
    jsr ed_inwin
    bcs :+
    jsr ed_get
    cmp #C_AIR
    bne :+
    lda #C_POLE
    jsr ed_set
    jmp :-
:   rts
@start:                         ; only one: the old mark goes
    mov16 gx, lvl_sx
    mov16 gy, lvl_sy
    jsr ed_inwin
    bcs :+
    jsr ed_get
    cmp #C_START
    bne :+
    lda #C_AIR
    jsr ed_set
:   mov16 gx, ed_x
    mov16 gy, ed_y
    ldx #3
:   lda ed_x,x
    sta lvl_sx,x
    sta SAVE_LEVEL+7,x
    dex
    bpl :-
    lda #C_START
    jmp ed_set
.endproc

.proc ed_erase
    mov16 gx, ed_x
    mov16 gy, ed_y
    jsr ed_get
    pha
    ldx #9                      ; a pipe mouth or a door: what led from it goes with it
:   cmp link_cells,x
    beq @linked
    dex
    bpl :-
    bmi @plain
@linked:
    jsr ed_unlink
@plain:
    lda #C_AIR
    jsr ed_set
    pla
    cmp #C_GROUND
    beq :+
    cmp #C_GROUND_TOP
    bne @out
:   inc16 gy                    ; the ground below is the top now
    jsr ed_get
    cmp #C_GROUND
    bne @out
    lda #C_GROUND_TOP
    jsr ed_set
@out:
    rts
.endproc

; ------------------------------------------------------------------ joining a pipe or door to a place
; The LINK tool: A on a pipe mouth or a door, then A where it should lead (another pipe, a door, or anywhere).
; Makes (or replaces) a warp in the level's header; the columns after it move up by its 11 bytes.
link_cells:  .byte C_PIPE_TL, C_PIPE_TR, C_PIPE_BL, C_PIPE_BR, C_HPIPE_LT, C_HPIPE_LB, C_HPIPE_RT, C_HPIPE_RB, C_DOOR_TOP, C_DOOR_BOT
link_kind:   .byte 0, 0, 1, 1, 2, 2, 3, 3, 4, 4       ; how one goes in
link_dx:     .byte 0, 1, 0, 1, 0, 0, 0, 0, 0, 0       ; from the cell to the cell the warp is kept under
link_dy:     .byte 0, 0, 0, 0, 0, 1, 0, 1, 0, 1
link_exit:   .byte 1, 1, 2, 2, 0, 0, 0, 0, 5, 5       ; how one comes out when it is the far end
.proc ed_link_click
    lda pad_new
    and #BTN_A
    bne :+
    rts
:   jsr ed_get
    ldx #9
:   cmp link_cells,x
    beq ed_link_x
    dex
    bpl :-
    ldx #$FF
.endproc
; the same, told what is at the cell: X = which of link_cells, or $FF for a plain place
.proc ed_link_x
    lda ed_link
    bne @second
    cpx #$FF
    bne :+
    lda #SFX_BUMP               ; the first end must be a pipe mouth or a door
    sta snd_sfx_req
    rts
:   lda link_kind,x
    sta ed_lkind
    lda gx
    sec
    sbc link_dx,x
    sta ed_lx
    lda gx+1
    sbc #0
    sta ed_lx+1
    lda gy
    sec
    sbc link_dy,x
    sta ed_ly
    lda gy+1
    sbc #0
    sta ed_ly+1
    stx ed_ak
    mov16 ed_ax, gx
    mov16 ed_ay, gy
    lda #1
    sta ed_link
    lda #SFX_COIN
    sta snd_sfx_req
    rts
@second:
    lda #0
    sta ed_link
    sta t7                      ; way out
    cpx #$FF
    beq :+
    lda link_exit,x
    sta t7
    lda gx
    sec
    sbc link_dx,x
    sta gx
    bcs :+
    dec gx+1
:   cpx #$FF
    beq :+
    lda gy
    sec
    sbc link_dy,x
    sta gy
    bcs :+
    dec gy+1
:   lda t7
    cmp #2
    bne :+
    inc16 gy                    ; out of a hanging pipe: below its mouth
:   ; an entry for this pipe or door already?  then it is replaced
    mov16 p0, lvl_warps
    ldx lvl_nwarp
    beq @add
@find:
    ldy #0
    lda (p0),y
    cmp ed_lx
    bne @nf
    iny
    lda (p0),y
    cmp ed_lx+1
    bne @nf
    iny
    lda (p0),y
    cmp ed_ly
    bne @nf
    iny
    lda (p0),y
    cmp ed_ly+1
    bne *+5
    jmp @write
@nf:
    lda p0
    clc
    adc #11
    sta p0
    bcc :+
    inc p0+1
:   dex
    bne @find
@add:
    lda lvl_nwarp
    cmp #24
    bcc *+5
    jmp @fail
    lda ed_end
    clc
    adc #11
    lda ed_end+1
    adc #0
    cmp #>SAVE_LIMIT
    bcc *+5
    jmp @fail
    ; p0 = where the columns begin = where the new entry goes
    mov16 p0, lvl_cols
    mov16 p1, lvl_cols
    lda ed_end
    sec
    sbc p1
    sta t0
    lda ed_end+1
    sbc p1+1
    sta t1
    lda p1
    clc
    adc #11
    sta p2
    lda p1+1
    adc #0
    sta p2+1
    jsr mem_up
    inc lvl_nwarp
    lda lvl_nwarp
    sta SAVE_LEVEL+11
    lda lvl_cols
    clc
    adc #11
    sta lvl_cols
    bcc :+
    inc lvl_cols+1
:   lda ed_end
    clc
    adc #11
    sta ed_end
    sta SAVE_BASE+3
    bcc :+
    inc ed_end+1
:   lda ed_end+1
    sta SAVE_BASE+4
    ldx #31
:   lda colp_lo,x
    clc
    adc #11
    sta colp_lo,x
    bcc :+
    inc colp_hi,x
:   dex
    bpl :--
@write:
    ldy #0
    lda ed_lx
    sta (p0),y
    iny
    lda ed_lx+1
    sta (p0),y
    iny
    lda ed_ly
    sta (p0),y
    iny
    lda ed_ly+1
    sta (p0),y
    iny
    lda ed_lkind
    sta (p0),y
    iny
    lda #0                      ; the same section
    sta (p0),y
    iny
    lda gx
    sta (p0),y
    iny
    lda gx+1
    sta (p0),y
    iny
    lda gy
    sta (p0),y
    iny
    lda gy+1
    sta (p0),y
    iny
    lda t7
    sta (p0),y
    lda #SFX_ONEUP
    sta snd_sfx_req
    rts
@fail:
    lda #SFX_BUMP
    sta snd_sfx_req
    rts
.endproc

; A pipe or a door has just been put at the cursor (ed_an says which kind).  Pipes and doors pair up as they are
; placed: the first waits (the link mark shows on it), the next is joined to it both ways.  The LINK tool can still
; send the waiting one somewhere else, or change where any of them leads.
.proc ed_autolink
    lda pad_new
    and #BTN_A
    bne :+
    rts
:   mov16 gx, ed_x
    mov16 gy, ed_y
    lda ed_link
    bne @pair
    ldx ed_an
    jmp ed_link_x               ; the first of a pair
@pair:
    lda ed_ax                   ; (put again where it already waits: nothing to join)
    cmp ed_x
    bne @go
    lda ed_ax+1
    cmp ed_x+1
    bne @go
    lda ed_ay
    cmp ed_y
    bne @go
    lda ed_ay+1
    cmp ed_y+1
    bne @go
    rts
@go:
    lda ed_ak
    pha
    lda ed_ax
    pha
    lda ed_ax+1
    pha
    lda ed_ay
    pha
    lda ed_ay+1
    pha
    ldx ed_an
    jsr ed_link_x               ; the waiting one leads here
    mov16 gx, ed_x
    mov16 gy, ed_y
    ldx ed_an
    jsr ed_link_x               ; and this one ...
    pla
    sta gy+1
    pla
    sta gy
    pla
    sta gx+1
    pla
    sta gx
    pla
    tax
    jmp ed_link_x               ; ... leads back to it
.endproc

; the pipe or door at (gx, gy), X = which of link_cells, is being rubbed out: its way in goes.  Keeps gx, gy.
.proc ed_unlink
    lda gx
    sec
    sbc link_dx,x
    sta ed_ux
    lda gx+1
    sbc #0
    sta ed_ux+1
    lda gy
    sec
    sbc link_dy,x
    sta ed_uy
    lda gy+1
    sbc #0
    sta ed_uy+1
    lda ed_link                 ; was it the one waiting for a partner?
    beq @table
    ldx #3
:   lda ed_ux,x
    cmp ed_lx,x
    bne @table
    dex
    bpl :-
    lda #0
    sta ed_link
@table:
    mov16 p0, lvl_warps
    ldx lvl_nwarp
    bne @find
    rts
@find:
    ldy #3
:   lda (p0),y
    cmp ed_ux,y
    bne @next
    dey
    bpl :-
    bmi @del
@next:
    lda p0
    clc
    adc #11
    sta p0
    bcc :+
    inc p0+1
:   dex
    bne @find
    rts
@del:                           ; everything after the entry comes down by its 11 bytes
    lda p0
    sta p2
    clc
    adc #11
    sta p1
    lda p0+1
    sta p2+1
    adc #0
    sta p1+1
    lda ed_end
    sec
    sbc p1
    sta t0
    lda ed_end+1
    sbc p1+1
    sta t1
    jsr mem_down
    dec lvl_nwarp
    lda lvl_nwarp
    sta SAVE_LEVEL+11
    lda lvl_cols
    sec
    sbc #11
    sta lvl_cols
    bcs :+
    dec lvl_cols+1
:   lda ed_end
    sec
    sbc #11
    sta ed_end
    sta SAVE_BASE+3
    bcs :+
    dec ed_end+1
:   lda ed_end+1
    sta SAVE_BASE+4
    ldx #31
:   lda colp_lo,x
    sec
    sbc #11
    sta colp_lo,x
    bcs :+
    dec colp_hi,x
:   dex
    bpl :--
    rts
.endproc
.assert ed_ly = ed_lx + 2 && ed_uy = ed_ux + 2, error, "cell coordinates side by side"

; is cell (gx, gy) in the level and in the window?  carry clear = yes
.proc ed_inwin
    lda gy+1
    bmi @no
    lda gx+1
    bmi @no
    lda gy
    cmp lvl_h
    lda gy+1
    sbc lvl_h+1
    bcs @no
    lda gx
    cmp lvl_w
    lda gx+1
    sbc lvl_w+1
    bcs @no
    lda gy
    sec
    sbc win_top
    tax
    lda gy+1
    sbc win_top+1
    bne @no
    cpx #16
    bcs @no
    lda gx
    sec
    sbc win_left
    tax
    lda gx+1
    sbc win_left+1
    bne @no
    cpx #32
    bcs @no
    clc
    rts
@no:
    sec
    rts
.endproc

; A = the cell at (gx, gy), or air outside
.proc ed_get
    jsr ed_inwin
    bcc :+
    lda #C_AIR
    rts
:   jmp get_cell
.endproc

; ------------------------------------------------------------------ changing a cell of the stored level
; make cell (gx, gy) A.  Keeps gx, gy.
.proc ed_set
    sta ed_cell
    jsr ed_inwin
    bcc :+
@out:
    rts
:   lda lvl_h+1
    bne @out
    lda lvl_h
    cmp #MAX_EDIT_H+1
    bcs @out
    jsr get_cell
    cmp ed_cell
    beq @out
    lda gx
    and #31
    tax
    jsr colp_get                ; p0 = the column
    ; ---- decode it
    ldx #0
    lda #C_AIR
:   sta ecol,x
    inx
    cpx lvl_h
    bne :-
    ldy #0
    lda (p0),y
    sta ed_old
    sta t0                      ; tokens left
    ldx #0                      ; row
    iny
@tok:
    lda t0
    beq @decoded
    dec t0
    lda (p0),y
    iny
    cmp #$C0
    bcs @rep
    sta t1
    sta ecol,x
    inx
    bne @tok
@rep:
    sbc #$BF
    sta t2
    lda t1
:   sta ecol,x
    inx
    dec t2
    bne :-
    beq @tok
@decoded:
    ldx gy
    lda ed_cell
    sta ecol,x
    cmp #C_POLE
    bne @poled
    lda win_top                 ; a pole on the window's last row goes on down through the air under it
    clc
    adc #15
    cmp gy
    bne @poled
:   inx
    cpx lvl_h
    bcs @poled
    lda ecol,x
    bne @poled
    lda #C_POLE
    sta ecol,x
    bne :-
@poled:
    ; ---- encode: enc = [n] tokens [n]
    ldx lvl_h
:   dex
    cpx #$FF
    beq @empty
    lda ecol,x
    beq :-
@empty:
    inx
    stx t3                      ; rows that matter
    ldx #0                      ; row
    ldy #1                      ; next token
@enc:
    cpx t3
    bcs @encoded
    lda ecol,x
    sta enc,y
    iny
    sta t1
    inx
    lda #0
    sta t2                      ; repeats
:   cpx t3
    bcs @flush
    lda ecol,x
    cmp t1
    bne @flush
    inx
    inc t2
    lda t2
    cmp #64
    bne :-
@flush:
    lda t2
    beq @enc
    clc
    adc #$BF
    sta enc,y
    iny
    lda t2
    cmp #64
    bne @enc
    lda #0                      ; a run longer than 64: carry on repeating
    sta t2
    beq :-
@encoded:
    dey
    sty ed_new                  ; tokens
    cpy #251
    bcc :+
    jmp @fail
:   tya
    sta enc
    sta enc+1,y
    ; ---- make room (or close the gap) after the column
    lda ed_new
    sec
    sbc ed_old
    sta ed_delta
    lda #0
    sbc #0
    sta ed_delta+1
    ; p1 = the bytes after the column: p0 + old + 2; t0/t1 = how many there are
    lda p0
    clc
    adc ed_old
    sta p1
    lda p0+1
    adc #0
    sta p1+1
    lda p1
    clc
    adc #2
    sta p1
    bcc :+
    inc p1+1
:   lda ed_end
    sec
    sbc p1
    sta t0
    lda ed_end+1
    sbc p1+1
    sta t1
    lda p1
    clc
    adc ed_delta
    sta p2
    lda p1+1
    adc ed_delta+1
    sta p2+1
    lda ed_delta
    ora ed_delta+1
    beq @copy
    lda ed_delta+1
    bmi @down
    ; growing: is there room?
    lda ed_end
    clc
    adc ed_delta
    tax
    lda ed_end+1
    adc ed_delta+1
    cmp #>SAVE_LIMIT
    bcc :+
    jmp @fail
:   jsr mem_up
    jmp @moved
@down:
    jsr mem_down
@moved:
    lda ed_end
    clc
    adc ed_delta
    sta ed_end
    sta SAVE_BASE+3
    lda ed_end+1
    adc ed_delta+1
    sta ed_end+1
    sta SAVE_BASE+4
    ; the window's later columns have moved too
    lda gx
    sta t4
    lda gx+1
    sta t5
@fix:
    inc t4
    bne :+
    inc t5
:   lda t4                      ; still in the window and the level?
    sec
    sbc win_left
    tax
    lda t5
    sbc win_left+1
    bne @copy
    cpx #32
    bcs @copy
    lda t4
    cmp lvl_w
    lda t5
    sbc lvl_w+1
    bcs @copy
    lda t4
    and #31
    tax
    lda colp_lo,x
    clc
    adc ed_delta
    sta colp_lo,x
    lda colp_hi,x
    adc ed_delta+1
    sta colp_hi,x
    jmp @fix
@copy:
    ldy ed_new
    iny
:   lda enc,y
    sta (p0),y
    dey
    cpy #$FF
    bne :-
    ; ---- the window and the screen
    lda gy
    jsr win_row
    lda gx
    and #31
    tay
    lda ed_cell
    sta (wp),y
    lda #SFX_PLACE
    ldx ed_cell
    bne :+
    lda #SFX_ERASE
:   sta snd_sfx_req
    jmp draw_cell
@fail:
    lda #SFX_BUMP
    sta snd_sfx_req
    rts
.endproc

; move t0/t1 bytes from p1 up to p2 (p2 > p1): from the top down
.proc mem_up
    lda p1+1
    clc
    adc t1
    sta p1+1
    lda p2+1
    clc
    adc t1
    sta p2+1
    ldy t0
    beq @full
:   dey
    lda (p1),y
    sta (p2),y
    cpy #0
    bne :-
@full:
    ldx t1
    beq @done
@page:
    dec p1+1
    dec p2+1
    ldy #0
:   dey
    lda (p1),y
    sta (p2),y
    cpy #0
    bne :-
    dex
    bne @page
@done:
    rts
.endproc
; move t0/t1 bytes from p1 down to p2 (p2 < p1): from the bottom up
.proc mem_down
    ldy #0
    ldx t1
    beq @rest
:   lda (p1),y
    sta (p2),y
    iny
    bne :-
    inc p1+1
    inc p2+1
    dex
    bne :-
@rest:
    cpy t0
    beq :+
    lda (p1),y
    sta (p2),y
    iny
    bne @rest
:   rts
.endproc
