; The two players.  They are actors 0 and 1 (a_type = T_PLAYER once in the game).
; a_xl/a_yl is the top left of the 16x16 cell the feet are in; a big player's head is 12 above that.

PS_ALIVE = 1
PS_DYING = 2
PS_DEAD  = 3
PS_WARP  = 4
PS_GOAL  = 5
PS_EMERGE = 6                   ; coming out of a pipe

WALK_MAX = $0180
RUN_MAX  = $0280
P_ACC    = $0E
P_DEC    = $10
P_SKID   = $28
JUMP_V   = $FB70                ; -4.56
JUMP_RUN = $FB00                ; -5.0
GRAV_UP  = $26                  ; while rising with the button held
GRAV_DN  = $68
FALL_MAX = $0480

.segment "GAME"

; ------------------------------------------------------------------ one frame of player X
.proc player_update
    stx cur
    stx plr
    lda a_type,x
    bne @have
    cpx #1
    bne @out
    lda pad_new+1               ; player 2 joins with START
    and #BTN_START
    beq @out
    lda p_joined+1
    bne @out
    lda a_state
    cmp #PS_ALIVE
    bne @out
    jmp player_join
@out:
    rts
@have:
    ; where on the screen (for drawing)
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
    lda a_state,x
    cmp #PS_ALIVE
    bne :+
    jmp alive
:   cmp #PS_DYING
    beq @dying
    cmp #PS_WARP
    beq @warp
    cmp #PS_GOAL
    beq @goal
    cmp #PS_EMERGE
    beq @emerge
    rts
@emerge:
    jmp emerge_step
@dying:
    lda a_vyl,x
    clc
    adc #$30
    sta a_vyl,x
    bcc :+
    inc a_vyh,x
:   jsr a_move_y
    dec a_timer,x
    bne :+
    lda #PS_DEAD
    sta a_state,x
    rts
:   jmp player_draw
@warp:
    lda a_timer,x
    beq :+
    dec a_timer,x
    jsr warp_slide
:   jmp player_draw
@goal:
    lda a_timer,x
    beq :+
    dec a_timer,x
:   lda #0
    sta a_vxl,x
    sta a_vxh,x
    sta p_slide,x
    lda flag_on                 ; at the pole: down it at the flag's pace
    beq @fall
    lda a_xl,x
    sec
    sbc flag_x
    tay
    lda a_xh,x
    sbc flag_x+1
    bne @fall
    cpy #32
    bcs @fall
    lda #0
    sta a_vyl,x
    lda #2
    sta a_vyh,x
    jsr a_physics
    lda phys
    eor #1
    and #1
    sta p_slide,x
    jmp player_draw
@fall:
    jsr a_physics
    jmp player_draw
.endproc

.proc alive
    lda p_inv,x
    beq :+
    dec p_inv,x
:   lda p_star,x
    beq :+
    lda frame
    and #3
    bne :+
    dec p_star,x
:
    ; ---------------- left and right
    lda pad,x
    sta t0
    lda #0
    sta p_duck,x
    lda p_pow,x
    beq :+
    lda p_ground,x
    beq :+
    lda t0
    and #BTN_DOWN
    beq :+
    inc p_duck,x
    lda t0
    and #<~(BTN_LEFT|BTN_RIGHT)
    sta t0
:   ; speed and its sign apart: t2/t3 = |vx|, t1 = $40 if leftwards
    lda #0
    sta t1
    lda a_vxl,x
    sta t2
    lda a_vxh,x
    sta t3
    bpl :+
    lda #$40
    sta t1
    lda #0
    sec
    sbc t2
    sta t2
    lda #0
    sbc t3
    sta t3
:   lda t0
    and #BTN_LEFT|BTN_RIGHT
    beq @coast
    cmp #BTN_LEFT|BTN_RIGHT
    beq @coast
    ldy #0
    and #BTN_LEFT
    beq :+
    ldy #$40
:   sty t4                      ; wanted direction
    tya
    sta a_dir,x
    lda t2
    ora t3
    beq @same
    lda t4
    cmp t1
    beq @same
    ; against the motion: brake hard
    lda #P_SKID
    jsr @slow
    jmp @setv
@same:
    lda t4
    sta t1
    lda t2
    clc
    adc #P_ACC
    sta t2
    bcc :+
    inc t3
:   ; top speed: walking, or running with B
    ldy #>WALK_MAX
    lda #<WALK_MAX
    sta t5
    lda t0
    and #BTN_B
    beq :+
    ldy #>RUN_MAX
    lda #<RUN_MAX
    sta t5
:   sty t6
    lda t2
    cmp t5
    lda t3
    sbc t6
    bcc @setv
    lda t5
    sta t2
    lda t6
    sta t3
    jmp @setv
@coast:
    lda p_ground,x
    beq @setv
    lda #P_DEC
    jsr @slow
@setv:
    lda t1
    bne :+
    lda t2
    sta a_vxl,x
    lda t3
    sta a_vxh,x
    jmp @jump
:   lda #0
    sec
    sbc t2
    sta a_vxl,x
    lda #0
    sbc t3
    sta a_vxh,x
    jmp @jump
@slow:                          ; |vx| -= A, not below 0
    sta t5
    lda t2
    sec
    sbc t5
    sta t2
    bcs :+
    dec t3
    bpl :+
    lda #0
    sta t2
    sta t3
