; Moving things: enemies, items, platforms, projectiles.  Always mapped.
; Slots 0 and 1 are the two players (player.s); the rest are handled here.

T_NONE = 0
T_GOOMBA = 1                    ; 1..$1A: the spawner cells, cell code - SPAWN_BASE
T_KOOPA = 2
T_KOOPA_RED = 3
T_PARAGOOMBA = 4
T_PARAKOOPA = 5
T_PARAKOOPA_RED = 6
T_BUZZY = 7
T_SPINY = 8
T_PIRANHA = 9
T_CHEEP = $0A
T_BLOOPER = $0B
T_BULLET = $0C
T_PODOBOO = $0D
T_FIREBAR_CW = $0E
T_FIREBAR_CCW = $0F
T_HAMMER_BRO = $10
T_LAKITU = $11
T_PLATFORM_H = $12
T_PLATFORM_V = $13
T_PLATFORM_FALL = $14
T_BOSS = $15
T_THWOMP = $16
T_BOO = $17
T_MUSHROOM = $18
T_ONEUP = $19
T_PIRANHA_DOWN = $1A
T_SHELL = $1B                   ; made by the game
T_SHOT = $1C
T_FIREBALL = $1D
T_HAMMER = $1E
T_FLOWER = $1F
T_STAR = $20
T_POISON = $21
T_COINPOP = $22
T_BITS = $23
T_VINE = $24
T_BOSSFIRE = $25
T_SQUISH = $26
T_DEAD = $27
T_PLAYER = $28
NTYPES = $29

F_STOMP = 1                     ; jumping on it defeats or changes it
F_SPIKY = 2                     ; jumping on it hurts
F_KILL  = 4                     ; shells, stars and bumps from below defeat it
F_NOFIRE = 8                    ; fireballs do not
F_SAFE  = 16                    ; touching it does not hurt (the handler deals with touches)
F_FAR   = 32                    ; keeps going when off the screen

.segment "CODE"
t_flags:
    .byte 0
    .byte F_STOMP|F_KILL, F_STOMP|F_KILL, F_STOMP|F_KILL, F_STOMP|F_KILL, F_STOMP|F_KILL, F_STOMP|F_KILL   ; goomba..red parakoopa
    .byte F_STOMP|F_KILL|F_NOFIRE, F_SPIKY|F_KILL, F_SPIKY|F_KILL, F_STOMP|F_KILL, F_SPIKY|F_KILL           ; buzzy spiny piranha cheep blooper
    .byte F_SAFE|F_FAR, F_SPIKY|F_NOFIRE, F_SAFE|F_FAR, F_SAFE|F_FAR                                          ; bullet-maker podoboo firebars
    .byte F_STOMP|F_KILL, F_SPIKY|F_KILL, F_SAFE|F_FAR, F_SAFE|F_FAR, F_SAFE, F_SPIKY|F_NOFIRE, F_SPIKY|F_NOFIRE, F_SPIKY|F_NOFIRE   ; bro lakitu platforms boss thwomp boo
    .byte F_SAFE, F_SAFE, F_SPIKY|F_KILL                                                                        ; mushroom oneup piranha-down
    .byte F_SAFE|F_NOFIRE, F_STOMP|F_KILL|F_NOFIRE, F_SAFE, F_SPIKY|F_NOFIRE, F_SAFE, F_SAFE, F_SAFE           ; shell shot fireball hammer flower star poison
    .byte F_SAFE, F_SAFE, F_SAFE|F_FAR, F_SPIKY|F_NOFIRE, F_SAFE, F_SAFE, 0                                     ; coinpop bits vine bossfire squish dead player
t_frame:
    .byte 0
    .byte EF_GOOMBA1, EF_KOOPA1, EF_KOOPAR1, EF_WING1, EF_PKOOPA1, EF_PKOOPA1
    .byte EF_BUZZY1, EF_SPINY1, EF_PIRANHA1, EF_CHEEP1, EF_BLOOPER1
    .byte 0, EF_PODOBOO, 0, 0
    .byte EF_BRO1, EF_LAKITU, 0, 0, 0, EF_BOSS1, EF_THWOMP, EF_BOO
    .byte EF_MUSH, EF_ONEUP, EF_PIRANHA1
    .byte EF_SHELL, EF_BULLET, 0, 0, EF_FLOWER, EF_STAR, EF_POISON
    .byte 0, 0, EF_VINEHEAD, 0, EF_GOOMBA_FLAT, 0, 0
t_attr:                         ; sprite palette (bit 5 set: behind the background)
    .byte 0
    .byte 2, 1, 0, 2, 1, 0
    .byte 3, 0, $21, 0, 3
    .byte 0, 0, 0, 0
    .byte 1, 3, 0, 0, 0, 1, 3, 3
    .byte 0, 1, $21
    .byte 1, 3, 0, 3, 0, 2, 3
    .byte 2, 2, 1, 0, 2, 2, 0
t_handler_lo:
    .lobytes a_none
    .lobytes h_walker, h_walker, h_walker, h_hopper, h_hopper, h_flyer
    .lobytes h_walker, h_walker, h_piranha, h_cheep, h_blooper
    .lobytes h_bullet_maker, h_podoboo, h_firebar, h_firebar
    .lobytes h_bro, h_lakitu, h_platform, h_platform, h_platform, h_boss, h_thwomp, h_boo
    .lobytes h_item, h_item, h_piranha
    .lobytes h_shell, h_shot, h_fireball, h_hammer, h_item, h_item, h_item
    .lobytes h_coinpop, h_bits, h_vine, h_shot, h_squish, h_dead, a_none
t_handler_hi:
    .hibytes a_none
    .hibytes h_walker, h_walker, h_walker, h_hopper, h_hopper, h_flyer
    .hibytes h_walker, h_walker, h_piranha, h_cheep, h_blooper
    .hibytes h_bullet_maker, h_podoboo, h_firebar, h_firebar
    .hibytes h_bro, h_lakitu, h_platform, h_platform, h_platform, h_boss, h_thwomp, h_boo
    .hibytes h_item, h_item, h_piranha
    .hibytes h_shell, h_shot, h_fireball, h_hammer, h_item, h_item, h_item
    .hibytes h_coinpop, h_bits, h_vine, h_shot, h_squish, h_dead, a_none

; what a cell class does to a moving box: bit 0 solid, bit 1 solid from above only, bit 2 hurts, bit 3 kills
cls_flag:
    .byte 0, 1, 2, 1|4, 8, 0, 1, 0, 0, 0     ; air solid top hurt kill coin block hidden climb spawn
    .byte 1, 0, 0, 0, 1, 1, 1, 0             ; spring goal check axe note ice brick door

; ------------------------------------------------------------------ small things
.proc random
    lda rng
    asl
    rol rng+1
    bcc :+
    eor #$2D
:   sta rng
    eor rng+1
    rts
.endproc

; ------------------------------------------------------------------ moving and probing (X = slot)
.proc a_move_x
    lda a_xs,x
    clc
    adc a_vxl,x
    sta a_xs,x
    lda a_xl,x
    adc a_vxh,x
    sta a_xl,x
    lda a_vxh,x
    bmi :+
    lda a_xh,x
    adc #0
    sta a_xh,x
    rts
:   lda a_xh,x
    adc #$FF
    sta a_xh,x
    rts
.endproc
.proc a_move_y
    lda a_ys,x
    clc
    adc a_vyl,x
    sta a_ys,x
    lda a_yl,x
    adc a_vyh,x
    sta a_yl,x
    lda a_vyh,x
    bmi :+
    lda a_yh,x
    adc #0
    sta a_yh,x
    rts
