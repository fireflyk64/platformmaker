; Playing a level: the frame loop, the camera, the status bar, going between sections.

.segment "BSS"
w_sec:    .res 1                ; where we are going: section, cell, way out
w_x:      .res 2
w_y:      .res 2
w_exit:   .res 1
cam_maxx: .res 2
cam_maxy: .res 2
paused:   .res 1
end_t:    .res 1
EXIT_START = 6                  ; w_exit: stand exactly in the cell (level start, checkpoint)

.segment "CODE"
; ------------------------------------------------------------------ files and sections (fixed bank: used by the menu too)
; cur_file -> nsec, sectab.  File $FF is the level in battery RAM: one section at SAVE_LEVEL.
.proc file_open
    lda cur_file
    cmp #$FF
    bne :+
    lda #1
    sta nsec
    rts
:   lda #BANK_LEVELS
    jsr set_r7
    ; directory entry: $A003 + file * 20; +16 sections, +17 bank, +18 address
    lda cur_file
    asl
    asl
    sta t0                      ; * 4
    lda #0
    sta p0+1
    lda t0
    asl
    rol p0+1
    asl
    rol p0+1                    ; * 16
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
    ldy #16
    lda (p0),y
    sta nsec
    iny
    lda (p0),y
    sta sectab
    iny
    lda (p0),y
    sta sectab+1
    iny
    lda (p0),y
    sta sectab+2
    rts
.endproc

; open section cur_sec of the file
.proc section_open
    lda cur_file
    cmp #$FF
    bne :+
    lda #$FF
    ldx #<SAVE_LEVEL
    ldy #>SAVE_LEVEL
    jmp level_open
:   lda sectab
    jsr set_r7
    lda cur_sec
    asl
    clc
    adc cur_sec
    clc
    adc sectab+1
    sta p0
    lda sectab+2
    adc #0
    sta p0+1
    ldy #1
    lda (p0),y
    tax
    iny
    lda (p0),y
    sta t0
    ldy #0
    lda (p0),y
    ldy t0
    jmp level_open
.endproc

; the colours of the level's theme into the palette
; ... and its backdrop behind the cells
.proc theme_palette
    lda lvl_theme
    cmp #NTHEMES
    bcc :+
    lda #0
:   pha
    tax
    jsr bd_open
    lda #CHR_CELLS
    sta chr_view
    pla
    pha
    lsr
    lsr
    lsr
    lsr
    clc
    adc #>theme_pal
    sta bdp+1
    pla
    asl
    asl
    asl
    asl
    clc
    adc #<theme_pal
    sta bdp
    bcc :+
    inc bdp+1
:   ldy #15
:   lda (bdp),y
    sta palette,y
    dey
    bpl :-
    ldy #16
:   lda sprite_pal-16,y
    sta palette,y
    iny
    cpy #32
    bne :-
    lda palette
    sta palette+16
    lda #1
    sta pal_dirty
    rts
.endproc
song_of:                        ; by the level's music number
    LEVEL_SONGS                 ; (src/sound_ids.inc: one for every MUSIC name of the PC level files)

.segment "GAME"
hud_text:
    .byte $23, $80, "  LIVES*    COINS*    TIME      ", $FF

; ------------------------------------------------------------------ play a file from its start until it ends
; in: cur_file, two_p.  out: play_exit (1 cleared, 2 out of lives, 3 left)
.proc play_run
    lda #3
    sta lives
    lda #0
    sta coins
    sta cp_on
    sta paused
    ldx #NA-1
:   sta a_type,x
    dex
    bpl :-
    sta p_joined+1
    sta p_pow
    sta p_pow+1
    lda #T_PLAYER
    sta a_type
    lda #1
    sta p_joined
    lda two_p
    beq :+
    lda #T_PLAYER
    sta a_type+1
    lda #1
    sta p_joined+1
:   jsr file_open
@life:
    lda #0
    sta play_exit
    sta cur_sec
    sta w_sec
    lda #EXIT_START
    sta w_exit
    lda cp_on
    beq @start
    lda cp_sec
    sta w_sec
    mov16 w_x, cp_x
    mov16 w_y, cp_y
    jmp @go
@start:
    jsr section_open            ; (to learn where the start is)
    mov16 w_x, lvl_sx
    mov16 w_y, lvl_sy
@go:
    lda #$FF
    sta cur_sec                 ; force the section to be opened
    jsr enter