:   rts

    ; ---------------- up and down
@jump:
    lda p_climb,x
    beq @noclimb
    jmp climbing
@noclimb:
    lda pad_new,x
    and #BTN_A
    beq @nojump
    lda lvl_flags
    lsr
    bcc :+
    lda #$FE                    ; under water: a stroke
    sta a_vyh,x
    lda #$40
    sta a_vyl,x
    lda #SFX_SWIM
    sta snd_sfx_req
    bne @nojump
:   lda p_ground,x
    beq @nojump
    lda #<JUMP_V
    ldy #>JUMP_V
    pha
    lda t3
    cmp #2
    pla
    bcc :+
    lda #<JUMP_RUN
    ldy #>JUMP_RUN
:   sta a_vyl,x
    tya
    sta a_vyh,x
    lda #1
    sta p_jump,x
    lda #0
    sta p_ground,x
    sta p_ride,x
    lda #SFX_JUMP
    ldy p_pow,x
    beq :+
    lda #SFX_BIGJUMP
:   sta snd_sfx_req
@nojump:
    lda pad,x
    and #BTN_A
    bne :+
    sta p_jump,x
:   ; gravity
    lda lvl_flags
    lsr
    bcc @air
    lda #$0C
    bne @addg
@air:
    lda #GRAV_DN
    ldy p_jump,x
    beq @addg
    ldy a_vyh,x
    bpl @addg
    lda #GRAV_UP
@addg:
    clc
    adc a_vyl,x
    sta a_vyl,x
    lda a_vyh,x
    adc #0
    sta a_vyh,x
    bmi @moved
    ; falling: not faster than FALL_MAX (1.5 under water)
    ldy #>FALL_MAX
    lda lvl_flags
    lsr
    bcc :+
    ldy #1
:   sty t5
    lda a_vyh,x
    cmp t5
    bcc @moved
    lda t5
    sta a_vyh,x
    lda #<FALL_MAX
    sta a_vyl,x
@moved:
    jsr player_move
    jmp after_move
.endproc

; on a vine: up and down with the pad, off with A or sideways off the vine
.proc climbing
    lda #0
    sta a_vxl,x
    sta a_vxh,x
    sta a_vyl,x
    sta a_vyh,x
    lda pad,x
    and #BTN_UP
    beq :+
    lda #$FF
    sta a_vyh,x
:   lda pad,x
    and #BTN_DOWN
    beq :+
    lda #1
    sta a_vyh,x
:   lda pad_new,x
    and #BTN_A
    beq :+
    lda #0
    sta p_climb,x
    lda #<JUMP_V
    sta a_vyl,x
    lda #>JUMP_V
    sta a_vyh,x
    lda #1
    sta p_jump,x
    lda #SFX_JUMP
    sta snd_sfx_req
:   jsr player_move
    lda #8
    ldy #8
    jsr probe
    ldy pcell
    lda cell_class,y
    cmp #CL_CLIMB
    beq :+
    lda #0
    sta p_climb,x
:   jmp after_move
.endproc

; ------------------------------------------------------------------ moving through the level
; walls, floor, ceiling for a box 12 wide and 14 or 28 high
.proc player_move
    lda #0
    sta phys
    ; carried by a platform
    ldy p_ride,x
    beq @nor
    dey
    lda a_type,y
    cmp #T_PLATFORM_H
    bne @nor
    lda a_xs,x
    clc
    adc a_vxl,y
    sta a_xs,x
    lda a_xl,x
    adc a_vxh,y
    sta a_xl,x
    lda a_vxh,y
    bmi :+
    lda a_xh,x
    adc #0
    sta a_xh,x
    jmp @nor
:   lda a_xh,x
    adc #$FF
    sta a_xh,x
@nor:
    lda #0
    sta p_ride,x
    jsr a_move_x
    ; which side to test: the way we move, or the way the pad pushes when standing against a wall
    lda a_vxl,x
    ora a_vxh,x
    bne @bysign
    lda pad,x
    and #BTN_RIGHT
    bne @right
    lda pad,x
    and #BTN_LEFT
    bne @left
    jmp @vert
@bysign:
    lda a_vxh,x
    bmi @left
@right:
    lda #13
    jsr @side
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
    jsr @side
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
    lda #0
    sta a_xs,x
    sta a_vxl,x
    sta a_vxh,x
    lda #2
    sta phys
@vert:
    jsr a_move_y
    lda a_vyh,x
    bmi @up
    ; ---- floor
    lda #3
    ldy #16
    jsr probe
    jsr @floor
    bcs @land
    lda #12
    ldy #16
    jsr probe
    jsr @floor
    bcs @land
    jsr ride_check
    bcs @landed
    lda #0
    sta p_ground,x
    rts
@land:
    lda pcell
    sta t7
    jsr snap_feet
    ldy t7
    lda cell_class,y
    cmp #CL_SPRING
    beq @spring
    cmp #CL_NOTE
    beq @note
    cmp #CL_HURT
    bne @landed
    ldy plr
    jsr player_hurt
    ldx cur
@landed:
    lda #1
    sta p_ground,x
    lda #0
    sta p_jump,x
    lda phys
    ora #1
    sta phys
    rts
@spring:
    lda #$F9
    ldy pad,x
    bpl :+
    lda #$F7