:   lda a_yh,x
    adc #$FF
    sta a_yh,x
    rts
.endproc

; the cell at the actor's position + (A across, Y down; Y signed).  Returns A = the cell's class flags (cls_flag),
; pcell = the cell, px/py = the point.  Above the level is air.
.proc probe
    clc
    adc a_xl,x
    sta px
    lda a_xh,x
    adc #0
    sta px+1
    tya
    bmi @neg
    clc
    adc a_yl,x
    sta py
    lda a_yh,x
    adc #0
    jmp @y
@neg:
    clc
    adc a_yl,x
    sta py
    lda a_yh,x
    adc #$FF
@y: sta py+1
    ; fall through
.endproc
; the same for the point px/py
.proc probe_point
    lda py+1
    bmi @air
    lda px+1
    lsr
    lda px
    ror
    lsr
    lsr
    lsr
    sta pcell
    lda py
    and #$70
    asl
    ora pcell
    tay
    lda py
    bmi :+
    lda win,y
    bcc @got
:   lda win+256,y
@got:
    sta pcell
    tay
    lda cell_class,y
    tay
    lda cls_flag,y
    rts
@air:
    lda #0
    sta pcell
    rts
.endproc

; gx, gy = the cell of the point px/py
.proc point_cell
    lda px+1
    sta gx+1
    lda px
    lsr gx+1
    ror
    lsr gx+1
    ror
    lsr gx+1
    ror
    lsr gx+1
    ror
    sta gx
    lda py+1
    sta gy+1
    lda py
    lsr gy+1
    ror
    lsr gy+1
    ror
    lsr gy+1
    ror
    lsr gy+1
    ror
    sta gy
    rts
.endproc

; put the actor's feet on top of the cell at py
.proc snap_feet
    lda py
    and #$F0
    sec
    sbc #16
    sta a_yl,x
    lda py+1
    sbc #0
    sta a_yh,x
    lda #0
    sta a_ys,x
    sta a_vyl,x
    sta a_vyh,x
    rts
.endproc

; gravity, movement and the level, for a 16x16 thing.  Result in phys.
GRAV_LO = $40
MAXFALL = 4
.proc a_physics
    lda #0
    sta phys
    lda a_vyl,x
    clc
    adc #GRAV_LO
    sta a_vyl,x
    lda a_vyh,x
    adc #0
    bmi :+
    cmp #MAXFALL
    bcc :+
    lda #0
    sta a_vyl,x
    lda #MAXFALL
:   sta a_vyh,x
    ; fall through
.endproc
.proc a_collide                 ; the same without gravity
    jsr a_move_x
    lda a_vxl,x
    ora a_vxh,x
    beq @vert
    lda a_vxh,x
    bmi @left
    lda #13
    ldy #8
    jsr probe
    lsr
    bcc @vert
    lda px
    and #$F0
    sec
    sbc #14
    sta a_xl,x
    lda px+1
    sbc #0
    sta a_xh,x
    jmp @wall
@left:
    lda #2
    ldy #8
    jsr probe
    lsr
    bcc @vert
    lda px
    and #$F0
    clc
    adc #14
    sta a_xl,x
    lda px+1
    adc #0
    sta a_xh,x
@wall:
    lda #2
    sta phys
@vert:
    jsr a_move_y
    lda a_vyh,x
    bmi @up
    lda #4
    ldy #16
    jsr probe
    jsr @floor
    bcs @land
    lda #11
    ldy #16
    jsr probe
    jsr @floor
    bcc @done
@land:
    jsr snap_feet
    lda phys
    ora #1
    sta phys
@done:
    rts
@up:
    lda #8
    ldy #2
    jsr probe
    lsr
    bcc @done
    lda #0
    sta a_vyl,x
    sta a_vyh,x
    lda phys
    ora #4
    sta phys
    rts
@floor:                         ; A = class flags of the cell under a foot: carry set if it holds us up
    lsr
    bcs @yes
    lsr
    bcc @no
    lda py                      ; a platform one can jump up through: only when the feet have just reached its top
    and #15
    cmp #6
    bcs @no
@yes:
    sec
    rts
@no:
    clc
    rts
.endproc

; turn round
.proc a_turn
    lda #0
    sec
    sbc a_vxl,x
    sta a_vxl,x
    lda #0
    sbc a_vxh,x
    sta a_vxh,x
    lda a_dir,x
    eor #$40
    sta a_dir,x
    rts
.endproc

; ------------------------------------------------------------------ slots
; a free slot: carry clear and Y = slot
.proc a_alloc
    ldy #NA-1
:   lda a_type,y
    beq @got
    dey
    cpy #2
    bcs :-
    sec
    rts
@got:
    lda #0
    sta a_state,y
    sta a_xs,y
    sta a_ys,y
    sta a_vxl,y
    sta a_vxh,y
    sta a_vyl,y
    sta a_vyh,y
    sta a_timer,y
    sta a_anim,y
    sta a_dir,y
    lda #$FF
    sta a_aux,y
    clc
    rts
.endproc

; make a new actor of type A at the place of actor X (the caller sets its speed).  carry clear, Y = slot
.proc a_spawn_at
    pha
    jsr a_alloc
    pla
    bcs :+
    sta a_type,y
    lda a_xl,x
    sta a_xl,y
    lda a_xh,x
    sta a_xh,y
    lda a_yl,x
    sta a_yl,y
    lda a_yh,x
    sta a_yh,y
    clc
:   rts
.endproc

; make a new actor of type A in cell (gx, gy).  carry clear, Y = slot
.proc a_spawn_cell
    pha
    jsr a_alloc
    pla
    bcs :+
    sta a_type,y
    lda gx
    asl
    asl
    asl
    asl
    sta a_xl,y
    lda gx+1
    sta d0
    lda gx
    lsr d0
    ror
    lsr d0
    ror
    lsr d0
    ror
    lsr d0
    ror
    sta a_xh,y
    lda gy
    asl
    asl
    asl
    asl
    sta a_yl,y
    lda gy+1
    sta d0
    lda gy
    lsr d0
    ror
    lsr d0
    ror
    lsr d0
    ror
    lsr d0
    ror
    sta a_yh,y
    clc
:   rts
.endproc

; ------------------------------------------------------------------ spawners scrolling into the window
; the window cell at wp row / Y column holds a spawner (A): turn it into its actor.  gx, gy = the cell.
.proc spawn_from_cell
    sec
    sbc #SPAWN_BASE
    beq @out                    ; the players' start: nothing to make
    cmp #T_SHELL
    bcs @out
    sta d6
    jsr a_spawn_cell
    bcs @out
    sty d7
    jsr bare_cell
    pha
    lda gy
    jsr win_row
    lda gx
    and #31
    tay
    pla
    sta (wp),y
    jsr ml_add                  ; (keeps d6, d7; returns X = the entry)
    txa
    ldy d7
    sta a_aux,y
    lda #$40
    sta a_dir,y
    ldx d6
    lda init_vxl,x
    sta a_vxl,y
    lda init_vxh,x
    sta a_vxh,y
@out:
    rts
.endproc
init_vxl:
    .byte 0, $90, $90, $90, $90, $90, 0, $90, $90, 0, $A0, 0, 0, 0, 0, 0, $C0, 0, $80, 0, 0, $C0, 0, 0, $80, $80, 0
init_vxh:
    .byte 0, $FF, $FF, $FF, $FF, $FF, 0, $FF, $FF, 0, $FF, 0, 0, 0, 0, 0, $FF, 0, 0, 0, 0, $FF, 0, 0, 0, 0, 0