@frame:
    jsr read_pads
    lda pad_new
    and #BTN_START
    beq @nopause
    lda paused
    eor #1
    sta paused
    sta snd_pause
    lda #SFX_PAUSE
    sta snd_sfx_req
@nopause:
    lda paused
    beq @run
    lda pad_new                 ; paused: SELECT leaves the level
    and #BTN_SELECT
    beq :+
    lda #3
    sta play_exit
    lda #0
    sta snd_pause
    rts
:   jsr wait_frame
    jmp @frame
@run:
    jsr hide_sprites
    jsr camera_update
    ldx #0
    jsr player_update
    ldx #1
    jsr player_update
    jsr actors_update
    jsr flag_draw
    jsr hud_tick
    lda play_exit
    beq :+
    jmp level_cleared
:   ; a warp whose slide is over?
    lda warp_i
    beq @nowarp
    ldx #1
@w: lda a_type,x
    beq :+
    lda a_state,x
    cmp #PS_WARP
    bne :+
    lda a_timer,x
    bne :+
    jsr do_warp
    jmp @next
:   dex
    bpl @w
@nowarp:
    ; nobody left?
    ldx #1
@d: lda a_type,x
    beq :+
    lda a_state,x
    cmp #PS_DEAD
    bne @next
:   dex
    bpl @d
    dec lives
    bne :++
    lda #SONG_GAMEOVER          ; out of lives: the sad tune, then the title
    sta snd_song_req
    lda #240
    sta end_t
:   jsr wait_frame
    dec end_t
    bne :-
    lda #2
    sta play_exit
    rts
:   jsr wait_frame
    jmp @life
@next:
    jsr wait_frame
    jmp @frame
.endproc

; the goal was reached: a moment of glory, then out
.proc level_cleared
    lda #SONG_FLAG
    sta snd_song_req
    lda #200
    sta end_t
    jsr flag_foot
@f: jsr hide_sprites
    ldx #1
@p: lda a_type,x
    beq :+
    lda a_state,x
    cmp #PS_ALIVE
    bne :+
    lda #PS_GOAL
    sta a_state,x
:   stx t7
    jsr player_update
    ldx t7
    dex
    bpl @p
    jsr actors_update
    jsr flag_lower
    jsr flag_draw
    jsr wait_frame
    dec end_t
    bne @f
    lda snd_active              ; let the tune finish (it is about six seconds)
    beq :+
    inc end_t
    bne @f
:   lda #1
    sta play_exit
    rts
.endproc

; ------------------------------------------------------------------ into a section (picture goes off and on)
; w_sec, w_x, w_y, w_exit.  Everybody who has joined is put there, alive.
.proc enter
    jsr screen_off
    lda #0
    sta w_side
    lda w_sec
    cmp cur_sec
    beq @same
    sta cur_sec
    jsr section_open
    lda #0
    sta flag_on
    sta p_slide
    sta p_slide+1
    jsr ml_clear
    jsr clear_nt
    jsr hud_draw
    jsr theme_palette
    ldx lvl_music
    lda song_of,x
    sta snd_song_req
    lda #<500
    sta timer
    lda #>500
    sta timer+1
    lda #$FF
    sta multi_x
    ; the camera's limits
    lda lvl_w
    sta cam_maxx+1              ; width * 16 - 256 = (width - 16) * 16
    lda lvl_w+1
    sta t1
    lda lvl_w
    sec
    sbc #16
    sta t0
    bcs :+
    dec t1
:   jsr @x16
    sta cam_maxx
    lda t1
    sta cam_maxx+1
    lda lvl_h+1
    sta t1
    lda lvl_h
    sec
    sbc #13
    sta t0
    bcs :+
    dec t1
:   jsr @x16
    sta cam_maxy
    lda t1
    sta cam_maxy+1
@same:
    ldx #NA-1
    lda #0
:   sta a_type,x
    dex
    cpx #2
    bcs :-
    sta fireballs
    sta warp_i
    lda #1
    sta spawn_on
    sta p_nowarp
    sta p_nowarp+1
    ; a first look around the place, to find where to stand
    mov16 gx, w_x
    mov16 gy, w_y
    jsr @place
    jsr camera_target
    jsr @snap
    jsr view_init
    mov16 gx, w_x               ; (the look around used them)
    mov16 gy, w_y
    lda w_exit
    cmp #EXIT_START
    bne :+
@stay:
    jmp @placed