:   bne @boing
@note:
    lda #$FA
@boing:
    sta a_vyh,x
    lda #0
    sta a_vyl,x
    sta p_ground,x
    lda #1
    sta p_jump,x
    lda #SFX_SPRING
    sta snd_sfx_req
    rts
@up:
    ; ---- ceiling: the middle of the head first, so a block is hit squarely
    lda #0
    sta p_ground,x
    lda #8
    jsr @head
    bcs @bonk
    lda #4
    jsr @head
    bcs @bonk
    lda #11
    jsr @head
    bcs @bonk
    rts
@bonk:
    lda #1
    sta a_vyh,x
    lda #0
    sta a_vyl,x
    sta p_jump,x
    lda phys
    ora #4
    sta phys
    jsr point_cell
    jmp block_hit

@head:                          ; A = x offset: carry set if the head is in something solid there
    pha
    jsr head_y
    tay
    pla
    jsr probe
    lsr
    bcs @hy
    ldy pcell
    lda cell_class,y
    cmp #CL_HIDDEN
    bne @hn
    lda py                      ; hidden blocks only from underneath: the head must be in their lower part
    and #15
    cmp #8
    bcc @hn
@hy:
    sec
    rts
@hn:
    clc
    rts
@side:                          ; A = x offset: carry set if any of the box's heights is in a wall there
    sta t6
    ldy #13
    jsr probe
    lsr
    bcs @sy
    lda t6
    ldy #3
    jsr probe
    lsr
    bcs @sy
    lda p_pow,x
    beq @sn
    lda p_duck,x
    bne @sn
    lda t6
    ldy #$F6                    ; -10: the upper cell of a big player
    jsr probe
    lsr
    bcs @sy
@sn:
    clc
    rts
@sy:
    sec
    rts
@floor:
    lsr
    bcs @fy
    lsr
    bcc @fn
    lda py
    and #15
    cmp #7
    bcs @fn
@fy:
    sec
    rts
@fn:
    clc
    rts
.endproc

; A = y offset of the top of player X's box
.proc head_y
    lda p_pow,x
    beq @small
    lda p_duck,x
    bne @small
    lda #$F4                    ; -12
    rts
@small:
    lda #2
    rts
.endproc

; is player X coming down onto a platform?  carry set: placed on it
.proc ride_check
    ldy #NA-1
@loop:
    lda a_type,y
    cmp #T_PLATFORM_H
    bcc @next
    cmp #T_PLATFORM_FALL+1
    bcs @next
    ; feet (y + 16) within 0..7 below the platform's top
    lda a_yl,x
    clc
    adc #16
    sec
    sbc a_yl,y
    cmp #8
    bcs @next
    lda a_yh,x                  ; (same 256-line band, near enough)
    cmp a_yh,y
    bne @next
    ; x + 8 within platform x - 2 .. x + 34
    lda a_xl,x
    clc
    adc #10
    sta d0
    lda a_xh,x
    adc #0
    sta d1
    lda d0
    sec
    sbc a_xl,y
    sta d0
    lda d1
    sbc a_xh,y
    bne @next
    lda d0
    cmp #36
    bcs @next
    lda a_yl,y
    sec
    sbc #16
    sta a_yl,x
    lda a_yh,y
    sbc #0
    sta a_yh,x
    lda #0
    sta a_ys,x
    sta a_vyl,x
    sta a_vyh,x
    tya
    clc
    adc #1
    sta p_ride,x
    lda a_type,y
    cmp #T_PLATFORM_FALL
    bne :+
    lda #1
    sta a_state,y
:   sec
    rts
@next:
    dey
    cpy #2
    bcs @loop
    clc
    rts
.endproc

; ------------------------------------------------------------------ after moving: what the player touches
.proc after_move
    ; the cell at the middle of the body
    lda #8
    ldy #8
    jsr probe
    jsr touch_cell
    ldx cur
    lda a_state,x
    cmp #PS_ALIVE
    beq :+
    jmp player_draw
:   lda p_pow,x
    beq :+
    lda #8
    ldy #$F8
    jsr probe
    ldy pcell
    lda cell_class,y
    cmp #CL_COIN
    bne :+
    jsr touch_cell
    ldx cur
:   ; stay on the screen
    lda dxh
    bmi @offl
    bne @offr
    lda dxl
    cmp #241
    bcc @xok
@offr:
    lda camx
    clc
    adc #240
    sta a_xl,x
    lda camx+1
    adc #0
    sta a_xh,x
    jmp @stop
@offl:
    lda camx
    sta a_xl,x
    lda camx+1
    sta a_xh,x
@stop:
    lda #0
    sta a_vxl,x
    sta a_vxh,x
@xok:
    ; not far above the level's top (and under water not above it at all)
    lda a_yh,x
    bpl @topok
    lda lvl_flags
    lsr
    bcs @wtop
    lda a_yh,x
    cmp #$FF
    bne @atop
    lda a_yl,x
    cmp #$C0
    bcs @topok
@atop:                          ; air: no higher than 64 above
    lda #$FF
    sta a_yh,x
    lda #$C0
    sta a_yl,x
    bne @tstop
@wtop:                          ; water: the surface is the top row
    lda #0
    sta a_yh,x
    sta a_yl,x
