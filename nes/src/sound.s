; Sound driver for the 2A03: music on pulse 1, pulse 2, triangle and noise (no DPCM), sound
; effects on pulse 2, triangle and noise. The code, its tables and the sound effects are in the
; SOUND bank ($8000); the songs are in PRG banks BANK_SONGS.. which the driver maps at $A000
; (MMC3 register 7) while it runs.
;
; Use: .include this file inside the SOUND segment (assemble with -I build -I src: it pulls in
; sound_ids.inc and the generated build/music.inc itself, which also fills the SONGn segments).
; With the bank at $8000:
;     jsr snd_init          once (silences the APU, clears the driver's RAM)
;     jsr snd_update        once a frame (60 Hz); clobbers A, X, Y
; snd_update leaves a song bank at $A000: the caller puts its own bank back (MMC3 register 7)
; and the bank select register. The includer must define `mmc3_sel` (a RAM byte): the driver
; stores 7 there before it writes 7 to $8000, so an interrupt that uses the select register can
; put it back from that byte.
; The game talks to the driver only through RAM, at any time, from any bank:
;     snd_song_req = SONG_xxx (1..NUM_SONGS) starts a song, SONG_STOP ($FF) stops the music
;     snd_sfx_req  = SFX_xxx  plays a sound effect (a later request in the same frame wins)
;     snd_pause    non-zero: the music is held silent, sound effects still play
;     snd_active   (read only) is non-zero while a song plays; a jingle sets it to 0 at its end
; Requests are taken (and cleared) by the next snd_update.
;
; RAM: zero page $F0-$FF and $0100-$018E (the bottom of the stack page), all at fixed addresses.
; The song format is described in tools/mml2nes.py, which writes build/music.inc; the sound
; effects' in tools/sndfx.py.

.include "sound_ids.inc"

; ---------------------------------------------------------------- RAM
snd_song_req = $0100
snd_sfx_req  = $0101
snd_pause    = $0102
snd_active   = $0103        ; music channels still playing

; music channels: 0 pulse 1, 1 pulse 2, 2 triangle, 3 noise
sch_ptr_lo   = $0104        ; next byte of the channel's stream; high byte 0 = channel idle
sch_ptr_hi   = $0108
sch_len      = $010C        ; ticks until the next event
sch_deflen   = $0110        ; current note length
sch_ret_lo   = $0114        ; where a called bar returns to
sch_ret_hi   = $0118
sch_rep      = $011C        ; times the called bar still plays
sch_tr       = $0120        ; transpose, semitones
sch_env_lo   = $0124        ; next step of the volume envelope
sch_env_hi   = $0128
sch_env_cnt  = $012C        ; frames the current envelope step still lasts
sch_vol      = $0130        ; envelope volume 0-15 now
sch_chvol    = $0134        ; the note's own volume, in the high nibble
sch_state    = $0138        ; 0 silent, 1 envelope running, 2 released (dying away), 3 envelope holds
sch_gate     = $013C        ; frames until the note is released (0: not before its end)
sch_gatedef  = $0140        ; ... for the notes that follow
sch_age      = $0144        ; frames since the note began (stops at 255)
sch_per_lo   = $0148        ; timer period of the note (noise: the $400E value)
sch_per_hi   = $014C
sch_note     = $0150        ; the note (period table index, transposed)
sch_inst_lo  = $0154        ; instrument record (not for the noise)
sch_inst_hi  = $0158
sch_sl_lo    = $015C        ; pitch offset that dies away (bend into a note, glide), in period units
sch_sl_hi    = $0160
sch_vibph    = $0164        ; vibrato phase
sch_vamp     = $0168        ; vibrato depth of this note, in period units
sch_arp      = $016C        ; chord shape (0 = none)
sch_arpi     = $0170        ; which note of the chord sounds
; sound effect channels: 0 pulse 2, 1 triangle, 2 noise
sfx_ptr_lo   = $0174        ; high byte 0 = idle
sfx_ptr_hi   = $0177
sfx_hold     = $017A        ; frames the current record still lasts
sfx_ctl      = $017D        ; duty / volume now
sfx_per_lo   = $0180
sfx_per_hi   = $0183
snd_hi_sent  = $0186        ; (2) last value written to $4003 / $4007 ($FF: write it again)
snd_bank     = $0188        ; PRG bank of the song that plays
snd_frame    = $0189        ; frame counter (arpeggio step)
snd_tempo    = $018A        ; (2) ticks per frame * 65536
snd_clock    = $018C        ; (2) fraction of a tick
snd_late     = $018E        ; a tick is still to be given to the triangle and the noise
SND_RAM_END  = $018F

snd_ptr      = $F0          ; (2) stream pointer while reading events
snd_iptr     = $F2          ; (2) the channel's instrument
snd_eptr     = $F4          ; (2) envelope pointer; product of snd_mul
snd_drums    = $F6          ; (2) the song's drum table
snd_tmp      = $F8          ; period being worked out
snd_tmp2     = $F9
snd_tmp3     = $FA
snd_reg      = $FB          ; register offset of the pulse being written (0 or 4)
snd_m0       = $FC
snd_m1       = $FD
snd_m2       = $FE
snd_m3       = $FF

; stream commands (see tools/mml2nes.py)
SC_REST  = $60
SC_TIE   = $61
SC_GATE  = $62
SC_CALL  = $63
SC_RET   = $64
SC_VOL   = $65
SC_ARP   = $66
SC_INST  = $67
SC_TR    = $68
SC_CALLN = $69
SC_JUMP  = $6A
SC_END   = $6B

snd_begin:

; ---------------------------------------------------------------- snd_init
; Silence everything and forget all state.
snd_init:
    lda #$40
    sta $4017               ; no frame IRQ
    lda #0
    sta $4010               ; no DPCM IRQ
    ldx #SND_RAM_END - $0100
@clear:
    sta a:$00FF,x
    dex
    bne @clear
    ldx #$0F
@clear_zp:
    sta $F0,x
    dex
    bpl @clear_zp
    lda #$0F
    sta $4015               ; the four channels on
    lda #$30                ; volume 0, length counter halted
    sta $4000
    sta $4004
    sta $400C
    lda #$80
    sta $4008
    lda #$08                ; sweep off (negate set, so low notes are not muted)
    sta $4001
    sta $4005
    sta $400B               ; load the length counters once
    sta $400F
    lda #$FF
    sta snd_hi_sent
    sta snd_hi_sent+1
    lda #BANK_SONGS
    sta snd_bank
    ldx #3
@inst:
    jsr snd_chan_reset
    dex
    bpl @inst
    rts

; the song's bank at $A000
snd_map:
    lda #7
    sta mmc3_sel
    sta $8000
    lda snd_bank
    sta $8001
    rts

; ---------------------------------------------------------------- snd_update
snd_update:
    jsr snd_map
    ; requests from the game
    ldx snd_song_req
    beq @no_song
    lda #0
    sta snd_song_req
    jsr snd_start_song
@no_song:
    ldx snd_sfx_req
    beq @no_sfx
    lda #0
    sta snd_sfx_req
    jsr snd_start_sfx
@no_sfx:
    inc snd_frame
    lda snd_pause
    beq :+
    jmp @paused
:
    ; music: the song clock makes a tick every 1/tempo frames
    clc
    lda snd_clock
    adc snd_tempo
    sta snd_clock
    lda snd_clock+1
    adc snd_tempo+1
    sta snd_clock+1
    php
    lda snd_late            ; triangle and noise read their events the frame after the pulses
    beq @no_late            ; (a bar line's worth of work is too much for one frame)
    lda #0
    sta snd_late
    ldx #3
    jsr snd_tick
    dex
    jsr snd_tick
@no_late:
    plp
    bcc @no_tick
    inc snd_late
    ldx #1
    jsr snd_tick
    dex
    jsr snd_tick
@no_tick:
    ldx #3
@chan:
    jsr snd_chan
    dex
    bpl @chan
    ; APU registers. A sound effect takes pulse 2 / triangle / noise away from the music;
    ; the music channel keeps running underneath and is heard again when the effect ends.
    ldx #0
    jsr snd_out_pulse
    lda sfx_ptr_hi
    bne @tri
    ldx #1
    jsr snd_out_pulse
@tri:
    lda sfx_ptr_hi+1
    bne @noise
    lda sch_vol+2           ; the triangle is only on or off
    cmp #TRI_ON
    bcc @tri_off
    ldx #2
    jsr snd_pitch
    lda #$FF
    sta $4008
    lda snd_tmp
    sta $400A
    lda snd_tmp2
    ora #$08
    sta $400B
    bne @noise
@tri_off:
    lda #$80
    sta $4008
@noise:
    lda sfx_ptr_hi+2
    bne @sfx
    lda sch_vol+3
    ora sch_chvol+3
    tay
    lda snd_velmul,y
    ora #$30
    sta $400C
    lda sch_per_lo+3
    sta $400E
    jmp @sfx
@paused:                    ; the music is silent and stands still
    lda #$30
    sta $4000
    ldx sfx_ptr_hi
    bne :+
    sta $4004
:   ldx sfx_ptr_hi+2
    bne :+
    sta $400C
:   lda sfx_ptr_hi+1
    bne @sfx
    lda #$80
    sta $4008
@sfx:
    ldx #2
@fx:
    lda sfx_ptr_hi,x
    beq @fx_next
    jsr snd_sfx_chan
@fx_next:
    dex
    bpl @fx
    rts

TRI_ON = 4                  ; the triangle sounds while its envelope is at least this

; ---------------------------------------------------------------- a channel's frame
; Channel X (0-3): the note's age, its release, its volume envelope.
snd_chan:
    inc sch_age,x
    bne :+
    dec sch_age,x
:   lda sch_gate,x
    beq @no_gate
    dec sch_gate,x
    bne @no_gate
    lda sch_state,x
    lsr a                   ; (1 or 3: sounding)
    bcc @no_gate
    lda #2
    sta sch_state,x         ; let the note go
@no_gate:
    lda sch_state,x
    beq @silent
    cmp #2
    beq @release
    bcs @done               ; (3: the envelope holds)
    lda sch_env_cnt,x
    beq @fetch
    dec sch_env_cnt,x
    rts
@fetch:                     ; each envelope byte is a volume (low nibble) held for
    lda sch_env_lo,x        ; high nibble + 1 frames; $FF holds the volume it reached
    sta snd_eptr
    lda sch_env_hi,x
    sta snd_eptr+1
    ldy #0
    lda (snd_eptr),y
    cmp #$FF
    beq @hold
    tay
    and #$0F
    sta sch_vol,x
    tya
    lsr a
    lsr a
    lsr a
    lsr a
    sta sch_env_cnt,x
    inc sch_env_lo,x
    bne @done
    inc sch_env_hi,x
@done:
    rts
@hold:
    lda #3
    sta sch_state,x
    rts
@release:                   ; the volume falls by the instrument's release rate
    lda sch_inst_lo,x
    sta snd_iptr
    lda sch_inst_hi,x
    sta snd_iptr+1
    ldy #INS_REL
    lda (snd_iptr),y
    ora sch_vol,x
    tay
    lda snd_relmul,y
    sta sch_vol,x
    bne @done
@silent:
    lda #0
    sta sch_vol,x
    sta sch_state,x
    rts

; ---------------------------------------------------------------- pitch
; The period channel X (0-2) sounds at this frame -> snd_tmp (low), snd_tmp2 (high): the note,
; the chord note whose turn it is, the bend or glide that dies away, vibrato.
snd_pitch:
    lda sch_inst_lo,x
    sta snd_iptr
    lda sch_inst_hi,x
    sta snd_iptr+1
    ldy sch_arp,x
    beq @no_arp
    lda snd_frame           ; chord: the next of its notes every two frames
    lsr a
    bcs @same
    inc sch_arpi,x
    lda sch_arpi,x
    cmp snd_arp_n,y
    bcc @same
    lda #0
    sta sch_arpi,x
@same:
    lda sch_arpi,x
    beq @add
    cmp #2
    bcc @second
    beq @third
    lda snd_arp_3,y
    bcs @add                ; (always)
@second:
    lda snd_arp_1,y
    bcc @add                ; (always)
@third:
    lda snd_arp_2,y
@add:
    clc
    adc sch_note,x
    tay
    lda snd_period_lo,y
    sta sch_per_lo,x
    lda snd_period_hi,y
    sta sch_per_hi,x
@no_arp:
    lda sch_per_lo,x
    sta snd_tmp
    lda sch_per_hi,x
    sta snd_tmp2
    lda sch_sl_lo,x
    ora sch_sl_hi,x
    beq @no_slide
    clc
    lda snd_tmp
    adc sch_sl_lo,x
    sta snd_tmp
    lda snd_tmp2
    adc sch_sl_hi,x
    and #$07
    sta snd_tmp2
    jsr snd_slide_decay
@no_slide:
    ldy #INS_VIBD
    lda (snd_iptr),y
    beq @done
    sta snd_m2
    ldy #INS_VIBDELAY
    lda sch_age,x
    cmp (snd_iptr),y
    bcc @done               ; vibrato comes in after a while
    bne @run
    ; its depth for this note: half a semitone * depth / 8
    ldy sch_note,x
    lda snd_semi,y
    sta snd_m0
    lda snd_m2
    jsr snd_mul
    lda snd_eptr
    clc
    adc #4
    lsr a
    lsr a
    lsr a
    sta sch_vamp,x
@run:
    ldy #INS_VIBINC
    lda sch_vibph,x
    clc
    adc (snd_iptr),y
    sta sch_vibph,x
    and #$60                ; eight steps a cycle: 0 + ++ + 0 - -- -
    beq @done
    cmp #$40
    beq @full
    lda sch_vamp,x
    lsr a
    bpl @swing              ; (always)
@full:
    lda sch_vamp,x
@swing:
    sta snd_m0
    lda sch_vibph,x
    bmi @down
    sec                     ; pitch up: shorter period
    lda snd_tmp
    sbc snd_m0
    sta snd_tmp
    bcs @done
    dec snd_tmp2
    rts
@down:
    clc
    lda snd_tmp
    adc snd_m0
    sta snd_tmp
    bcc @done
    inc snd_tmp2
@done:
    rts

; the pitch offset of channel X dies away: by the instrument's rule a half, a quarter or three
; quarters of it are left after each frame
snd_slide_decay:
    ldy #INS_SLIDE
    lda (snd_iptr),y
    and #3
    cmp #3
    beq @three
    tay
    bne @shift
    iny
@shift:
    lda sch_sl_hi,x
    cmp #$80
    ror sch_sl_hi,x
    ror sch_sl_lo,x
    dey
    bne @shift
    lda sch_sl_hi,x         ; (-1 would stay -1 for ever)
    and sch_sl_lo,x
    cmp #$FF
    bne @done
@zero:
    lda #0
    sta sch_sl_lo,x
    sta sch_sl_hi,x
@done:
    rts
@three:
    lda sch_sl_lo,x
    sta snd_m0
    lda sch_sl_hi,x
    cmp #$80
    ror a
    ror snd_m0
    cmp #$80
    ror a
    ror snd_m0
    sta snd_m1              ; a quarter of it
    ora snd_m0
    beq @zero
    lda snd_m1
    and snd_m0
    cmp #$FF
    beq @zero
    sec
    lda sch_sl_lo,x
    sbc snd_m0
    sta sch_sl_lo,x
    lda sch_sl_hi,x
    sbc snd_m1
    sta sch_sl_hi,x
    rts

; snd_eptr (16 bit) = snd_m0 * A, A < 8.  Keeps X; uses snd_m1.
snd_mul:
    asl a
    asl a
    asl a
    asl a
    asl a
    sta snd_m1
    lda #0
    sta snd_eptr
    sta snd_eptr+1
    ldy #3
@bit:
    asl snd_eptr
    rol snd_eptr+1
    asl snd_m1
    bcc @next
    clc
    lda snd_eptr
    adc snd_m0
    sta snd_eptr
    bcc @next
    inc snd_eptr+1
@next:
    dey
    bne @bit
    rts

; ---------------------------------------------------------------- pulse output
; Write music channel X (0 or 1) to its pulse: volume + duty and the period. The high period
; byte is written only when it changes (a write restarts the waveform, which clicks).
snd_out_pulse:
    ldy snd_pulse_reg,x
    sty snd_reg
    lda sch_vol,x
    bne @on
    lda #$30                ; silent
    sta $4000,y
    rts
@on:
    ora sch_chvol,x
    tay
    lda snd_velmul,y
    sta snd_tmp3
    jsr snd_pitch
    ldy #INS_DUTYF          ; the pulse width may change a while into the note
    lda sch_age,x
    cmp (snd_iptr),y
    ldy #INS_CTL0
    bcc :+
    iny
:   lda (snd_iptr),y
    ora snd_tmp3
    ldy snd_reg
    sta $4000,y
    lda snd_tmp
    sta $4002,y
    lda snd_tmp2
    cmp snd_hi_sent,x
    beq @done
    sta snd_hi_sent,x
    ora #$08
    sta $4003,y
@done:
    rts

snd_pulse_reg:  .byte 0, 4

; ---------------------------------------------------------------- sound effect channels
; One record a frame for effect channel X (0 pulse 2, 1 triangle, 2 noise); see tools/sndfx.py.
snd_sfx_chan:
    lda sfx_hold,x
    beq @read
    dec sfx_hold,x
    jmp @out
@read:
    lda sfx_ptr_lo,x
    sta snd_ptr
    lda sfx_ptr_hi,x
    sta snd_ptr+1
    ldy #0
    lda (snd_ptr),y
    iny
    cmp #$FF
    bne :+
    jmp @end
:
    sta sfx_ctl,x
    and #$10
    beq @no_period
    lda (snd_ptr),y
    iny
    sta sfx_per_lo,x
    cpx #2
    beq @no_period
    lda (snd_ptr),y
    iny
    sta sfx_per_hi,x
@no_period:
    lda sfx_ctl,x
    and #$20
    beq @no_hold
    lda (snd_ptr),y
    iny
    sta sfx_hold,x
@no_hold:
    tya
    clc
    adc snd_ptr
    sta sfx_ptr_lo,x
    lda snd_ptr+1
    adc #0
    sta sfx_ptr_hi,x
@out:
    cpx #1
    beq @tri
    bcs @noise
    lda sfx_ctl
    ora #$30
    sta $4004
    lda sfx_per_lo
    sta $4006
    lda sfx_per_hi
    cmp snd_hi_sent+1
    beq @done
    sta snd_hi_sent+1
    ora #$08
    sta $4007
@done:
    rts
@tri:
    lda sfx_ctl+1
    and #$0F
    beq @tri_off
    lda #$FF
    sta $4008
    lda sfx_per_lo+1
    sta $400A
    lda sfx_per_hi+1
    ora #$08
    sta $400B
    rts
@noise:
    lda sfx_ctl+2
    ora #$30
    sta $400C
    lda sfx_per_lo+2
    sta $400E
    rts
@end:                       ; the channel goes back to the music
    lda #0
    sta sfx_ptr_hi,x
    cpx #1
    beq @tri_off
    bcs @noise_off
    lda #$30
    sta $4004
    lda #$FF                ; pulse 2: the music's period must be sent again
    sta snd_hi_sent+1
    rts
@tri_off:
    lda #$80
    sta $4008
    rts
@noise_off:
    lda #$30
    sta $400C
    rts

; ---------------------------------------------------------------- ticks and events
; One tick for channel X (X is kept): count the note down, at its end read the next events.
snd_tick:
    lda sch_ptr_hi,x
    beq @done
    dec sch_len,x
    beq snd_read
@done:
    rts

; Read channel X's stream up to (and including) the next note, rest or tie.
snd_read:
    lda sch_ptr_lo,x
    sta snd_ptr
    lda sch_ptr_hi,x
    sta snd_ptr+1
    ldy #0
@next:
    lda (snd_ptr),y
    bmi @length
    iny
    cmp #SC_GATE
    bcs :+
    jmp snd_event           ; note, REST, TIE
:   beq @gate
    cmp #SC_RET
    bcc @call
    bne :+
    jmp @ret
:   cmp #SC_ARP
    bcc @vol
    beq @arp
    cmp #SC_TR
    bcc @inst
    beq @tr
    cmp #SC_JUMP
    bcc @calln
    beq @goto
    jmp @end
@vol:
    lda (snd_ptr),y
    iny
    sta sch_chvol,x
    jmp @next
@length:
    and #$7F
    sta sch_deflen,x
    iny
    bne @next
@gate:
    lda (snd_ptr),y
    iny
    sta sch_gatedef,x
    jmp @next
@arp:
    lda (snd_ptr),y
    iny
    sta sch_arp,x
    jmp @next
@tr:
    lda (snd_ptr),y
    iny
    sta sch_tr,x
    jmp @next
@inst:                      ; INST addr
    lda (snd_ptr),y
    iny
    sta sch_inst_lo,x
    lda (snd_ptr),y
    iny
    sta sch_inst_hi,x
    jmp @next

@goto:                      ; JUMP addr
    lda (snd_ptr),y
    pha
    iny
    lda (snd_ptr),y
    sta snd_ptr+1
    pla
    sta snd_ptr
    ldy #0
    jmp @next

@end:                       ; the channel is finished: its last note dies away
    lda #0
    sta sch_ptr_hi,x
    dec snd_active
    cpx #3
    beq @end_done
    lda sch_state,x
    lsr a
    bcc @end_done
    lda #2
    sta sch_state,x
@end_done:
    rts

@call:                      ; CALL addr: play a shared bar once
    lda #1
    bne @call_n
@calln:                     ; CALLN count addr
    lda (snd_ptr),y
    iny
@call_n:
    sta sch_rep,x
    tya                     ; return to the byte after the bar's address
    clc
    adc #2
    adc snd_ptr
    sta sch_ret_lo,x
    lda snd_ptr+1
    adc #0
    sta sch_ret_hi,x
@bar:                       ; continue in the bar whose address is in the stream
    lda (snd_ptr),y
    pha
    iny
    lda (snd_ptr),y
    sta snd_ptr+1
    pla
    sta snd_ptr
    ldy #0
    jmp @next
@ret:                       ; end of a called bar
    dec sch_rep,x
    beq @ret_done
    sec                     ; again: its address is in the two bytes before the return address
    lda sch_ret_lo,x
    sbc #2
    sta snd_ptr
    lda sch_ret_hi,x
    sbc #0
    sta snd_ptr+1
    ldy #0
    beq @bar
@ret_done:
    lda sch_ret_lo,x
    sta snd_ptr
    lda sch_ret_hi,x
    sta snd_ptr+1
    ldy #0
    jmp @next

; A = note, REST or TIE read from channel X's stream at snd_ptr + Y: it lasts the current length
snd_event:
    pha
    tya
    clc
    adc snd_ptr
    sta sch_ptr_lo,x
    lda snd_ptr+1
    adc #0
    sta sch_ptr_hi,x
    lda sch_deflen,x
    sta sch_len,x
    pla
    cmp #SC_REST
    bcc @note
    bne @tie
    cpx #3                  ; REST: a sounding note is let go (a drum rings on)
    beq @rest_done
    lda sch_state,x
    lsr a
    bcc @rest_done
    lda #2
    sta sch_state,x
@rest_done:
    rts
@tie:                       ; TIE: the note goes on; it may be let go in this stretch
    lda sch_gatedef,x
    sta sch_gate,x
    rts
@note:
    cpx #3
    bne @tone
    asl a                   ; a drum: its noise period and envelope
    asl a
    tay
    lda (snd_drums),y
    sta sch_per_lo+3
    iny
    lda (snd_drums),y
    sta sch_env_lo+3
    iny
    lda (snd_drums),y
    sta sch_env_hi+3
    jmp @begin
@tone:
    clc
    adc sch_tr,x
    sta snd_m2              ; the note
    lda sch_inst_lo,x
    sta snd_iptr
    lda sch_inst_hi,x
    sta snd_iptr+1
    ldy #INS_SLIDE
    lda (snd_iptr),y
    bpl @bend
    lda sch_per_lo,x        ; glide: from the pitch of the note before, if there was one
    ora sch_per_hi,x
    beq @bend
    ldy snd_m2
    sec
    lda sch_per_lo,x
    sbc snd_period_lo,y
    sta sch_sl_lo,x
    lda sch_per_hi,x
    sbc snd_period_hi,y
    sta sch_sl_hi,x
    jsr snd_slide_decay     ; (the first frame is part of the way already)
    jmp @set
@bend:                      ; bend into the note: half a semitone * 2^(n-2) off at first (n = 1..5)
    ldy #INS_BEND
    lda (snd_iptr),y
    beq @no_bend
    sta snd_m3
    ldy snd_m2
    lda snd_semi,y
    sta snd_eptr
    lda #0
    sta snd_eptr+1
    lda snd_m3
    and #$07
    tay
    dey
    bne @more
    lsr snd_eptr
    bpl @sign               ; (always)
@more:
    dey
    beq @sign
@double:
    asl snd_eptr
    rol snd_eptr+1
    dey
    bne @double
@sign:
    lda snd_m3
    bpl @bend_set           ; bit 7: the note begins sharp
    sec
    lda #0
    sbc snd_eptr
    sta snd_eptr
    lda #0
    sbc snd_eptr+1
    sta snd_eptr+1
@bend_set:
    lda snd_eptr
    sta sch_sl_lo,x
    lda snd_eptr+1
    sta sch_sl_hi,x
    jmp @set
@no_bend:
    sta sch_sl_lo,x
    sta sch_sl_hi,x
@set:
    ldy snd_m2
    tya
    sta sch_note,x
    lda snd_period_lo,y
    sta sch_per_lo,x
    lda snd_period_hi,y
    sta sch_per_hi,x
    ldy #INS_ENV
    lda (snd_iptr),y
    sta sch_env_lo,x
    iny
    lda (snd_iptr),y
    sta sch_env_hi,x
    lda #0
    sta sch_arpi,x
    sta sch_vibph,x
    sta sch_vamp,x
    lda sch_gatedef,x
    sta sch_gate,x
@begin:                     ; the envelope starts
    lda #1
    sta sch_state,x
    lda #0
    sta sch_env_cnt,x
    sta sch_age,x
    rts

; ---------------------------------------------------------------- starting things
; a channel as a song finds it
snd_chan_reset:
    lda #0
    sta sch_ptr_hi,x
    sta sch_vol,x
    sta sch_state,x
    sta sch_gate,x
    sta sch_gatedef,x
    sta sch_tr,x
    sta sch_rep,x
    sta sch_arp,x
    sta sch_per_lo,x
    sta sch_per_hi,x
    sta sch_sl_lo,x
    sta sch_sl_hi,x
    lda #$F0
    sta sch_chvol,x
    lda #<snd_inst_none
    sta sch_inst_lo,x
    lda #>snd_inst_none
    sta sch_inst_hi,x
    rts

; X = song request: stop the music; 1..NUM_SONGS start that song
snd_start_song:
    stx snd_tmp
    ldx #3
@stop:
    jsr snd_chan_reset
    dex
    bpl @stop
    lda #0
    sta snd_active
    sta snd_late
    ldx snd_tmp
    cpx #NUM_SONGS+1
    bcs @done
    lda snd_song_bank-1,x
    sta snd_bank
    lda snd_song_lo-1,x
    sta snd_ptr
    lda snd_song_hi-1,x
    sta snd_ptr+1
    jsr snd_map
    ldy #0
    lda (snd_ptr),y
    sta snd_tempo
    iny
    lda (snd_ptr),y
    sta snd_tempo+1
    iny
    lda (snd_ptr),y
    sta snd_drums
    iny
    lda (snd_ptr),y
    sta snd_drums+1
    ldx #0
@channel:
    iny
    lda (snd_ptr),y
    sta sch_ptr_lo,x
    iny
    lda (snd_ptr),y
    sta sch_ptr_hi,x
    beq @unused
    inc snd_active
    lda #1                  ; its first event is read on the first tick ...
    sta sch_len,x
@unused:
    inx
    cpx #4
    bne @channel
    sec                     ; ... which is in the next snd_update (this one has done enough)
    lda #$FF
    sbc snd_tempo
    sta snd_clock
    lda #$FF
    sbc snd_tempo+1
    sta snd_clock+1
@done:
    rts

; X = sound effect request (1..NUM_SFX): replaces any effect that is playing
snd_start_sfx:
    cpx #NUM_SFX+1
    bcs @done
    dex
    txa
    asl a
    sta snd_tmp
    asl a
    adc snd_tmp             ; * 6 (carry is clear: at most 42 effects)
    tay
    ldx #0
@channel:
    lda sfx_table,y
    sta sfx_ptr_lo,x
    lda sfx_table+1,y
    sta sfx_ptr_hi,x
    lda #0
    sta sfx_hold,x
    sta sfx_ctl,x
    iny
    iny
    inx
    cpx #3
    bne @channel
    lda #$FF                ; pulse 2 may change hands: send the high period byte again
    sta snd_hi_sent+1
@done:
    rts
.assert NUM_SFX <= 42, error, "snd_start_sfx: more than 42 sound effects"

; the instrument of a channel that has none yet
snd_inst_none:
    .byte $30, $30, 255, <snd_env_none, >snd_env_none, 0, 0, 0, 0, 0, 1
snd_env_none:
    .byte $FF

; ---------------------------------------------------------------- tables, sound effects; the songs
.include "music.inc"

.assert * - snd_begin <= $2000, error, "sound driver + data are larger than the 8 KB bank"
SND_SIZE = * - snd_begin