:   cmp #2                      ; dropping in from above
    beq @stay
    cmp #5                      ; a door: stand in its lower cell
    bne @search
    inc16 gy
    jmp @replace
@search:
    lda w_exit                  ; into a pipe on its side: stand before its mouth, if there is room
    bne @dig
    jsr get_cell
    cmp #C_HPIPE_LT
    beq @left
    cmp #C_HPIPE_RT
    bne @dig
    inc16 gx
    inc16 gy
    jsr cell_solid
    lda #3
    bcc @beside
    dec16 gx
    jmp @back
@left:
    lda gx
    ora gx+1
    beq @dig
    dec16 gx
    inc16 gy
    jsr cell_solid
    lda #2
    bcc @beside
    inc16 gx
@back:
    dec16 gy
    jmp @dig
@beside:
    sta w_side
    jmp @replace
@dig:
    lda #12                     ; up out of the pipe or the ground until there is room
    sta t7
:   jsr get_cell
    tay
    lda cell_class,y
    tay
    lda cls_flag,y
    lsr
    bcc @replace
    dec16 gy
    dec t7
    bne :-
@replace:
    mov16 w_x, gx
    mov16 w_y, gy
    jsr @place
    ldx #NA-1                   ; forget what the first look woke up
    lda #0
:   sta a_type,x
    dex
    cpx #2
    bcs :-
    jsr ml_clear_spawns
    jsr camera_target
    jsr @snap
    jsr view_init
@placed:
    jsr emerge
    jsr hud_numbers
    jmp screen_start

@snap:
    mov16 camx, cam_tx
    mov16 camy, cam_ty
    rts
@x16:                           ; t1:A = t0/t1 * 16, or 0 if negative
    lda t1
    bpl :+
    lda #0
    sta t1
    rts
:   lda t0
    asl
    rol t1
    asl
    rol t1
    asl
    rol t1
    asl
    rol t1
    rts
@place:                         ; all players who have joined: alive, in cell (gx, gy)
    ldx #1
@pl:
    lda p_joined,x
    bne :+
    jmp @np
:
    lda #T_PLAYER
    sta a_type,x
    lda a_state,x
    cmp #PS_ALIVE
    beq :+
    cmp #PS_WARP
    beq :+
    lda #0                      ; back from the dead: small, and safe for a moment
    sta p_pow,x
    lda #90
    sta p_inv,x
:   lda #PS_ALIVE
    sta a_state,x
    lda #0
    sta a_vxl,x
    sta a_vxh,x
    sta a_vyl,x
    sta a_vyh,x
    sta a_xs,x
    sta a_ys,x
    sta p_climb,x
    sta p_ride,x
    sta p_star,x
    sta a_dir,x
    lda gx+1
    sta t1
    lda gx
    asl
    rol t1
    asl
    rol t1
    asl
    rol t1
    asl
    rol t1
    sta a_xl,x
    lda t1
    sta a_xh,x
    lda w_exit                  ; pipes are two cells wide: stand in the middle
    cmp #1
    beq :+
    cmp #2
    bne :++
:   lda a_xl,x
    clc
    adc #8
    sta a_xl,x
    bcc :+
    inc a_xh,x
:   lda gy+1
    sta t1
    lda gy
    asl
    rol t1
    asl
    rol t1
    asl
    rol t1
    asl
    rol t1
    sta a_yl,x
    lda t1
    sta a_yh,x
    stx t6
    txa
    tay
    jsr player_page
    ldx t6
@np:
    dex
    bmi :+
    jmp @pl
:   rts
.endproc

; carry set: cell (gx, gy) is solid
.proc cell_solid
    jsr get_cell
    tay
    lda cell_class,y
    tay
    lda cls_flag,y
    lsr
    rts
.endproc
; the players have been put in cell (w_x, w_y).  If that is at a pipe's mouth they come out of it: PS_EMERGE
.proc emerge
    mov16 gx, w_x
    mov16 gy, w_y
    lda w_side
    bne @side
    lda w_exit
    cmp #2
    beq @above
    bcc @on
@no0:
    rts
@on:
    inc16 gy                    ; on a pipe that stands
    jsr @pipe
    bcs @no0
    lda #0
    beq @mid
@above:                         ; under one that hangs
    lda gy
    beq @no0
    dec16 gy
    jsr @pipe
    bcs @no0
    inc16 gy
    lda #1