@tstop:
    lda #0
    sta a_vyl,x
    sta a_vyh,x
    sta a_ys,x
@topok:
    ; fallen out of the level, or off the bottom of the picture
    lda a_yh,x
    bmi @yok
    lda dyh
    bmi @yok
    bne @fell
    lda dyl
    cmp #VIEW_H+8
    bcc @yok
@fell:
    ldy plr
    jsr player_die
    ldx cur
    rts
@yok:
    ; fire
    lda pad_new,x
    and #BTN_B
    beq @nofire
    lda p_pow,x
    cmp #2
    bne @nofire
    lda fireballs
    cmp #2
    bcs @nofire
    lda #T_FIREBALL
    jsr a_spawn_at
    bcs @nofire
    inc fireballs
    lda #90
    sta a_timer,y
    lda #3
    sta a_vxh,y
    lda a_dir,x
    beq :+
    lda #$FD
    sta a_vxh,y
:   lda #12
    sta p_throw,x
    lda #SFX_FIREBALL
    sta snd_sfx_req
@nofire:
    jsr warp_check
    ldx cur
    jmp player_draw
.endproc

; the cell probe found (pcell, px/py) for player X
.proc touch_cell
    ldy pcell
    lda cell_class,y
    cmp #CL_COIN
    beq @coin
    cmp #CL_KILL
    beq @kill
    cmp #CL_CLIMB
    beq @climb
    cmp #CL_CHECK
    beq @check
    cmp #CL_GOAL
    beq @goal
    cmp #CL_AXE
    beq @axe
    rts
@axe:                           ; the boss falls and the way on is open; where there is no way on, the level is won
    lda lvl_nwarp
    beq @goal
    jsr point_cell
    lda #C_AIR
    jsr set_cell
    ldx #NA-1
:   lda a_type,x
    cmp #T_BOSS
    bne :+
    jsr a_kill
:   dex
    cpx #2
    bcs :--
    lda #SFX_BOSSFALL
    sta snd_sfx_req
    ldx plr
    rts
@coin:
    jsr point_cell
    jsr bare_cell
    jsr set_cell
    jmp add_coin
@kill:
    ldy plr
    jmp player_die
@climb:
    lda pad,x
    and #BTN_UP
    beq :+
    lda #1
    sta p_climb,x
    lda px                      ; onto the vine
    and #$F0
    sta a_xl,x
:   rts
@check:
    jsr point_cell
    lda #C_CHECK_ON
    jsr set_cell
    lda #1
    sta cp_on
    lda cur_sec
    sta cp_sec
    mov16 cp_x, gx
    mov16 cp_y, gy
    lda #SFX_CHECKPOINT
    sta snd_sfx_req
    rts
@goal:
    lda #1
    sta play_exit
    rts
.endproc

.proc add_coin
    lda #SFX_COIN
    sta snd_sfx_req
    inc hud_dirty
    inc coins
    lda coins
    cmp #100
    bcc :+
    lda #0
    sta coins
    inc lives
    lda #SFX_ONEUP
    sta snd_sfx_req
:   rts
.endproc

; ------------------------------------------------------------------ blocks
; player X's head hit cell (gx, gy), which is pcell
.proc block_hit
    ldy pcell
    lda cell_class,y
    cmp #CL_BRICK
    beq @brick
    cmp #CL_BLOCK
    beq @give
    cmp #CL_HIDDEN
    beq @give
    lda #SFX_BUMP
    sta snd_sfx_req
    rts
@brick:
    lda cell_arg,y
    bne @give
    jsr bump_kill
    ldx cur
    lda p_pow,x
    bne @break
    lda #SFX_BUMP
    sta snd_sfx_req
    rts
@break:
    jsr bare_cell
    jsr set_cell
    lda #SFX_BREAK
    sta snd_sfx_req
    lda #T_BITS
    jsr a_spawn_cell
    bcs :+
    lda #$FC
    sta a_vyh,y
    lda #40
    sta a_timer,y
:   ldx cur
    rts
@give:
    lda cell_arg,y
    sta t7
    jsr bump_kill
    lda t7
    cmp #IT_MULTI
    bne @single
    ; a block of many coins: ten, then it is used up
    lda gx
    cmp multi_x
    bne @first
    lda gy
    cmp multi_y
    beq @more
@first:
    lda gx
    sta multi_x
    lda gy
    sta multi_y
    lda #10
    sta multi_n
@more:
    dec multi_n
    beq @single
    jsr @coin
    ldx cur
    rts
@single:
    lda #C_USED
    jsr set_cell
    lda t7
    cmp #IT_COIN
    beq @coin
    cmp #IT_MULTI
    beq @coin
    cmp #IT_NONE
    beq @done
    ; something comes out, in the cell above
    lda #SFX_APPEAR
    sta snd_sfx_req
    dec16 gy
    ldx t7
    lda item_type,x
    cmp #T_MUSHROOM
    bne :+
    ldx cur                     ; a mushroom for the small, a flower for the big
    ldy p_pow,x
    beq :+
    lda #T_FLOWER
:   pha
    jsr a_spawn_cell
    pla
    bcs @done
    cmp #T_FLOWER
    beq @done
    cmp #T_VINE
    beq @done
    lda #$A0
    sta a_vxl,y
    lda #$FE
    sta a_vyh,y
@done:
    ldx cur
    rts