; cell (gx, gy) is the top of a goal pole: its flag hangs there
.proc flag_seen
    lda gx
    sta flag_x
    lda gx+1
    sta flag_x+1
    lda gy
    sta flag_y
    lda gy+1
    sta flag_y+1
    ldy #4
:   asl flag_x
    rol flag_x+1
    asl flag_y
    rol flag_y+1
    dey
    bne :-
    lda flag_x                  ; its right edge on the pole, its top under the knob
    sec
    sbc #8
    sta flag_x
    bcs :+
    dec flag_x+1
:   lda flag_y
    clc
    adc #10
    sta flag_y
    bcc :+
    inc flag_y+1
:   lda #1
    sta flag_on
    rts
.endproc
.proc flag_draw
    lda flag_on
    beq @out
    lda flag_x
    sec
    sbc camx
    sta scrx
    lda flag_x+1
    sbc camx+1
    bne @out
    lda scrx
    cmp #249
    bcs @out
    lda flag_y
    sec
    sbc camy
    sta scry
    lda flag_y+1
    sbc camy+1
    bne @out
    lda scry
    cmp #VIEW_H
    bcs @out
    lda #EF_FLAG
    sta spr_f
    lda #0
    sta spr_attr
    jmp draw16
@out:
    rts
.endproc
; the goal is reached: how far down the pole goes
.proc flag_foot
    lda flag_on
    beq @out
    lda flag_x
    clc
    adc #8
    sta gx
    lda flag_x+1
    adc #0
    sta gx+1
    lda flag_y
    sta gy
    lda flag_y+1
    sta gy+1
    ldy #4
:   lsr gx+1
    ror gx
    lsr gy+1
    ror gy
    dey
    bne :-
    lda gy                      ; (no further up than the cells that are loaded)
    cmp win_top
    lda gy+1
    sbc win_top+1
    bcs :+
    mov16 gy, win_top
:   lda #16
    sta sp_n
@down:
    jsr get_cell
    cmp #C_POLE
    beq :+
    cmp #C_POLE_TOP
    bne @foot
:   inc gy
    dec sp_n
    bne @down
@foot:
    lda gy
    sta flag_end
    lda #0
    ldy #4
:   asl flag_end
    rol
    dey
    bne :-
    sta flag_end+1
    lda flag_end                ; it stops over the head of a big hero at the foot
    sec
    sbc #48
    sta flag_end
    bcs @out
    dec flag_end+1
@out:
    rts
.endproc
; two pixels further down, as the hero slides
.proc flag_lower
    lda flag_on
    beq @out
    lda flag_y
    cmp flag_end
    lda flag_y+1
    sbc flag_end+1
    bcs @out
    lda flag_y
    clc
    adc #2
    sta flag_y
    bcc @out
    inc flag_y+1
@out:
    rts
.endproc

.proc spawn_scan_col
    mov16 gx, fc_x
    mov16 gy, win_top
    lda #16
    sta sp_n
@row:
    lda gy+1
    bmi @next
    lda gy
    jsr win_row
    ldy dc_slot
    lda (wp),y
    cmp #C_POLE_TOP
    beq @flag
    cmp #SPAWN_BASE
    bcc @next
    jsr spawn_from_cell
    jmp @next
@flag:
    jsr flag_seen
@next:
    inc16 gy
    dec sp_n
    bne @row
    rts
.endproc
.proc spawn_scan_row
    lda rj_y+1
    bmi @out
    mov16 gy, rj_y
    mov16 gx, win_left
    lda #32
    sta sp_n
@col:
    lda gx+1
    bmi @next
    lda gy
    jsr win_row
    lda gx
    and #31
    tay
    lda (wp),y
    cmp #C_POLE_TOP
    beq @flag
    cmp #SPAWN_BASE
    bcc @next
    jsr spawn_from_cell
    jmp @next
@flag:
    jsr flag_seen
@next:
    inc16 gx
    dec sp_n
    bne @col
@out:
    rts
.endproc

; ------------------------------------------------------------------ the frame's pass over the actors
.proc actors_update
    ldx #2
@loop:
    stx cur
    lda a_type,x
    beq @next
    ; where is it on the screen?  dxl/dxh = x - camx, dyl/dyh = y - camy
    lda a_xl,x
    sec
    sbc camx
    sta dxl
    lda a_xh,x
    sbc camx+1
    sta dxh
    lda a_yl,x
    sec
    sbc camy
    sta dyl
    lda a_yh,x
    sbc camy+1
    sta dyh
    ; far away: gone (and its spawner may make it again); a little away: asleep
    lda dxl
    clc
    adc #112
    lda dxh
    adc #0
    beq @near
    cmp #1
    beq @near                   ; within -112..399: in the window
    ; platforms and the like wander: they are kept unless really far, so that they come back
    cmp #$FF
    beq :+
    cmp #2
    bne @gone
:   ldy a_type,x
    lda t_flags,y
    and #F_FAR
    beq @gone
@near:
    lda dyl
    clc
    adc #64
    lda dyh
    adc #0
    beq :+
    cmp #1
    bne @gone                   ; outside -64..447
:   ldy a_type,x
    lda t_flags,y
    and #F_FAR
    bne @run
    lda dxl
    clc
    adc #48
    lda dxh
    adc #0
    beq @run
    cmp #1
    bne @next
    lda dxl
    clc
    adc #48
    cmp #96                     ; x - camx + 48 < 352: up to 48 beyond the right edge
    bcs @next
@run:
    lda t_handler_lo,y
    sta jv
    lda t_handler_hi,y
    sta jv+1
    jsr @call
    ldx cur
@next:
    inx
    cpx #NA
    beq *+5
    jmp @loop
    rts
@gone:
    jsr a_forget
    jmp @next
@call:
    jmp (jv)
.endproc

; remove actor X; its spawner cell will make it again when it next scrolls in
.proc a_forget
    ldy a_aux,x
    cpy #$FF
    beq a_remove
    lda #$FF
    sta ml_cell,y
    ; fall through
.endproc
.proc a_remove
    lda #T_NONE
    sta a_type,x
a_none:
    rts
.endproc
a_none = a_remove::a_none

; defeated for good: it tumbles off the screen
.proc a_kill
    lda a_type,x
    tay
    lda t_frame,y
    sta a_anim,x                ; the picture it keeps
    lda t_attr,y
    and #3
    sta a_state,x
    lda #T_DEAD
    sta a_type,x
    lda #$FF
    sta a_aux,x
    lda #$FD
    sta a_vyh,x
    lda #0
    sta a_vyl,x
    lda #SFX_KICK
    sta snd_sfx_req
    rts
.endproc

; ------------------------------------------------------------------ drawing
a_draw_skip:
    ldx cur
    rts
; a 16x16 picture: frame A (EF_*), attributes spr_attr, at the actor's place (dxl.. set by actors_update)
.proc a_draw
    sta spr_f
    lda dxh
    bne a_draw_skip
    lda dyh
    bne a_draw_skip
    lda dxl
    cmp #249
    bcs a_draw_skip
    lda dyl
    cmp #VIEW_H
    bcs a_draw_skip
    sta scry
    lda dxl
    sta scrx
    ; fall through