@mid:
    sta warp_t
    jsr @edges
    lda t7                      ; the middle of the pipe is half a cell right of its left half, left of its right half
    lsr
    bcs :+
    lda warp_c
    ora #8
    sta warp_c
    bne @go
:   lda warp_c
    sec
    sbc #8
    sta warp_c
    bcs @go
    dec warp_c+1
    jmp @go
@side:
    sta warp_t
    cmp #2
    bne :+
    inc16 gx                    ; (its mouth is at his right)
:   jsr @edges
    mov16 warp_e, warp_c
@go:
    lda #SFX_PIPE
    sta snd_sfx_req
    ldx #1
@p: lda a_type,x
    beq @next
    lda a_state,x
    cmp #PS_ALIVE
    bne @next
    lda #PS_EMERGE
    sta a_state,x
    lda #32
    sta a_timer,x
    lda warp_t
    cmp #2
    bcs @face
    lda warp_c
    sta a_xl,x
    lda warp_c+1
    sta a_xh,x
    lda warp_t
    beq @next
    lda p_pow,x                 ; hanging: the big one's head has to come out too
    beq @next
    txa
    pha
    inc16 gy
    jsr cell_solid
    dec16 gy
    pla
    tax
    bcs @next
    lda a_yl,x
    adc #16
    sta a_yl,x
    bcc @next
    inc a_yh,x
    bcs @next
@face:
    bne @next
    lda #$40
    sta a_dir,x
@next:
    dex
    bpl @p
    rts
@pipe:                          ; carry clear: cell (gx, gy) is a pipe's; t7 = its code
    jsr get_cell
    sta t7
    cmp #C_PIPE_TL
    bcc @notp
    cmp #C_PIPE_BR+1
    rts
@notp:
    sec
    rts
@edges:                         ; warp_e = gy * 16, warp_c = gx * 16
    mov16 warp_c, gx
    mov16 warp_e, gy
    ldy #4
:   asl warp_c
    rol warp_c+1
    asl warp_e
    rol warp_e+1
    dey
    bne :-
    rts
.endproc

; spawner entries of the change log made by a look around are dropped (the cells are spawners again)
.proc ml_clear_spawns
    ldx ml_count
    beq @out
@l: dex
    lda ml_cell,x
    cmp #C_AIR
    bne :+
    lda #$FF
    sta ml_cell,x
:   cpx #0
    bne @l
@out:
    rts
.endproc

; a player has gone into warp warp_i: read where it leads and go
.proc do_warp
    lda lvl_hbank
    bmi :+
    jsr set_r7
:   mov16 p0, lvl_warps
    ldx warp_i
    dex
    beq @read
:   lda p0
    clc
    adc #11
    sta p0
    bcc :+
    inc p0+1
:   dex
    bne :--
@read:
    ldy #5
    lda (p0),y
    sta w_sec
    iny
    lda (p0),y
    sta w_x
    iny
    lda (p0),y
    sta w_x+1
    iny
    lda (p0),y
    sta w_y
    iny
    lda (p0),y
    sta w_y+1
    iny
    lda (p0),y
    sta w_exit
    jmp enter
.endproc

; ------------------------------------------------------------------ the camera
; cam_tx, cam_ty: where the camera wants to be for the players as they stand
.proc camera_target
    lda #0
    sta t4                      ; players counted
    sta t0
    sta t1
    sta t2
    sta t3
    sta t5
    sta t6
    ldx #1
@p: lda a_type,x
    beq @n
    lda a_state,x
    cmp #PS_ALIVE
    beq :+
    cmp #PS_WARP
    beq :+
    cmp #PS_EMERGE
    beq :+
    cmp #PS_GOAL
    bne @n
:   inc t4
    lda t0
    clc
    adc a_xl,x
    sta t0
    lda t1
    adc a_xh,x
    sta t1
    lda t2
    clc
    adc a_yl,x
    sta t2
    lda t3
    adc a_yh,x
    sta t3
    ; the lower of the players (t5/t6)
    lda t5
    cmp a_yl,x
    lda t6
    sbc a_yh,x
    bcs @n
    lda a_yl,x
    sta t5
    lda a_yh,x
    sta t6
@n: dex
    bpl @p
    lda t4
    bne :+
    rts                         ; nobody: stay
:   cmp #2
    bne :+
    lsr t1
    ror t0
    lsr t3
    ror t2