@coin:
    jsr add_coin
    dec16 gy
    lda #T_COINPOP
    jsr a_spawn_cell
    bcs :+
    lda #$FB
    sta a_vyh,y
    lda #26
    sta a_timer,y
:   inc16 gy
    ldx cur
    rts
.endproc
item_type:                      ; by IT_*
    .byte 0, 0, T_MUSHROOM, T_FLOWER, T_STAR, T_ONEUP, 0, T_VINE, T_POISON

; ------------------------------------------------------------------ getting hurt, bouncing, items
; (called from actors.s: these may change X; Y = player on entry)
.proc player_hurt
    lda a_state,y
    cmp #PS_ALIVE
    bne @out
    lda p_inv,y
    ora p_star,y
    bne @out
    lda p_pow,y
    beq player_die
    lda #0
    sta p_pow,y
    lda #120
    sta p_inv,y
    lda #SFX_HURT
    sta snd_sfx_req
    jmp player_page
@out:
    rts
.endproc
.proc player_die
    lda a_state,y
    cmp #PS_ALIVE
    bne @out
    lda #PS_DYING
    sta a_state,y
    lda #$FB
    sta a_vyh,y
    lda #0
    sta a_vyl,y
    sta a_vxl,y
    sta a_vxh,y
    sta p_pow,y
    sta p_star,y
    sta p_climb,y
    lda #110
    sta a_timer,y
    lda #SFX_HURT
    sta snd_sfx_req
    jsr player_page
    ; the last one standing?  then the music stops for the sad tune
    lda a_state
    cmp #PS_ALIVE
    beq @out
    lda a_type+1
    beq :+
    lda a_state+1
    cmp #PS_ALIVE
    beq @out
:   lda #SONG_DEAD
    sta snd_song_req
@out:
    rts
.endproc

; player `plr` landed on something: up he goes (higher with A held)
.proc player_bounce
    ldy plr
    lda #$FC
    ldx pad,y
    bpl :+
    lda #$FB
:   sta a_vyh,y
    lda #$80
    sta a_vyl,y
    lda #1
    sta p_jump,y
    lda #0
    sta p_ground,y
    ldx cur
    rts
.endproc

; player Y took the item of actor type A
.proc player_item
    cmp #T_MUSHROOM
    beq @mush
    cmp #T_FLOWER
    beq @flower
    cmp #T_STAR
    beq @star
    cmp #T_ONEUP
    beq @oneup
    jmp player_hurt             ; the bad mushroom
@mush:
    lda p_pow,y
    bne @sound
    lda #48
    sta p_grow,y
    lda #1
    sta p_pow,y
    bne @sound
@flower:
    lda p_pow,y
    bne :+
    lda #48
    sta p_grow,y
:   lda #2
    sta p_pow,y
@sound:
    lda #SFX_POWERUP
    sta snd_sfx_req
    jmp player_page
@star:
    lda #150
    sta p_star,y
    bne @sound
@oneup:
    inc lives
    inc hud_dirty
    lda #SFX_ONEUP
    sta snd_sfx_req
    rts
.endproc

; (player_draw picks the picture for the size he has)
.proc player_page
    rts
.endproc

; player 2 comes in beside player 1
.proc player_join
    lda #T_PLAYER
    sta a_type+1
    lda #1
    sta p_joined+1
    sta two_p
    ; fall through
.endproc
.proc player2_place
    lda #PS_ALIVE
    sta a_state+1
    lda a_xl
    sta a_xl+1
    lda a_xh
    sta a_xh+1
    lda a_yl
    sta a_yl+1
    lda a_yh
    sta a_yh+1
    lda #0
    sta a_vxl+1
    sta a_vxh+1
    sta a_vyl+1
    sta a_vyh+1
    sta p_pow+1
    sta p_star+1
    sta p_climb+1
    lda #90
    sta p_inv+1
    ldy #1
    jmp player_page
.endproc

; ------------------------------------------------------------------ drawing
; body and highlight colour of each player's ghost: as he is, then with fire power
hero_cols:
    .byte $11, $31, $13, $32    ; player 1: blue; violet
    .byte $1B, $3B, $1C, $3C    ; player 2: green; teal

.proc emerge_step               ; coming out of a pipe: he stands where he will be; only the picture comes sliding out, a_timer steps to go
    dec a_timer,x
    bne :+
    lda #PS_ALIVE
    sta a_state,x
    jmp player_draw
:   lda a_timer,x
    sta t0
    lda warp_t
    cmp #2
    bcs @short
    lda p_pow,x                 ; the big one has twice as far to come
    bne :+
@short:
    lsr t0
:   lda warp_t
    lsr
    tay                         ; 0 up or down, 1 sideways
    lda t0
    bcs @minus
    cpy #0
    bne :+
    adc dyl
    sta dyl
    bcc @drawn
    inc dyh
    bcs @drawn
:   adc dxl
    sta dxl
    bcc @drawn
    inc dxh
    bcs @drawn
@minus:
    cpy #0
    bne :+
    lda dyl
    sec
    sbc t0
    sta dyl
    bcs @drawn
    dec dyh
    jmp @drawn
:   lda dxl
    sec
    sbc t0
    sta dxl
    bcs @drawn
    dec dxh
@drawn:
    jmp player_draw
.endproc