.endproc
; frame spr_f at scrx, scry (view coordinates), attributes spr_attr (the colours are the frame's own).
; A frame can have more 16x16 blocks above it (ef_up) and a second column beside it (ef_wide): a picture two cells
; wide is centred on the cell.
.proc draw16
    ldy spr_f
    lda spr_attr
    and #$FC
    ora ef_pal,y
    sta spr_attr
    lda ef_wide,y
    cmp #$FF
    beq column
    sta spr_f2
    lda scrx
    sta spr_x0
    lda spr_attr
    and #$40
    beq :+
    lda spr_f                   ; facing the other way: the halves change sides
    ldy spr_f2
    sty spr_f
    sta spr_f2
:   lda spr_x0
    sec
    sbc #8
    bcc :+                      ; (off the left edge)
    sta scrx
    jsr column
:   lda spr_x0
    clc
    adc #8
    cmp #249
    bcs :+
    sta scrx
    lda spr_f2
    sta spr_f
    jsr column
:   lda spr_x0
    sta scrx
    ldx cur
    rts
column:
    lda scry
    sta spr_y0
@blk:
    jsr draw16_one
    ldy spr_f
    lda ef_up,y
    cmp #$FF
    beq @done
    sta spr_f
    lda spr_attr
    bmi @done                   ; tumbling off upside down: the bottom block only
    lda scry
    sec
    sbc #16
    bcc @done                   ; (above the view)
    sta scry
    bcs @blk
@done:
    lda spr_y0
    sta scry
    ldx cur
    rts
.endproc
.proc draw16_one
    ldx oam_i
    cpx #$F0
    bcc :+
    jmp @out2                   ; (table full: skip)
:   ldy spr_f
    lda scry
    clc
    adc #23
    sta oam,x
    sta oam+4,x
    clc
    adc #8
    sta oam+8,x
    sta oam+12,x
    lda spr_attr
    sta oam+2,x
    sta oam+6,x
    sta oam+10,x
    sta oam+14,x
    and #$40
    bne @flip
    lda scrx
    sta oam+3,x
    sta oam+11,x
    clc
    adc #8
    sta oam+7,x
    sta oam+15,x
    jmp @tiles
@flip:
    lda scrx
    sta oam+7,x
    sta oam+15,x
    clc
    adc #8
    sta oam+3,x
    sta oam+11,x
@tiles:
    lda spr_attr
    bmi @upside
    lda ef_tl,y
    sta oam+1,x
    lda ef_tr,y
    sta oam+5,x
    lda ef_bl,y
    sta oam+9,x
    lda ef_br,y
    sta oam+13,x
    jmp @adv
@upside:
    lda ef_bl,y
    sta oam+1,x
    lda ef_br,y
    sta oam+5,x
    lda ef_tl,y
    sta oam+9,x
    lda ef_tr,y
    sta oam+13,x
@adv:
    txa
    clc
    adc #16
    sta oam_i
@out2:
    ldx cur
    rts
.endproc

; one 8x8 sprite: tile A, attributes spr_attr, at scrx, scry (view coordinates).  The small pictures of the art
; (st_tile) come in their own colours.  Keeps Y.
.proc draw8
    ldx oam_i
    cpx #$FC
    bcs :+
    sta oam+1,x
    sty spr_ysave
    ldy #NSMALL-1
@find:
    cmp st_tile,y
    beq @own
    dey
    bpl @find
    lda spr_attr
    bpl @attr
    bmi @attr
@own:
    lda spr_attr
    and #$FC
    ora st_pal,y
@attr:
    sta oam+2,x
    ldy spr_ysave
    lda scry
    clc
    adc #23
    sta oam,x
    lda scrx
    sta oam+3,x
    inx
    inx
    inx
    inx
    stx oam_i
:   ldx cur
    rts
.endproc

; the type's own picture, with its two-frame walk (frame + 1 every 8 frames) if A is non-zero
.proc a_draw_std
    pha
    ldy a_type,x
    lda t_attr,y
    ora a_dir,x
    sta spr_attr
    pla
    beq :+
    lda frame
    lsr
    lsr
    lsr
    and #1
:   clc
    adc t_frame,y
    jmp a_draw
.endproc

; ------------------------------------------------------------------ meeting the players
; Does actor X overlap a player?  For each player it touches, in order:
;   a star defeats it (if it can be defeated),
;   a player coming down on it stomps it (if F_STOMP): the player bounces, and we return carry set, Y = player,
;   otherwise the player is hurt (unless F_SAFE: then we return carry set, Y = player).
; Returns carry clear when nothing is left for the handler to do.
.proc a_touch
    ldy #1
@p: lda a_type,y
    cmp #T_PLAYER
    bne @next
    lda a_state,y
    cmp #PS_ALIVE
    bne @next
    jsr overlap
    bcc @next
    sty plr
    lda a_type,x
    tax
    lda t_flags,x
    ldx cur
    sta d0
    and #F_SAFE
    bne @yes
    lda p_star,y
    beq :+
    lda d0
    and #F_KILL
    beq :+
    jsr a_kill
    clc
    rts
:   lda d0
    and #F_STOMP|F_SPIKY
    beq @hurt
    ; from above?  the player's feet are in the upper part of it and he is coming down
    lda a_vyh,y
    bmi @hurt
    lda a_yl,x
    sec
    sbc a_yl,y
    cmp #7
    bcc @hurt
    cmp #24
    bcs @hurt
    lda d0
    and #F_SPIKY
    bne @hurt
    jsr player_bounce
    ldy plr
@yes:
    sec
    rts
@hurt:
    jsr player_hurt             ; Y = player
    ldx cur
    ldy plr
@next:
    dey
    bpl @p
    clc
    rts
.endproc

; do actor X (16x16) and actor Y overlap?  carry set = yes.  Players may be 28 high.  Keeps X, Y.
.proc overlap
    lda a_xl,x
    sec
    sbc a_xl,y
    sta d2
    lda a_xh,x
    sbc a_xh,y
    beq @xpos
    cmp #$FF
    bne @no
    lda d2
    cmp #$F5                    ; -11..-1
    bcc @no
    bcs @yok
@xpos:
    lda d2
    cmp #12
    bcs @no
@yok:
    lda a_yl,x
    sec
    sbc a_yl,y
    sta d2
    lda a_yh,x
    sbc a_yh,y
    beq @ypos
    cmp #$FF
    bne @no
    ; X is above Y by -d2: touches if less than Y's height
    lda #14
    cpy #2
    bcs :+
    lda p_pow,y
    beq :+
    lda p_duck,y
    bne :+
    lda #28
    bne :++
:   lda #14
:   sta d3
    lda #0
    sec
    sbc d2
    cmp d3
    bcs @no
    sec
    rts
@ypos:
    lda d2
    cmp #14
    bcs @no
    sec
    rts
@no:
    clc
    rts
.endproc

; shells and fireballs: defeat the enemies actor X touches.  A = flag an enemy must not have (F_NOFIRE or 0).
; carry set if it hit one.
.proc hit_enemies
    sta d4
    ldy #NA-1
@loop:
    cpy cur
    beq @next
    lda a_type,y
    beq @next
    cmp #T_SHELL
    bcs @shellq
@test:
    sty d5
    tay
    lda t_flags,y
    ldy d5
    and #F_KILL
    beq @next
    jsr overlap
    bcc @next
    lda a_type,y
    sty d5
    tay
    lda t_flags,y
    ldy d5
    and d4
    bne @bounce                 ; fire does nothing to it, but the fireball is used up
    tya
    tax
    jsr a_kill
    ldx cur
@bounce:
    sec
    rts
@shellq:
    cmp #T_SHOT                 ; of the made things only shells and bullets can be hit
    beq @test
    cmp #T_SHELL
    beq @test
@next:
    dey
    cpy #2
    bcs @loop
    clc
    rts
.endproc

; a block at cell (gx, gy) was hit from below: whatever stands on it is thrown off
.proc bump_kill
    ldx #NA-1
@loop:
    lda a_type,x
    beq @next
    tay
    lda t_flags,y
    and #F_KILL
    beq @next
    ; feet on this cell?  (y + 16) / 16 == gy and (x + 8) / 16 == gx, low bytes are enough
    lda a_yl,x
    clc
    adc #16
    sta d0
    lda a_yh,x
    adc #0
    lsr
    ror d0
    lsr
    ror d0
    lsr
    ror d0
    lsr
    ror d0
    lda d0
    cmp gy
    bne @next
    lda a_xl,x
    clc
    adc #8
    sta d0
    lda a_xh,x
    adc #0
    lsr
    ror d0
    lsr
    ror d0
    lsr
    ror d0
    lsr
    ror d0
    lda d0
    cmp gx
    bne @next
    stx d1
    jsr a_kill
    ldx d1
@next:
    dex
    cpx #2
    bcs @loop
    rts
.endproc

; ================================================================== handlers (X = cur = slot)

; walkers: goomba, koopas, buzzy, spiny
walk_back:                      ; by type (1..8): does it turn round at an edge?  (a skin may set others: skins/critters.js)
    .byte 0, 0, 0, 1, 0, 0, 0, 0, 0
.proc h_walker
    jsr a_physics
    lda phys
    and #2
    beq :+
    jsr a_turn
:   ldy a_type,x
    lda walk_back,y
    beq @touch
    lda phys                    ; these do not walk off edges: they go back and forth
    lsr
    bcc @touch
    lda #0
    ldy a_vxh,x
    bmi :+
    lda #15
:   ldy #17
    jsr probe
    and #3
    bne @touch
    jsr a_turn
@touch:
    jsr a_touch
    bcc @draw
    ; stomped
    lda #SFX_STOMP
    sta snd_sfx_req
    lda a_type,x
    cmp #T_GOOMBA
    bne @shell
    lda #T_SQUISH
    sta a_type,x
    lda #30
    sta a_timer,x
    lda #$FF
    sta a_aux,x
    bne @draw
@shell:
    jsr to_shell
@draw:
    lda #1
    jmp a_draw_std
.endproc

; koopa/buzzy -> its shell, lying still.  a_state: bit 0 moving, bit 1 fireproof (buzzy)
.proc to_shell
    lda #0
    ldy a_type,x
    cpy #T_BUZZY
    bne :+
    lda #2
:   sta a_state,x
    lda t_attr,y
    sta a_anim,x                ; keeps its colour
    lda #T_SHELL
    sta a_type,x
    lda #0
    sta a_vxl,x
    sta a_vxh,x
    lda #$FF
    sta a_aux,x
    lda #12
    sta a_timer,x               ; cannot be kicked for a moment
    rts
.endproc

.proc h_shell
    jsr a_physics
    lda phys
    and #2
    beq :+
    jsr a_turn
    lda #SFX_BUMP
    sta snd_sfx_req
:   lda a_timer,x
    beq :+
    dec a_timer,x
    beq :+
    jmp @draw
:   lda a_state,x
    lsr
    bcc @still
    ; moving: knocks enemies over, hurts players unless they land on it
    lda #0
    jsr hit_enemies
    ldy #1
@p: lda a_type,y
    cmp #T_PLAYER
    bne @np
    lda a_state,y
    cmp #PS_ALIVE
    bne @np
    jsr overlap
    bcc @np
    sty plr
    lda a_vyh,y
    bmi @hurt
    lda a_yl,x
    sec
    sbc a_yl,y
    cmp #7
    bcc @hurt
    jsr player_bounce           ; landed on it: it stops
    lda a_state,x
    and #2
    sta a_state,x
    lda #0
    sta a_vxl,x
    sta a_vxh,x
    lda #12
    sta a_timer,x
    lda #SFX_STOMP
    sta snd_sfx_req
    bne @draw
@hurt:
    lda p_star,y
    bne @np
    jsr player_hurt
    ldx cur
    ldy plr
@np:
    dey
    bpl @p
    bmi @draw
@still:
    ldy #1
@q: lda a_type,y
    cmp #T_PLAYER
    bne @nq
    lda a_state,y
    cmp #PS_ALIVE
    bne @nq
    jsr overlap
    bcc @nq
    ; kicked away from the player
    lda a_state,x
    ora #1
    sta a_state,x
    lda #SFX_KICK
    sta snd_sfx_req
    lda #12
    sta a_timer,x
    lda a_xl,x
    sec
    sbc a_xl,y
    lda a_xh,x
    sbc a_xh,y
    bmi @kl
    lda #3
    sta a_vxh,x
    lda #0
    sta a_dir,x
    beq @draw
@kl:
    lda #$FD
    sta a_vxh,x
    lda #$40
    sta a_dir,x
    bne @draw
@nq:
    dey
    bpl @q
@draw:
    lda a_anim,x
    and #3
    sta spr_attr
    lda #EF_SHELL
    jmp a_draw
.endproc

.proc h_squish
    dec a_timer,x
    bne :+
    jmp a_remove
:   lda #2
    sta spr_attr
    lda a_timer,x
    cmp #24
    bcc @flat
    ; the first moments: pressed down.  The upper half of his picture sinks in front of the lower one
    ldy #3
    cmp #27
    bcs :+
    ldy #6
:   sty t7
    lda oam_i
    sta t6
    lda #EF_GOOMBA1
    jsr a_draw
    ldy t6
    cpy oam_i
    beq @out                    ; (not drawn)
    lda oam,y
    clc
    adc t7
    sta oam,y
    sta oam+4,y
@out:
    rts
@flat:
    lda #EF_GOOMBA_FLAT
    jmp a_draw
.endproc

.proc h_dead
    lda a_vyl,x
    clc
    adc #GRAV_LO
    sta a_vyl,x
    bcc :+
    inc a_vyh,x
:   jsr a_move_y
    jsr a_move_x
    lda dyh
    beq :+
    bmi :+
    jmp a_remove                ; fell out of sight
:   lda a_state,x
    ora #$80                    ; upside down
    sta spr_attr
    lda a_anim,x
    jmp a_draw
.endproc

; hoppers: the winged goomba and koopa.  Stomped, they lose the wings.
.proc h_hopper
    jsr a_physics
    lda phys
    and #2
    beq :+
    jsr a_turn
:   lda phys
    lsr
    bcc :+
    lda #$FD
    sta a_vyh,x
    lda #$40
    sta a_vyl,x
:   jsr a_touch
    bcc @draw
    lda #SFX_STOMP
    sta snd_sfx_req
    lda a_type,x
    sec
    sbc #3                      ; paragoomba -> goomba, parakoopa -> koopa
    sta a_type,x
    lda #12
    sta a_timer,x
@draw:
    lda #1
    jmp a_draw_std
.endproc

; the red winged koopa: up and down
.proc h_flyer
    inc a_timer,x
    lda a_timer,x
    and #$7F
    cmp #$40
    lda #0
    sta a_vxl,x
    sta a_vxh,x
    bcs @down
    lda #$FF
    sta a_vyh,x
    lda #$40
    sta a_vyl,x
    bne @mv
@down:
    lda #0
    sta a_vyh,x
    lda #$C0
    sta a_vyl,x
@mv:
    jsr a_move_y
    jsr a_touch
    bcc @draw
    lda #SFX_STOMP
    sta snd_sfx_req
    lda #T_KOOPA_RED
    sta a_type,x
    lda #$90
    sta a_vxl,x
    lda #$FF
    sta a_vxh,x
    lda #0
    sta a_vyh,x
@draw:
    lda #1
    jmp a_draw_std
.endproc

; the plant in a pipe.  It starts in the cell above the pipe's left half; it lives 8 pixels right of that,
; and goes between hidden in the pipe (16 down) and out.  a_state 0 first frame, then: 1 hidden, 2 rising, 3 out, 4 sinking.
; The hanging kind does the same upside down.
.proc h_piranha
    lda a_state,x
    bne @run
    lda a_xl,x
    clc
    adc #8
    sta a_xl,x
    bcc :+
    inc a_xh,x
:   lda a_type,x
    cmp #T_PIRANHA_DOWN
    beq @hang
    lda a_yl,x
    clc
    adc #16
    sta a_yl,x
    bcc :+
    inc a_yh,x
:   jmp @first
@hang:
    lda a_yl,x
    sec
    sbc #16
    sta a_yl,x
    bcs @first
    dec a_yh,x
@first:
    lda #1
    sta a_state,x
    lda #60
    sta a_timer,x
@run:
    lda a_timer,x
    beq @step
    dec a_timer,x
    jmp @touch
@step:
    lda a_state,x
    cmp #1
    bne @s2
    ; hidden: stay while a player is right beside the pipe
    ldy #1
@near:
    lda a_type,y
    cmp #T_PLAYER
    bne :+
    lda a_xl,x
    sec
    sbc a_xl,y
    clc
    adc #28
    cmp #56
    bcc @touch
:   dey
    bpl @near
    lda #2
    sta a_state,x
    lda #16
    sta a_anim,x
    bne @touch
@s2:
    cmp #2
    bne @s3
    lda #$FF
    jsr @move
    dec a_anim,x
    bne @touch
    lda #3
    sta a_state,x
    lda #90
    sta a_timer,x
    bne @touch
@s3:
    cmp #3
    bne @s4
    lda #4
    sta a_state,x
    lda #16
    sta a_anim,x
    bne @touch
@s4:
    lda #1
    jsr @move
    dec a_anim,x
    bne @touch
    lda #1
    sta a_state,x
    lda #90
    sta a_timer,x
@touch:
    lda a_state,x
    cmp #1
    beq @draw                   ; cannot be touched while hidden
    jsr a_touch
@draw:
    ldy a_type,x
    lda t_attr,y
    cpy #T_PIRANHA_DOWN
    bne :+
    ora #$80
:   sta spr_attr
    lda frame
    lsr
    lsr
    lsr
    and #1
    clc
    adc #EF_PIRANHA1
    jmp a_draw
@move:                          ; A = +1 or -1 for the standing plant; the hanging one goes the other way
    ldy a_type,x
    cpy #T_PIRANHA_DOWN
    bne :+
    eor #$FE                    ; 1 <-> $FF
:   cmp #1
    beq @dn
    lda a_yl,x
    bne :+
    dec a_yh,x
:   dec a_yl,x
    rts
@dn:
    inc a_yl,x
    bne :+
    inc a_yh,x
:   rts
.endproc

; the fish: straight on, bobbing
.proc h_cheep
    jsr a_move_x
    lda frame
    and #$3F
    cmp #$20
    lda #0
    sta a_vyh,x
    lda #$30
    bcc :+
    lda #$FF
    sta a_vyh,x
    lda #$D0
:   sta a_vyl,x
    jsr a_move_y
    jsr a_touch
    bcc :+
    jsr a_kill
:   lda #0
    jmp a_draw_std
.endproc

; the squid: sinks, then darts up towards a player
.proc h_blooper
    lda a_timer,x
    bne @dart
    ; sinking
    lda #0
    sta a_vxl,x
    sta a_vxh,x
    sta a_vyh,x
    lda #$80
    sta a_vyl,x
    jsr a_collide
    inc a_anim,x
    lda a_anim,x
    cmp #50
    bcc @touch
    lda #0
    sta a_anim,x
    lda #24
    sta a_timer,x
    jsr nearest_player
    lda #2
    bcc :+
    lda #$FE
:   sta a_vxh,x
    lda #$FE
    sta a_vyh,x
    lda #0
    sta a_vyl,x
    beq @touch
@dart:
    dec a_timer,x
    jsr a_collide
@touch:
    jsr a_touch
    lda #0
    jmp a_draw_std
.endproc

; Y = the nearest living player (or 0); carry set if he is to the left of actor X
.proc nearest_player
    ldy #0
    lda a_type+1
    cmp #T_PLAYER
    bne @one
    lda a_state+1
    cmp #PS_ALIVE
    bne @one
    lda a_state
    cmp #PS_ALIVE
    bne @two
    ; both: the one whose x is closer
    lda a_xl,x
    sec
    sbc a_xl
    sta d0
    lda a_xh,x
    sbc a_xh
    bpl :+
    lda #0
    sec
    sbc d0
    sta d0
:   lda a_xl,x
    sec
    sbc a_xl+1
    sta d1
    lda a_xh,x
    sbc a_xh+1
    bpl :+
    lda #0
    sec
    sbc d1
    sta d1
:   lda d1
    cmp d0
    bcs @one
@two:
    ldy #1
@one:
    lda a_xl,y
    cmp a_xl,x
    lda a_xh,y
    sbc a_xh,x
    bcc @left
    clc
    rts
@left:
    sec
    rts
.endproc

; the bullet-maker: unseen, fires a bullet towards the nearest player every two seconds or so
.proc h_bullet_maker
    inc a_timer,x
    lda a_timer,x
    cmp #140
    bcc @out
    lda #0
    sta a_timer,x
    lda dxh                     ; only when on the screen, and not right beside a player
    bne @out
    jsr nearest_player
    php
    lda #T_SHOT
    jsr a_spawn_at
    bcs @no
    plp
    lda #$FE
    ldx #$40
    bcs :+
    lda #1
    ldx #0
:   sta a_vxh,y
    txa
    sta a_dir,y
    lda #$80
    sta a_vxl,y
    lda #SFX_FIREBALL
    sta snd_sfx_req
    ldx cur
@out:
    rts
@no:
    plp
    ldx cur
    rts
.endproc

; bullets and the boss's fire: straight on through everything
.proc h_shot
    jsr a_move_x
    jsr a_touch
    bcc :+
    lda #SFX_STOMP
    sta snd_sfx_req
    jsr a_kill
    ldx cur
:   lda a_type,x
    cmp #T_BOSSFIRE
    beq @fire
    lda #0
    jmp a_draw_std
@fire:
    lda a_dir,x
    sta spr_attr
    lda #EF_PODOBOO
    jmp a_draw
.endproc

; the lava ball: leaps out of its place and falls back
.proc h_podoboo
    lda a_state,x
    bne @air
    inc a_timer,x
    lda a_timer,x
    cmp #90
    bcc @out
    lda #1
    sta a_state,x
    lda #$FA
    sta a_vyh,x
    lda #0
    sta a_vyl,x
    sta a_anim,x                ; pixels above its place... counted by time instead
@out:
    rts
@air:
    lda a_vyl,x
    clc
    adc #$28
    sta a_vyl,x
    bcc :+
    inc a_vyh,x
:   jsr a_move_y
    inc a_anim,x
    lda a_anim,x
    cmp #96                     ; up and down again in 96 frames: back where it began
    bcc :+
    lda #0
    sta a_state,x
    sta a_timer,x
    rts
:   jsr a_touch
    lda a_vyh,x
    and #$80
    eor #$80
    sta spr_attr                ; head down on the way down
    lda #EF_PODOBOO
    jmp a_draw
.endproc

; the bar of fire: six balls on an arm turning about the middle of its cell
sin32:  .byte 0, 25, 49, 71, 90, 106, 117, 125, 127, 125, 117, 106, 90, 71, 49, 25
.proc h_firebar
    lda frame
    and #3
    bne :+
    lda a_type,x
    cmp #T_FIREBAR_CW
    beq @cw
    dec a_anim,x
    jmp :+
@cw:
    inc a_anim,x
:   lda a_anim,x
    and #31
    sta d6                      ; angle, 32 steps
    lda #0
    sta d7                      ; ball number
@ball:
    ; offset = sin/cos * (ball * 8) / 128  ->  (table * ball) / 16
    lda d6
    jsr @sin
    sta d4                      ; y offset
    lda d6
    clc
    adc #8
    jsr @sin
    sta d5                      ; x offset
    ; place on screen: actor + 4 + offset
    lda d5
    clc
    adc #4
    ldy #0
    cmp #$80
    bcc :+
    dey
:   clc
    adc dxl
    sta scrx
    tya
    adc dxh
    bne @skip
    lda d4
    clc
    adc #4
    ldy #0
    cmp #$80
    bcc :+
    dey
:   clc
    adc dyl
    sta scry
    tya
    adc dyh
    bne @skip
    lda scry
    cmp #VIEW_H
    bcs @skip
    lda #0
    sta spr_attr
    lda #ST_BALL
    jsr draw8
    jsr @hit
@skip:
    inc d7
    lda d7
    cmp #6
    bne @ball
    rts
@sin:                           ; A = angle -> sin(angle) * ball * 8 / 128, signed
    and #31
    tay
    and #15
    tax
    lda sin32,x
    sta d0                      ; 0..127
    ; * ball (0..5) / 16
    lda #0
    sta d1
    ldx d7
    beq @z
:   clc
    adc d0
    bcc :+
    inc d1
:   dex
    bne :--
    lsr d1
    ror
    lsr d1
    ror
    lsr d1
    ror
    lsr d1
    ror
@z: cpy #16
    bcc :+
    eor #$FF
    clc
    adc #1
:   ldx cur
    rts
@hit:                           ; a ball at view position scrx, scry (8x8): does it touch a player?
    ldy #1
@hp:
    lda a_type,y
    cmp #T_PLAYER
    bne @hn
    lda a_state,y
    cmp #PS_ALIVE
    bne @hn
    ; player's view position
    lda a_xl,y
    sec
    sbc camx
    sta d0
    lda a_yl,y
    sec
    sbc camy
    sta d1
    lda scrx
    sec
    sbc d0
    clc
    adc #5
    cmp #18                     ; ball x in player x - 5 .. + 12
    bcs @hn
    lda scry
    sec
    sbc d1
    clc
    adc #6
    cmp #20
    bcs @hn
    sty plr
    jsr player_hurt
    ldx cur
    ldy plr
@hn:
    dey
    bpl @hp
    rts
.endproc

plat_vl: .byte $C0, $40
plat_vh: .byte $00, $FF
; platforms: 32 wide, ridden by players (player.s looks for them).  a_state counts the way there and back.
.proc h_platform
    lda a_type,x
    cmp #T_PLATFORM_FALL
    beq @fall
    inc a_timer,x
    lda a_timer,x
    cmp #96
    bcc :+
    lda #0
    sta a_timer,x
    lda a_state,x
    eor #1
    sta a_state,x
:   lda #0
    sta a_vxl,x
    sta a_vxh,x
    sta a_vyl,x
    sta a_vyh,x
    lda a_state,x               ; 0.75 a frame, there and back
    and #1
    tay
    lda a_type,x
    cmp #T_PLATFORM_H
    bne @v
    lda plat_vl,y
    sta a_vxl,x
    lda plat_vh,y
    sta a_vxh,x
    jmp @go
@v: lda plat_vl,y
    sta a_vyl,x
    lda plat_vh,y
    sta a_vyh,x
@go:
    jsr a_move_x
    jsr a_move_y
    jmp @draw
@fall:
    lda a_state,x               ; set by a player standing on it
    beq @draw
    lda a_vyl,x
    clc
    adc #$18
    sta a_vyl,x
    bcc :+
    inc a_vyh,x
:   jsr a_move_y
@draw:
    lda dyh
    bne @out
    lda dyl
    cmp #VIEW_H
    bcs @out
    sta scry
    lda #3
    sta spr_attr
    lda #0
    sta d7
@seg:
    lda d7
    asl
    asl
    asl
    clc
    adc dxl
    sta scrx
    lda dxh
    adc #0
    bne :+
    lda #ST_PLAT
    jsr draw8
:   inc d7
    lda d7
    cmp #4
    bne @seg
@out:
    rts
.endproc

; things that come out of blocks, and the free mushroom / 1-up cells
.proc h_item
    lda a_type,x
    cmp #T_FLOWER
    beq @still
    cmp #T_STAR
    bne @walk
    jsr a_physics
    lda phys
    lsr
    bcc @w2
    lda #$FC
    sta a_vyh,x
    bne @w2
@walk:
    jsr a_physics
@w2:
    lda phys
    and #2
    beq @still
    jsr a_turn
@still:
    jsr a_touch
    bcc @draw
    ; taken by player Y
    lda a_type,x
    jsr player_item
    ldx cur
    jmp a_remove
@draw:
    lda #0
    jmp a_draw_std
.endproc

; a coin jumping out of a block
.proc h_coinpop
    jsr a_move_y
    lda a_vyl,x
    clc
    adc #$50
    sta a_vyl,x
    bcc :+
    inc a_vyh,x
:   dec a_timer,x
    bne :+
    jmp a_remove
:   lda dxh
    bne @out
    lda dyh
    bne @out
    lda dxl
    clc
    adc #4
    sta scrx
    lda dyl
    cmp #VIEW_H
    bcs @out
    sta scry
    lda #2
    sta spr_attr
    lda #ST_COINSM
    jmp draw8
@out:
    rts
.endproc

; the pieces of a broken brick: four bits flying apart (drawn from one actor)
.proc h_bits
    jsr a_move_y
    lda a_vyl,x
    clc
    adc #$50
    sta a_vyl,x
    bcc :+
    inc a_vyh,x
:   inc a_anim,x
    dec a_timer,x
    bne :+
    jmp a_remove
:   lda dyh
    bne @out
    lda dxh
    bne @out
    lda #2
    sta spr_attr
    lda #3
    sta d7
@bit:
    lda a_anim,x                ; spread grows with time
    ldy d7
    cpy #2
    bcs :+
    lsr
:   sta d0
    lda d7
    lsr
    bcc @r
    lda dxl
    sec
    sbc d0
    bcc @nx
    bcs @px
@r: lda dxl
    clc
    adc d0
    bcs @nx
    adc #8
    bcs @nx
@px:
    sta scrx
    lda dyl
    ldy d7
    cpy #2
    bcc :+
    clc
    adc #8
:   cmp #VIEW_H
    bcs @nx
    sta scry
    lda #ST_BRICKBIT
    jsr draw8
@nx:
    dec d7
    bpl @bit
@out:
    rts
.endproc

; the vine growing out of a block: every 8 frames the cell above becomes vine, until something is in the way
.proc h_vine
    inc a_timer,x
    lda a_timer,x
    and #7
    bne @draw
    lda #8
    ldy #$F8                    ; the cell above
    jsr probe
    lsr
    bcs @stop
    lda py+1
    bmi @stop
    jsr point_cell
    lda #C_VINE
    jsr set_cell
    ldx cur
    lda a_yl,x
    sec
    sbc #16
    sta a_yl,x
    bcs :+
    dec a_yh,x
:   inc a_anim,x
    lda a_anim,x
    cmp #40
    bcc @draw
@stop:
    jmp a_remove
@draw:
    lda #0
    jmp a_draw_std
.endproc

; a player's fireball: bounces along the ground, used up by walls and enemies
.proc h_fireball
    jsr a_physics
    lda phys
    lsr
    bcc :+
    lda #$FD
    sta a_vyh,x
    lda #$80
    sta a_vyl,x
:   lda phys
    and #2
    bne @gone
    lda #F_NOFIRE
    jsr hit_enemies
    bcs @gone
    dec a_timer,x
    beq @gone
    lda dxh
    bne @gone
    lda dyh
    bne @out
    lda dxl
    clc
    adc #4
    sta scrx
    lda dyl
    clc
    adc #4
    cmp #VIEW_H
    bcs @out
    sta scry
    lda frame
    asl
    asl
    asl
    asl
    and #$C0
    sta spr_attr
    lda #ST_SPARK
    jmp draw8
@gone:
    dec fireballs
    bpl :+
    lda #0
    sta fireballs
:   jmp a_remove
@out:
    rts
.endproc

; the hammer thrower: paces, hops now and then, throws
.proc h_bro
    jsr a_physics
    inc a_timer,x
    lda a_timer,x
    and #$3F
    bne :+
    jsr a_turn
:   lda a_timer,x
    cmp #150
    bcc :+
    lda #0
    sta a_timer,x
    lda phys
    lsr
    bcc :+
    lda #$FB
    sta a_vyh,x
:   lda a_timer,x
    and #$3F
    cmp #$20
    bne @touch
    lda #T_HAMMER
    jsr a_spawn_at
    bcs @touch
    lda #$FC
    sta a_vyh,y
    sty d7
    jsr nearest_player
    ldy d7
    lda #1
    bcc :+
    lda #$FE
:   sta a_vxh,y
    lda #$80
    sta a_vxl,y
@touch:
    jsr a_touch
    bcc :+
    lda #SFX_STOMP
    sta snd_sfx_req
    jsr a_kill
    ldx cur
:   lda #1
    jmp a_draw_std
.endproc

.proc h_hammer
    lda a_vyl,x
    clc
    adc #$30
    sta a_vyl,x
    bcc :+
    inc a_vyh,x
:   jsr a_move_x
    jsr a_move_y
    lda dyh
    beq :+
    bmi :+
    jmp a_remove
:   jsr a_touch
    lda dxh
    bne @out
    lda dyh
    bne @out
    lda dxl
    clc
    adc #4
    sta scrx
    lda dyl
    cmp #VIEW_H
    bcs @out
    sta scry
    lda frame
    asl
    asl
    asl
    asl
    and #$C0
    ora #3
    sta spr_attr
    lda #ST_HAMMER
    jmp draw8
@out:
    rts
.endproc

; the cloud rider: keeps above the nearest player, drops spinies
.proc h_lakitu
    jsr nearest_player
    lda #0
    sta a_vxl,x
    lda #1
    bcc :+
    lda #$FF
:   sta a_vxh,x
    jsr a_move_x
    inc a_timer,x
    lda a_timer,x
    cmp #200
    bcc @touch
    lda #0
    sta a_timer,x
    lda #T_SPINY
    jsr a_spawn_at
    bcs @touch
    lda #$90
    sta a_vxl,y
    lda #$FF
    sta a_vxh,y
    lda #$40
    sta a_dir,y
@touch:
    jsr a_touch
    bcc :+
    lda #SFX_STOMP
    sta snd_sfx_req
    jsr a_kill
    ldx cur
:   lda #0
    jmp a_draw_std
.endproc

; the boss: paces, hops, breathes fire; five fireballs defeat him (a_state counts them), or the axe (player.s)
.proc h_boss
    jsr a_physics
    lda phys
    and #2
    beq :+
    jsr a_turn
:   inc a_timer,x
    lda a_timer,x
    and #$7F
    bne :+
    jsr a_turn
:   lda a_timer,x
    cmp #110
    bne :+
    lda phys
    lsr
    bcc :+
    lda #$FC
    sta a_vyh,x
:   lda a_timer,x
    cmp #170
    bcc @touch
    lda #0
    sta a_timer,x
    lda #T_BOSSFIRE
    jsr a_spawn_at
    bcs @touch
    sty d7
    jsr nearest_player
    ldy d7
    lda #1
    ldx #0
    bcc :+
    lda #$FE
    ldx #$40
:   sta a_vxh,y
    txa
    sta a_dir,y
    lda #$80
    sta a_vxl,y
    ldx cur
    lda #SFX_FIREBALL
    sta snd_sfx_req
@touch:
    ; fireballs wear him down
    ldy #NA-1
@fb:
    lda a_type,y
    cmp #T_FIREBALL
    bne @nf
    jsr overlap
    bcc @nf
    lda #T_NONE
    sta a_type,y
    dec fireballs
    inc a_state,x
    lda a_state,x
    cmp #5
    bcc @nf
    jsr a_kill
    ldx cur
    jmp @draw
@nf:
    dey
    cpy #2
    bcs @fb
    jsr a_touch
@draw:
    lda #1
    jmp a_draw_std
.endproc

; the crusher: waits; when a player comes under it, drops; then climbs back
.proc h_thwomp
    lda a_state,x
    bne @s1
    jsr nearest_player
    lda a_xl,x
    sec
    sbc a_xl,y
    clc
    adc #24
    cmp #48
    bcs @touch
    lda #1
    sta a_state,x
    lda #0
    sta a_anim,x
    beq @touch
@s1:
    cmp #1
    bne @s2
    lda #4
    sta a_vyh,x
    lda #0
    sta a_vxl,x
    sta a_vxh,x
    jsr a_collide
    inc a_anim,x                ; frames fallen
    lda phys
    lsr
    bcc @touch
    lda #2
    sta a_state,x
    lda #50
    sta a_timer,x
    lda #SFX_THWOMP
    sta snd_sfx_req
    bne @touch
@s2:
    cmp #2
    bne @s3
    dec a_timer,x
    bne @touch
    lda #3
    sta a_state,x
    lda a_anim,x
    asl
    asl
    sta a_anim,x                ; pixels to climb back: 4 a frame down, 1 a frame up
    bne @touch
@s3:
    lda a_yl,x
    bne :+
    dec a_yh,x
:   dec a_yl,x
    dec a_anim,x
    bne @touch
    lda #0
    sta a_state,x
@touch:
    jsr a_touch
    lda #0
    jmp a_draw_std
.endproc

; the ghost: comes for the nearest player while he looks away
.proc h_boo
    jsr nearest_player
    php
    ; the player faces it when his flip bit points at it
    lda a_dir,y
    plp
    bcs @pl                     ; player is to the left of the ghost
    cmp #0                      ; player to the right: faces it if he faces left
    bne @stay
    lda #$60
    sta a_vxl,x
    lda #0
    sta a_vxh,x
    sta a_dir,x
    beq @go
@pl:
    cmp #$40
    bne @stay                   ; faces right = towards the ghost
    lda #$A0
    sta a_vxl,x
    lda #$FF
    sta a_vxh,x
    lda #$40
    sta a_dir,x
@go:
    lda #0
    sta a_vyh,x
    lda a_yl,y
    cmp a_yl,x
    lda a_yh,y
    sbc a_yh,x
    lda #$50
    bcs :+
    lda #$FF
    sta a_vyh,x
    lda #$B0
:   sta a_vyl,x
    jsr a_move_x
    jsr a_move_y
@stay:
    jsr a_touch
    lda #0
    jmp a_draw_std
.endproc