:   ; x: the middle of the players in the middle of the picture
    lda t0
    sec
    sbc #120
    sta cam_tx
    lda t1
    sbc #0
    sta cam_tx+1
    bpl :+
    lda #0
    sta cam_tx
    sta cam_tx+1
:   lda cam_maxx
    cmp cam_tx
    lda cam_maxx+1
    sbc cam_tx+1
    bcs :+
    mov16 cam_tx, cam_maxx
:   ; y: likewise, but the lower player is never left under the picture
    lda t2
    sec
    sbc #104
    sta cam_ty
    lda t3
    sbc #0
    sta cam_ty+1
    lda t5
    sec
    sbc #176
    sta t5
    lda t6
    sbc #0
    sta t6
    bmi :+
    lda cam_ty+1
    bmi @low
    lda cam_ty
    cmp t5
    lda cam_ty+1
    sbc t6
    bcs :+
@low:
    mov16 cam_ty, t5
:   lda cam_ty+1
    bpl :+
    lda #0
    sta cam_ty
    sta cam_ty+1
:   lda cam_maxy
    cmp cam_ty
    lda cam_maxy+1
    sbc cam_ty+1
    bcs :+
    mov16 cam_ty, cam_maxy
:   rts
.endproc

; move the camera towards its target, a few pixels a frame, and scroll
.proc camera_update
    jsr camera_target
    ldx #0
    lda #5
    jsr @axis
    ldx #2
    lda #7
    jsr @axis
    jmp scroll_update
@axis:                          ; camx/camy (X = 0/2) towards cam_tx/cam_ty by at most A
    sta t2
    lda cam_tx,x
    sec
    sbc camx,x
    sta t0
    lda cam_tx+1,x
    sbc camx+1,x
    sta t1
    bmi @neg
    bne @far
    lda t0
    cmp #48
    bcs @far
    cmp t2
    bcs @fwd
    sta t2                      ; closer than a step: go all the way
    bcc @fwd
@far:
    lda #8                      ; far behind: catch up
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
    cpx #0
    bne :+
    lda lvl_flags               ; a level that does not scroll back
    and #2
    bne @stay
:   lda t1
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
    bcs @stay
    dec camx+1,x
@stay:
    rts
.endproc
.assert cam_ty = cam_tx + 2, error, "camera layout"

; ------------------------------------------------------------------ the status bar
.proc hud_draw                  ; picture off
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
    rts
.endproc

.proc hud_tick
    inc timer_f
    lda timer_f
    cmp #40
    bcc @draw
    lda #0
    sta timer_f
    inc hud_dirty
    lda timer
    ora timer+1
    beq @draw
    lda timer
    bne :+
    dec timer+1
:   dec timer
    lda timer
    ora timer+1
    bne @draw
    ldy #0                      ; time is up
    jsr player_die
    ldy #1
    jsr player_die
@draw:
    lda hud_dirty
    beq @out
    lda vq_len
    cmp #VQ_SOFT
    bcs @out
    jmp hud_numbers
@out:
    rts
.endproc
.proc hud_numbers
    lda #0
    sta hud_dirty
    lda #$23
    ldy #$88
    ldx #2
    jsr vq_begin
    lda lives
    jsr @two
    lda #$23
    ldy #$92
    ldx #2
    jsr vq_begin
    lda coins
    jsr @two
    lda #$23
    ldy #$9B
    ldx #3
    jsr vq_begin
    stx t2
    mov16 t0, timer
    ldy #0
@h: lda t0
    sec
    sbc #100
    sta t3
    lda t1
    sbc #0
    bcc @hd
    sta t1
    lda t3
    sta t0
    iny
    bne @h
@hd:
    tya
    clc
    adc #1
    ldx t2
    sta vq,x
    inx
    lda t0
@two:                           ; A as two digits at vq,x
    ldy #0
:   cmp #10
    bcc :+
    sbc #10
    iny
    bne :-
:   clc
    adc #1
    sta vq+1,x
    tya
    clc
    adc #1
    sta vq,x
    rts
.endproc

.segment "CODE"
.proc main
    farcall BANK_EDIT, save_check
@title:
    farcall BANK_EDIT, title_run
@go:
    lda gstate
    cmp #GS_EDIT
    beq @edit
    farcall BANK_GAME, play_run
    lda from_edit
    beq @title
@edit:
    farcall BANK_EDIT, edit_run
    lda gstate
    cmp #GS_TITLE
    beq @title
    lda #0
    sta two_p
    beq @go
.endproc