; ---- which pose.  The hero's pictures (PF_..) and their order are tools/skin.py's HERO_FRAMES; a skin need not have
; them all: hero_pic says which picture is shown for each pose (the small hero's, then the big one's), hero_n how
; many steps his walk, run and swimming stroke have.  None of this changes how he moves.
STEP_PX = 6                     ; pixels from one step of the walk to the next
SWIM_T  = 8
; X = cur (kept).  Counts his steps and the short poses' time.
.proc player_steps
    lda p_throw,x
    beq :+
    dec p_throw,x
:   lda p_grow,x
    beq :+
    dec p_grow,x
:   lda a_vxl,x                 ; t2, t3 = how fast he goes, either way
    sta t2
    lda a_vxh,x
    sta t3
    bpl :+
    lda #0
    sec
    sbc t2
    sta t2
    lda #0
    sbc t3
    sta t3
:   ldy #STEP_PX
    lda p_ground,x
    bne @go
    lda lvl_flags
    lsr
    bcc @out                    ; in the air the legs wait
    lda #0                      ; under water: by time, quicker while a stroke lifts him
    sta p_af,x
    sta t2
    ldy #1
    lda a_vyh,x
    bpl :+
    iny
:   sty t3
    ldy #SWIM_T
@go:
    sty t4
    lda p_af,x
    clc
    adc t2
    sta p_af,x
    lda p_ad,x
    adc t3
    sta p_ad,x
    cmp t4
    bcc @out
    lda #0
    sta p_ad,x
    inc p_as,x
@out:
    rts
.endproc
; X = cur (kept).  Y = the pose
.proc player_pose
    ldy #PF_HURT
    lda a_state,x
    cmp #PS_DYING
    beq @got
    cmp #PS_GOAL
    bne @alive
    ldy #PF_WIN
    lda p_slide,x
    bne @hold                   ; down the pole, hand over hand
@got0:
    rts
@alive:
    cmp #PS_EMERGE
    beq :+
    cmp #PS_WARP
    bne @own
:   ldy #PF_STAND               ; into a pipe: upright, or walking if it lies on its side
    lda warp_t
    and #2
    beq @got
    lda a_timer,x
    lsr
    lsr
    lsr
    sta p_as,x
    ldy #0
    lda #PF_WALK1
    jmp @cycle
@own:
    ldy #PF_DUCK
    lda p_duck,x
    bne @got
    ldy #PF_GROW                ; in turns with what he does
    lda p_grow,x
    and #4
    bne @got
    ldy #PF_THROW
    lda p_throw,x
    bne @got
    lda p_climb,x
    beq :+
@hold:
    lda a_yl,x
    lsr
    lsr
    lsr
    and #1
    clc
    adc #PF_CLIMB1
    tay
@got:
    rts
:   lda p_ground,x
    bne @ground
    lda lvl_flags
    lsr
    bcc @air
    ldy #2                      ; the stroke
    lda #PF_SWIM1
    bne @cycle
@air:
    ldy #PF_JUMP
    lda a_vyh,x
    bmi @got
    ldy #PF_FALL
    rts
@ground:
    lda a_vxl,x
    ora a_vxh,x
    bne @moving
    ldy #PF_STAND
    lda frame                   ; standing about: for a moment every two seconds
    and #$7F
    cmp #$0C
    bcs @got
    ldy #PF_IDLE
    rts
@moving:
    lda a_vxh,x                 ; the d-pad against the way he goes: skidding
    asl
    lda #BTN_LEFT
    bcc :+
    lda #BTN_RIGHT
:   and pad,x
    beq :+
    ldy #PF_SKID
    rts
:   ldy #0
    lda t3
    cmp #2
    lda #PF_WALK1
    bcc @cycle
    iny
    lda #PF_RUN1
; A = the first pose, Y = which of hero_n: the step he is at
@cycle:
    sta t4
    lda p_pow,x
    beq :+
    iny
    iny
    iny
:   lda p_as,x
    cmp hero_n,y
    bcc :+
    lda #0
    sta p_as,x
:   clc
    adc t4
    tay
    rts
.endproc

.proc player_draw
    ldx cur
    jsr player_steps
    lda p_inv,x
    beq :+
    lda frame
    and #2
    beq :+
    rts
:   lda dxh
    bne @out
    lda dyh
    bne @out
    lda dxl
    cmp #249
    bcs @out
    lda dyl
    cmp #VIEW_H
    bcc :+
@out:
    rts
:   lda a_state,x
    cmp #PS_EMERGE
    beq @in
    cmp #PS_WARP
    bne :+
@in:
    lda warp_t
    cmp #4
    bcs :+
    jsr warp_mask
:   ; which picture: t0 = the first of its tiles, its page to nx_hero
    jsr player_pose
    lda p_pow,x
    beq :+
    tya
    clc
    adc #PF_COUNT
    tay
:   lda hero_pic,y
    sta t0
    cpx #0
    bne @two
    lsr                         ; player 1: two pictures to a page, 12 tiles each (4 small, 8 big), from tile $00
    tay
    lda hero_page1,y
    sta nx_hero
    lda t0
    and #1
    tay
    lda @tile,y
    jmp @page
@two:
    lsr                         ; player 2: four to a page, from tile $40
    lsr
    tay
    lda hero_page2,y
    sta nx_hero+1
    lda t0
    and #3
    tay
    lda @tile,y
    ora #$40
@page:
    sta t0
    jmp @colours
@tile: .byte 0, 12, 24, 36
@colours:
    ; colours: own palette, which turns violet (player 2's: teal) while he has fire; all of them in turn with a star
    txa
    asl
    asl
    tay                         ; 0 or 4: his place among the sprite colours
    lda p_pow,x
    cmp #2
    bne :+
    iny
    iny                         ; (the fire pair of hero_cols)
:   lda hero_cols,y
    pha
    lda hero_cols+1,y
    pha
    txa
    asl
    asl
    tay
    pla
    cmp palette+18,y
    beq :+
    sta palette+18,y
    inc pal_dirty
:   pla
    cmp palette+17,y
    beq :+
    sta palette+17,y
    inc pal_dirty
:   txa
    ldy p_star,x
    beq :+
    lda frame
    lsr
    and #3
:   ora a_dir,x
    ldy a_state,x
    cpy #PS_WARP
    bne :+
    ldy warp_t
    cpy #4
    bcc :+
    ora #$20                    ; through a door: behind it
:   sta spr_attr
    lda dxl
    sta scrx
    lda p_pow,x
    bne @big
    lda t0
    sta t1
    lda dyl
    sta scry
    jmp @quad
@big:
    lda t0
    clc
    adc #4
    sta t1
    lda dyl
    sec
    sbc #16
    bcc @lower                  ; head above the view: only the lower half
    sta scry
    jsr @quad
    lda scry
    clc
    adc #16
    sta scry
    jmp @quad2
@lower:
    lda dyl
    sta scry
@quad2:
    lda t1
    clc
    adc #4
    sta t1
@quad:                          ; four tiles t1..t1+3 at scrx, scry
    ldx oam_i
    cpx #$F0
    bcs @full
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
    ldy #0
    and #$40
    beq :+
    ldy #8
:   sty t2
    lda scrx
    clc
    adc t2
    sta oam+3,x
    sta oam+11,x
    lda scrx
    clc
    adc #8
    sec
    sbc t2
    sta oam+7,x
    sta oam+15,x
    lda t1
    sta oam+1,x
    clc
    adc #1
    sta oam+5,x
    adc #1
    sta oam+9,x
    adc #1
    sta oam+13,x
    txa
    clc
    adc #16
    sta oam_i
@full:
    ldx cur
    rts
.endproc

; ------------------------------------------------------------------ pipes and doors
; Is player X going into a warp?  The warp table is in the header's bank: 11 bytes each,
;   x, y (cell), kind (0 down into a pipe, 1 up, 2 rightwards, 3 leftwards, 4 door), section, x, y, way out
.proc warp_check
    lda lvl_nwarp
    bne :+
@none:
    rts
:   lda a_state,x
    cmp #PS_ALIVE
    bne @none
    ; only when a pad direction could mean it, pressed since he arrived (or a pair of pipes would pass him
    ; to and fro for as long as it is held)
    lda pad,x
    and #BTN_UP|BTN_DOWN|BTN_LEFT|BTN_RIGHT
    bne :+
    sta p_nowarp,x
    rts
:   lda p_nowarp,x
    bne @none
    lda #8
    ldy #8
    jsr probe
    jsr point_cell
    lda lvl_hbank
    bmi :+
    jsr set_r7
:   mov16 p0, lvl_warps
    lda #0
    sta t7
@loop:
    ; t0/t1 = gx - wx, t2/t3 = gy - wy
    ldy #0
    lda gx
    sec
    sbc (p0),y
    sta t0
    iny
    lda gx+1
    sbc (p0),y
    sta t1
    iny
    lda gy
    sec
    sbc (p0),y
    sta t2
    iny
    lda gy+1
    sbc (p0),y
    sta t3
    iny
    lda (p0),y                  ; kind
    ldx cur
    cmp #0
    beq @down
    cmp #1
    beq @upk
    cmp #2
    beq @rightk
    cmp #3
    beq @leftk
    ; door: UP pressed, standing in it
    lda pad_new,x
    and #BTN_UP
    beq @next
    lda t0
    ora t1
    bne @next
    jsr @y01
    bcs @take
    bcc @next
@down:
    lda pad,x
    and #BTN_DOWN
    beq @next
    lda p_ground,x
    beq @next
    lda t2
    and t3
    cmp #$FF                    ; one cell above the pipe's top
    bne @next
    jsr @x01
    bcs @take
    bcc @next
@upk:
    lda pad,x
    and #BTN_UP
    beq @next
    lda t3
    bne @next
    lda t2
    beq @next
    cmp #3
    bcs @next
    jsr @x01
    bcs @take
    bcc @next
@rightk:
    lda pad,x
    and #BTN_RIGHT
    beq @next
    lda t0
    and t1
    cmp #$FF
    bne @next
    jsr @y01
    bcs @take
    bcc @next
@leftk:
    lda pad,x
    and #BTN_LEFT
    beq @next
    lda t1
    bne @next
    lda t0
    beq @next
    cmp #3
    bcs @next
    jsr @y01
    bcs @take
@next:
    lda p0
    clc
    adc #11
    sta p0
    bcc :+
    inc p0+1
:   inc t7
    lda t7
    cmp lvl_nwarp
    beq :+
    jmp @loop
:   rts
@take:
    ldx cur
    lda warp_i
    bne :+                      ; (the other player is already on the way)
    lda t7
    clc
    adc #1
    sta warp_i
    ldy #4
    lda (p0),y
    sta warp_t                  ; kind, for the slide
    jsr warp_mouth
    lda warp_t
    cmp #4
    lda #SFX_PIPE
    bcc *+4
    lda #SFX_DOOR
    sta snd_sfx_req
:   lda #PS_WARP
    sta a_state,x
    lda #40
    sta a_timer,x
    lda #0
    sta a_vxl,x
    sta a_vxh,x
    sta a_vyl,x
    sta a_vyh,x
    rts
@x01:                           ; carry set if gx - wx is 0 or 1
    lda t1
    bne @no
    lda t0
    cmp #2
    bcs @no
    sec
    rts
@y01:
    lda t3
    bne @no
    lda t2
    cmp #2
    bcs @no
    sec
    rts
@no:
    clc
    rts
.endproc

; p0 -> the warp: its cell's near edge is the pipe's mouth (kinds 1 and 3: the far edge)
.proc warp_mouth
    ldy #0
    lda warp_t
    cmp #2
    bcs :+
    ldy #2
:   lda (p0),y
    sta warp_e
    iny
    lda (p0),y
    sta warp_e+1
    lda warp_t
    lsr
    bcc :+
    inc warp_e
    bne :+
    inc warp_e+1
:   ldy #0
    lda (p0),y
    sta warp_c
    iny
    lda (p0),y
    sta warp_c+1
    ldy #4
:   asl warp_e
    rol warp_e+1
    asl warp_c
    rol warp_c+1
    dey
    bne :-
    lda warp_c
    ora #8
    sta warp_c
    rts
.endproc

; the picture of a player going into a pipe: what is past the mouth is not seen.  Squares that lie behind the
; background, put before his own in the sprite list: where they are it is the background that shows, not he.
.proc warp_mask
    lda #$20
    sta spr_attr
    lda dxl
    sta scrx
    lda warp_t
    lsr                         ; carry: kinds 1 and 3, the 32 (16) pixels before the mouth
    and #1
    bne @side
    lda warp_e
    bcc :+
    sbc #32
    sta t0
    lda warp_e+1
    sbc #0
    jmp :++
:   sta t0
    lda warp_e+1
:   sta t1
    lda t0
    sec
    sbc camy
    sta t0
    lda t1
    sbc camy+1
    sta t1
    jmp @rows
@side:
    lda warp_e
    bcc :+
    sbc #16
    sta t0
    lda warp_e+1
    sbc #0
    jmp :++
:   sta t0
    lda warp_e+1
:   sta t1
    lda t0
    sec
    sbc camx
    sta scrx
    lda t1
    sbc camx+1
    bne @out                    ; (at the edge of the picture)
    lda dyl
    sec
    sbc #16
    sta t0
    lda #0
    sbc #0
    sta t1
@rows:                          ; only the rows he is in: t2 = his top line, t3 = the line under his feet
    lda dyl
    clc
    adc #16
    sta t3
    lda dyl
    ldy p_pow,x
    beq :+
    sec
    sbc #16
    bcs :+
    lda #0
:   sta t2
    lda #4
    sta t4
@row:
    lda t1
    bne @next
    lda t0
    cmp #VIEW_H
    bcs @next
    cmp t3
    bcs @next
    sta scry
    adc #7                      ; (carry clear) the row's last line
    cmp t2
    bcc @next
    lda #ST_MASK
    jsr draw8
    lda scrx
    cmp #248
    bcs @next
    pha
    adc #8
    sta scrx
    lda #ST_MASK
    jsr draw8
    pla
    sta scrx
@next:
    lda t0
    clc
    adc #8
    sta t0
    bcc :+
    inc t1
:   dec t4
    bne @row
@out:
    ldx cur
    rts
.endproc

; a player going into a pipe: first to the middle of one that stands, then in, a pixel at a time and all the way
.proc warp_slide
    lda warp_t
    cmp #4
    bcs @stay                   ; (a door)
    cmp #2
    bcs @half
    lda a_timer,x
    cmp #32
    bcc @sink
    lda a_xl,x
    cmp warp_c
    beq @stay
    lda a_xh,x
    sbc warp_c+1
    bcs :+
    jsr @right
    lda a_xl,x
    cmp warp_c
    bne @right
@stay:
    rts
:   jsr @left
    lda a_xl,x
    cmp warp_c
    bne @left
    rts
@sink:
    lda p_pow,x                 ; the big one has twice as far to go
    bne @go
@half:
    lda a_timer,x
    cmp #32
    bcs @stay
    lsr
    bcs @stay
@go:
    lda warp_t
    beq @down
    cmp #1
    beq @up
    cmp #2
    beq @right
    cmp #3
    beq @left
    rts
@down:
    inc a_yl,x
    bne :+
    inc a_yh,x
:   rts
@up:
    lda a_yl,x
    bne :+
    dec a_yh,x
:   dec a_yl,x
    rts
@right:
    inc a_xl,x
    bne :+
    inc a_xh,x
:   rts
@left:
    lda a_xl,x
    bne :+
    dec a_xh,x
:   dec a_xl,x
    rts
.endproc
