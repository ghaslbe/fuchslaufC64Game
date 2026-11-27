; ============================================================================
; Fuchs-Jump'n'Run fuer den C64
; Bauen: ./build.sh     (erzeugt game.prg)
; Steuerung: Joystick in Port 2 oder Tastatur A / D = laufen, W / Leertaste = springen
; ============================================================================
!cpu 6510

SCREEN  = $0400
COLRAM  = $d800
SPRDATA = $2000                 ; Sprite-Bloecke ab Block $80
CHARSET = $3800
FONT    = CHARSET + $c0 * 8     ; Zeichen $c0-$ff = Schrift aus dem ROM
WORK    = $a000                 ; Arbeitskopie der Level, im RAM unter dem BASIC-ROM

BORDER  = 6
IN_LEFT = 1
IN_RIGHT = 2
IN_JUMP = 4

GRAVITY = $0040                 ; 0,25 Pixel pro Bild^2
JUMP_V  = $10000 - $0540        ; Absprung: 5,25 Pixel pro Bild nach oben
BOUNCE_V = $10000 - $0380       ; Abprall nach Sprung auf Gegner
MAX_FALL = 5
WALK    = 2                     ; Pixel pro Bild

; Trefferbox des Fuchses innerhalb des 24 x 21 Sprites
BOX_L   = 5
BOX_R   = 18
FEET_L  = 6
FEET_R  = 17
BOX_TOP = 3
BOX_H   = 21

; ---------------------------------------------------------------- Zeropage
ptr     = $02
ptr2    = $04
scr     = $06
colp    = $08
mapptr  = $0a
lptr    = $0c
px_lo   = $10
px_hi   = $11
py      = $12
py_frac = $13
vy_lo   = $14
vy_hi   = $15
on_ground = $16
facing  = $17                   ; 0 = rechts, 1 = links
moving  = $18
input   = $19
prev_input = $1a
frame   = $1b
screen_no = $1c
star_ones = $1d
star_tens = $1e
lives   = $1f
entry_xlo = $20
entry_xhi = $21
entry_y = $22
nx_lo   = $23
nx_hi   = $24
ny      = $25
chk_xlo = $26
chk_xhi = $27
chk_y   = $28
tcol    = $29
trow    = $2a
tidx    = $2b
dcol    = $2c
drow    = $2d
dw      = $2e
dh      = $2f
tmp     = $30
flags_tmp = $31
save_y  = $32
map_run = $33
msb     = $34
enable  = $35
xhi     = $36
phalf   = $37
auto_pos = $38
auto_cnt = $39
m_pos   = $3a                   ; Musik: naechster Schritt
m_count = $3b                   ; Musik: Bilder bis zum naechsten Schritt
die_cnt = $3c
cur_start = $3d                 ; erster Bildschirm des aktuellen Levels
text_col = $3e                  ; Farbe der Schrift (haengt vom Himmel ab)
sfx_ptr = $5b                   ; Soundeffekt: naechster Eintrag (2 Bytes)
sfx_on  = $5d
sfx_wave = $5e
m_tick  = $5f                   ; Musik: Bildzaehler
drum_ptr = $60                  ; Schlagzeug: naechster Eintrag (2 Bytes)
drum_on = $62
bass_cur = $63                  ; aktuelle Bassnote (0 = Pause)
lead_flo = $64                  ; Grundfrequenz der Melodie (fuer das Vibrato)
lead_fhi = $65
lead_age = $66                  ; Bilder seit Notenbeginn
lead_on = $67
m_tmp   = $68
xscr    = $69                   ; Titelbild: Feinverschiebung 0-7
strip_ptr = $6a                 ; Titelbild: naechste Spalte der Landschaft (Zeichen)
stripc_ptr = $6c                ; ... und ihre Farben
strip_col = $6e
e_timer = $70                   ; je Figur: laeuft mit (Frosch-Huepfer, Fisch-Sprung)
riding  = $73                   ; Nummer der Plattform, auf der der Fuchs steht ($ff = keine)
e_dx    = $74                   ; letzte Bewegung einer Figur: 0, 1 oder $ff (-1)
xexp    = $75                   ; Sprites, die doppelt breit gezeigt werden (Plattformen)
ptmp    = $76
gem_cnt = $77
e_type  = $40                   ; je 3 Gegner
e_x     = $43                   ; x in 2-Pixel-Schritten ...
e_sub   = $46                   ; ... plus 0/1 Pixel
e_y     = $49
e_base  = $4c
e_min   = $4f
e_max   = $52
e_dir   = $55                   ; 0 = rechts, 1 = links
e_state = $58                   ; 0 = lebt, sonst Countdown nach Treffer

!source "sprites/sprites.inc"

; ---------------------------------------------------------------- BASIC-Start
* = $0801
        !byte $0b, $08, $0a, $00, $9e, $32, $30, $36, $31, $00, $00, $00   ; 10 SYS2061

; ============================================================================
!zone init
start
        sei
        cld
        ldx #$ff
        txs
        lda #$7f
        sta $dc0d               ; keine Timer-Interrupts
        lda #$ff
        sta $dc02               ; Port A: Ausgang (Tastaturspalten)
        lda #0
        sta $dc03               ; Port B: Eingang

        lda #$36                ; BASIC-ROM ausblenden: $a000-$bfff ist dann RAM
        sta $01

        ; Schrift (64 Zeichen) aus dem ROM in den eigenen Zeichensatz kopieren
        lda $01
        pha
        and #%11111011          ; Zeichen-ROM statt I/O einblenden
        sta $01
        ldx #0
-       lda $d000, x
        sta FONT, x
        lda $d100, x
        sta FONT + $100, x
        inx
        bne -
        pla
        sta $01

        lda #BORDER
        sta $d020
        lda #CHR_BG
        sta $d021
        lda #CHR_MC1
        sta $d022
        lda #CHR_MC2
        sta $d023
        lda #$18                ; Multicolor-Zeichen, 40 Spalten
        sta $d016
        lda #$1e                ; Bildschirm $0400, Zeichensatz $3800
        sta $d018
        lda #SPR_MC1
        sta $d025
        lda #SPR_MC2
        sta $d026
        lda #%10101010          ; ungerade Sprites = Farb-Sprites (Multicolor)
        sta $d01c
        lda #0
        sta $d017
        sta $d01d
        sta $d01b
        ; Ton
        ldx #$18
-       sta $d400, x
        dex
        bpl -
        lda #$0f
        sta $d418
        lda #$08
        sta $d403               ; Stimme 1 (Akkorde/Effekte): Pulsbreite 50 %
        sta $d411               ; Stimme 3 (Bass/Schlagzeug): Pulsbreite 50 %
        lda #$06
        sta $d40c               ; Stimme 2 (Melodie): schnell an, kraeftig halten
        lda #$b8
        sta $d40d
        lda #$00
        sta $d413               ; Bass: sofort voll da
        lda #$e8
        sta $d414
        lda #0
        sta sfx_on
        sta m_tick
        sta drum_on
        sta bass_cur
        sta lead_on
        lda #0
        sta m_pos
        sta m_count
        sta cur_start
        sta frame
        sta auto_pos
        sta auto_cnt
!ifdef TEST_SCREEN {
        lda #TEST_SCREEN        ; nur fuer Testlaeufe: auf anderem Bildschirm starten
        sta cur_start
}

!ifdef TEST_END {
        jmp game_won            ; nur fuer Testlaeufe: gleich die Endseite zeigen
}
!ifdef TEST_SCREEN {
        jmp restart_game
}
title
        ldx #$ff
        txs
        jsr show_title
        lda #0
        sta cur_start

restart_game
        ldx #$ff
        txs
        ; Level in den Arbeitsbereich kopieren
        lda #<level_maps
        sta ptr
        lda #>level_maps
        sta ptr + 1
        lda #<WORK
        sta ptr2
        lda #>WORK
        sta ptr2 + 1
        ldx #LEVEL_PAGES
        ldy #0
-       lda (ptr), y
        sta (ptr2), y
        iny
        bne -
        inc ptr + 1
        inc ptr2 + 1
        dex
        bne -

        lda #3
        sta lives
        lda #0
        sta star_ones
        sta star_tens
        sta frame
        sta input
        jsr goto_level_start
        jsr enter_screen

; ---------------------------------------------------------------- Hauptschleife
main
        jsr wait_frame
        inc frame
        jsr read_input
        jsr player_move
        jsr check_tiles
        jsr update_enemies
        jsr collide_enemies
        jsr update_sprites
        jsr animate
        jmp main

wait_frame
-       lda $d012
        cmp #251
        bne -
-       lda $d012               ; Zeile verlassen, damit sie nicht doppelt zaehlt
        cmp #251
        beq -
        jmp music_tick          ; die Musik laeuft in jedem Bild weiter

; Fuchs an den Startpunkt des aktuellen Levels setzen
goto_level_start
        ldx cur_start
        stx screen_no
        lda start_xlo, x
        sta px_lo
        lda start_xhi, x
        sta px_hi
        lda start_y, x
        sta py

stop_player
        lda #0
        sta vy_lo
        sta vy_hi
        sta py_frac
        sta on_ground
        sta moving
        rts

; ============================================================================
!zone input
!ifdef AUTOPILOT {
; Testlauf ohne Mensch: spielt eine feste Eingabefolge ab
read_input
        lda input
        sta prev_input
        lda auto_cnt
        bne .run
        ldx auto_pos
        lda auto_script, x
        beq .end
        sta auto_cnt
        lda auto_script + 1, x
        sta input
        inx
        inx
        stx auto_pos
.run    dec auto_cnt
        rts
.end    lda #0
        sta input
        rts
auto_script
        !source "test/autopilot.inc"
        !byte 0
} else {
read_input
        lda input
        sta prev_input
        ldx #0
        lda #$ff                ; keine Tastaturspalte aktiv -> Joystick 2 lesbar
        sta $dc00
        lda $dc00
        eor #$ff
        sta tmp
        and #%00000100
        beq +
        ldx #IN_LEFT
+       lda tmp
        and #%00001000
        beq +
        txa
        ora #IN_RIGHT
        tax
+       lda tmp
        and #%00010001          ; Feuer oder hoch
        beq +
        txa
        ora #IN_JUMP
        tax
+       lda #%11111101          ; Spalte 1: W (Bit 1), A (Bit 2)
        sta $dc00
        lda $dc01
        eor #$ff
        sta tmp
        and #%00000100
        beq +
        txa
        ora #IN_LEFT
        tax
+       lda tmp
        and #%00000010
        beq +
        txa
        ora #IN_JUMP
        tax
+       lda #%11111011          ; Spalte 2: D (Bit 2)
        sta $dc00
        lda $dc01
        and #%00000100
        bne +
        txa
        ora #IN_RIGHT
        tax
+       lda #%01111111          ; Spalte 7: Leertaste (Bit 4)
        sta $dc00
        lda $dc01
        and #%00010000
        bne +
        txa
        ora #IN_JUMP
        tax
+       stx input
        rts
}

; ============================================================================
; Kachel an Pixelposition (chk_x, chk_y) -> A = Kacheltyp
; setzt tcol, trow, tidx (tidx = $ff, wenn ausserhalb der Karte)
!zone tile_at
tile_at
        lda chk_y
        sec
        sbc #8                  ; Zeile 0 ist die Statuszeile
        bcc .none
        lsr
        lsr
        lsr
        lsr
        cmp #12
        bcs .none
        sta trow
        lda chk_xhi
        lsr
        lda chk_xlo
        ror
        lsr
        lsr
        lsr
        cmp #20
        bcs .none
        sta tcol
        ldy trow
        clc
        adc mul20, y
        sta tidx
        tay
        lda (mapptr), y
        rts
.none   lda #$ff
        sta tidx
        lda #0
        rts

; Z-Flag geloescht (bne), wenn an (chk_x, chk_y) eine feste Kachel ist; X = Typ
solid_at
        jsr tile_at
        tax
        lda tt_flags, x
        and #FL_HALF
        beq +
        lda chk_y               ; halber Stein: nur die obere Haelfte der Kachel ist fest
        and #8                  ; (Kachelzeilen beginnen bei y = 8, 24, 40 ...)
        beq ++
+       lda tt_flags, x
        and #FL_SOLID
++      rts

; Prueft die senkrechte Kante bei chk_x in drei Hoehen des Fuchses
check_column
        lda py
        clc
        adc #BOX_TOP + 1
        sta chk_y
        jsr solid_at
        bne +
        lda py
        clc
        adc #12
        sta chk_y
        jsr solid_at
        bne +
        lda py
        clc
        adc #BOX_H - 1
        sta chk_y
        jsr solid_at
+       rts

; chk_x = px + A
set_chk_x
        clc
        adc px_lo
        sta chk_xlo
        lda px_hi
        adc #0
        sta chk_xhi
        rts

; ============================================================================
!zone player
player_move
        lda #$ff                ; steht (noch) auf keiner Plattform
        sta riding
        ; ---- Springen
        lda input
        and #IN_JUMP
        beq .released
        lda prev_input
        and #IN_JUMP
        bne .horizontal         ; Taste wird gehalten: kein neuer Sprung
        lda on_ground
        beq .horizontal
        lda #<JUMP_V
        sta vy_lo
        lda #>JUMP_V
        sta vy_hi
        lda #0
        sta on_ground
        ldx #SFX_JUMP
        jsr sfx
        jmp .horizontal
.released
        lda vy_hi               ; Taste losgelassen: Sprung abkuerzen
        bpl .horizontal
        cmp #$fe
        bcs .horizontal
        lda #$fe
        sta vy_hi
        lda #0
        sta vy_lo

.horizontal
        lda #0
        sta moving
        lda input
        and #IN_RIGHT
        beq .noright
        lda #0
        sta facing
        inc moving
        clc
        lda px_lo
        adc #WALK
        sta nx_lo
        lda px_hi
        adc #0
        sta nx_hi
        clc
        lda nx_lo
        adc #BOX_R
        sta chk_xlo
        lda nx_hi
        adc #0
        sta chk_xhi
        jsr check_column
        bne .noright
        lda nx_lo
        sta px_lo
        lda nx_hi
        sta px_hi
        beq .noright            ; x < 256: nicht am rechten Rand
        lda px_lo
        cmp #<300
        bcc .noright
        ldx screen_no           ; rechter Rand: naechster Bildschirm
        lda scr_last, x
        bne .clamp              ; das Level endet hier
        inx
        stx screen_no
        lda #2
        sta px_lo
        lda #0
        sta px_hi
        jsr enter_screen
        jmp .noright
.clamp  lda #<298
        sta px_lo
.noright
        lda input
        and #IN_LEFT
        beq .noleft
        lda #1
        sta facing
        inc moving
        lda px_hi
        bne .canleft
        lda px_lo
        cmp #WALK
        bcs .canleft
        ldx screen_no           ; linker Rand: vorheriger Bildschirm
        beq .noleft
        lda scr_last - 1, x     ; nicht zurueck ins vorige Level
        bne .noleft
        dec screen_no
        lda #<298
        sta px_lo
        lda #>298
        sta px_hi
        jsr enter_screen
        jmp .noleft
.canleft
        sec
        lda px_lo
        sbc #WALK
        sta nx_lo
        lda px_hi
        sbc #0
        sta nx_hi
        clc
        lda nx_lo
        adc #BOX_L
        sta chk_xlo
        lda nx_hi
        adc #0
        sta chk_xhi
        jsr check_column
        bne .noleft
        lda nx_lo
        sta px_lo
        lda nx_hi
        sta px_hi
.noleft

        ; ---- Schwerkraft
        clc
        lda vy_lo
        adc #<GRAVITY
        sta vy_lo
        lda vy_hi
        adc #>GRAVITY
        sta vy_hi
        bmi .apply
        cmp #MAX_FALL
        bcc .apply
        lda #MAX_FALL
        sta vy_hi
        lda #0
        sta vy_lo
.apply  clc
        lda py_frac
        adc vy_lo
        sta py_frac
        lda py
        adc vy_hi
        sta ny
        lda vy_hi
        bmi .up

        ; ---- abwaerts: Boden unter den Fuessen?
        lda ny
        clc
        adc #BOX_H
        sta chk_y
        lda #FEET_L
        jsr set_chk_x
        jsr solid_at
        bne .land
        lda #FEET_R
        jsr set_chk_x
        jsr solid_at
        bne .land
        jsr plat_land           ; keine Kachel - aber vielleicht eine bewegliche Plattform?
        bne +
        lda #0
        sta on_ground
        lda ny
        sta py
+       rts
.land   lda chk_y               ; auf die Oberkante der Kachel setzen
        sec
        sbc #8
        and #$f0
        clc
        adc #8 - BOX_H + 256
        sta py
        lda #0
        sta vy_lo
        sta vy_hi
        sta py_frac
        lda #1
        sta on_ground
        rts

        ; ---- aufwaerts: Kopf stoesst an?
.up     lda #0
        sta on_ground
        lda ny
        cmp #240                ; oben aus dem Bild
        bcc +
        lda #0
        sta py
        sta vy_lo
        sta vy_hi
        rts
+       clc
        adc #BOX_TOP
        sta chk_y
        lda #12                 ; Mitte zuerst (trifft den Block ueber dem Kopf)
        jsr set_chk_x
        jsr solid_at
        bne .bump
        lda #FEET_L
        jsr set_chk_x
        jsr solid_at
        bne .bump
        lda #FEET_R
        jsr set_chk_x
        jsr solid_at
        bne .bump
        lda ny
        sta py
        rts
.bump   lda #0
        sta vy_lo
        sta vy_hi
        cpx #TT_BONUS
        beq .bonus
        rts
.bonus  ldy tidx                ; Bonusblock: wird leer und gibt einen Stern
        lda #TT_BONUS_USED
        sta (mapptr), y
        jsr draw_tile
        ldx #SFX_BONUS
        jsr sfx
        jmp add_star

; ============================================================================
; Sterne einsammeln, Ziel, Wasser, Absturz
!zone check_tiles
check_tiles
        lda #12
        jsr set_chk_x
        lda py
        clc
        adc #12
        sta chk_y
        jsr tile_at
        tax
        lda tt_flags, x
        sta flags_tmp
        and #FL_STAR
        beq +
        ldy tidx
        lda #TT_EMPTY
        sta (mapptr), y
        jsr draw_tile
        lda flags_tmp
        and #FL_GEM
        beq .one
        ldx #SFX_BONUS          ; Juwel: zaehlt fuenf Sterne
        jsr sfx
        lda #5
        sta gem_cnt
-       jsr add_star
        dec gem_cnt
        bne -
        beq +
.one    ldx #SFX_STAR
        jsr sfx
        jsr add_star        ; erst der Stern-, dann (falls faellig) das Extra-Leben-Signal
+       lda flags_tmp
        and #FL_GOAL
        beq +
        jmp win
+       lda py
        clc
        adc #BOX_H - 1
        sta chk_y
        jsr tile_at
        tax
        lda tt_flags, x
        and #FL_DEADLY
        beq +
        jmp player_die
+       lda py
        cmp #190                ; unten aus dem Bild gefallen
        bcc +
        jmp player_die
+       rts

add_star
        inc star_ones
        lda star_ones
        cmp #10
        bcc .show
        lda #0
        sta star_ones
        inc star_tens
        lda star_tens
        cmp #10
        bcc .extra          ; 10, 20, 30 ... Sterne: gab es gerade ein Extra-Leben?
        lda #9
        sta star_tens
        sta star_ones       ; bei 99 Sternen bleibt es
.show   jmp draw_status
; je 10 Sterne ein Extra-Leben, hoechstens 9 (die Statuszeile zeigt eine Ziffer)
.extra  lda lives
        cmp #9
        bcs .show
        inc lives
        ldx #SFX_EXTRA
        jsr sfx             ; klingt auf der Akkordstimme, die Musik pausiert dort
        jmp .show

; ============================================================================
!zone enemies
; Figurentypen (wie in levels/levels.py)
T_SLIME = 1                     ; laeuft langsam, man kann draufspringen
T_SPIKY = 2                     ; laeuft langsam, tut immer weh
T_BAT = 3                       ; fliegt hin und her, man kann draufspringen
T_BEETLE = 4                    ; laeuft schnell, man kann draufspringen
T_FROG = 5                      ; huepft hin und her, man kann draufspringen
T_FISH = 6                      ; springt aus dem Wasser, tut immer weh
T_GHOST = 7                     ; schwebt auf und ab, tut immer weh
T_PLATFORM = 8                  ; bewegliches Brett zum Mitfahren
FROG_AIR = 28                   ; Bilder in der Luft (von 64 pro Huepf-Runde)
FISH_AIR = 48                   ; Bilder ueber Wasser (von 128 pro Runde)

update_enemies
        ldx #2
.loop   lda e_type, x
        bne +
        jmp .next
+       lda e_state, x
        beq .alive
        dec e_state, x          ; getroffen: kurz liegen/fallen, dann weg
        bne +
        lda #0
        sta e_type, x
+       lda e_type, x
        cmp #T_BAT
        bne +
        lda e_y, x
        clc
        adc #3
        sta e_y, x
+       jmp .next
.alive  inc e_timer, x
        ldy e_type, x
        lda behave_lo - 1, y
        sta ptr
        lda behave_hi - 1, y
        sta ptr + 1
        jmp (ptr)

.slow   lda frame               ; Schleim, Stachler: jedes zweite Bild 1 Pixel
        and #1
        beq .fast
        jmp .next
.fast   jsr walk                ; Kaefer: jedes Bild 1 Pixel
        jmp .next

.bat    jsr walk
        lda frame               ; schwingt dabei auf und ab
        lsr
        lsr
        and #15
        tay
        lda sine, y
        clc
        adc e_base, x
        sta e_y, x
        jmp .next

.frog   lda e_timer, x          ; huepft in Runden von 64 Bildern
        and #63
        cmp #FROG_AIR
        bcs +
        tay
        lda e_base, x
        sec
        sbc hop_tab, y
        sta e_y, x
        jsr walk                ; bewegt sich nur in der Luft
        jmp .next
+       lda e_base, x
        sta e_y, x
        jmp .next

.fish   lda e_timer, x          ; springt in Runden von 128 Bildern
        and #127
        cmp #FISH_AIR
        bcs .next               ; dazwischen unter Wasser (unsichtbar)
        tay
        lda e_base, x
        sec
        sbc fish_tab, y
        sta e_y, x
        jmp .next

.ghost  lda frame               ; schwebt 32 Pixel auf und ab
        lsr
        and #63
        cmp #32
        bcc +
        eor #63
+       clc
        adc e_base, x
        sta e_y, x
        jmp .next

.plat   jsr walk
        cpx riding              ; steht der Fuchs drauf? dann faehrt er mit
        bne .next
        lda e_dx
        beq .next
        bmi +
        inc px_lo
        bne .next
        inc px_hi
        bne .next
+       lda px_lo
        bne +
        lda px_hi
        beq .next               ; schon am linken Bildrand
        dec px_hi
+       dec px_lo

.next   dex
        bmi +
        jmp .loop
+       rts

behave_lo !byte <.slow, <.slow, <.bat, <.fast, <.frog, <.fish, <.ghost, <.plat
behave_hi !byte >.slow, >.slow, >.bat, >.fast, >.frog, >.fish, >.ghost, >.plat

; Figur X einen Pixel in ihrer Richtung bewegen, an den Grenzen umkehren.
; e_dx merkt sich die Bewegung (fuer das Mitfahren auf Plattformen).
walk    lda e_dir, x
        bne .wleft
        lda #1
        sta e_dx
        lda e_sub, x
        eor #1
        sta e_sub, x
        bne +
        inc e_x, x
+       lda e_x, x
        cmp e_max, x
        bcc +
        lda #1
        sta e_dir, x
+       rts
.wleft  lda #$ff
        sta e_dx
        lda e_sub, x
        eor #1
        sta e_sub, x
        beq +
        dec e_x, x
+       lda e_min, x
        cmp e_x, x
        bcc +
        lda #0
        sta e_dir, x
+       rts

; Ist Figur X gerade ein abgetauchter Fisch? Dann Z-Flag geloescht (bne).
hidden  lda e_type, x
        cmp #T_FISH
        bne +
        lda e_timer, x
        and #127
        cmp #FISH_AIR
        bcc +
        lda #1
        rts
+       lda #0
        rts

collide_enemies
        lda px_hi               ; Fuchs-x in 2-Pixel-Schritten
        lsr
        lda px_lo
        ror
        sta phalf
        ldx #2
.cloop  lda e_type, x
        beq .cnext
        cmp #T_PLATFORM
        beq .cnext
        lda e_state, x
        bne .cnext
        jsr hidden
        bne .cnext
        sec
        lda e_x, x
        sbc phalf
        bcs +
        eor #$ff
        adc #1
+       cmp #7                  ; waagerecht naeher als 14 Pixel?
        bcs .cnext
        sec
        lda e_y, x
        sbc py
        bcs +
        eor #$ff
        adc #1
+       cmp #15
        bcs .cnext
        ; Beruehrung: von oben draufgesprungen?
        ldy e_type, x
        lda stompable, y
        beq .hurt
        lda on_ground
        bne .hurt
        lda vy_hi
        bmi .hurt
        lda py                  ; fallend und hoeher als der Gegner = draufgesprungen
        clc
        adc #2
        cmp e_y, x
        bcs .hurt
        lda #20
        sta e_state, x
        lda #<BOUNCE_V
        sta vy_lo
        lda #>BOUNCE_V
        sta vy_hi
        ldx #SFX_STOMP
        jmp sfx
.hurt   jmp player_die
.cnext  dex
        bpl .cloop
        rts

; Landet der fallende Fuchs (neue Hoehe ny) auf einer Plattform?
; Wenn ja: Fuchs draufsetzen, riding merken, Z-Flag geloescht (bne).
plat_land
        lda px_hi
        lsr
        lda px_lo
        ror
        sta phalf
        ldx #2
.pl     lda e_type, x
        cmp #T_PLATFORM
        bne .pn
        lda e_y, x
        clc
        adc #PLAT_SURF
        sta ptmp                ; Oberkante des Bretts
        lda ny
        clc
        adc #BOX_H
        sec
        sbc ptmp
        cmp #8                  ; Fuesse hoechstens 7 Pixel unter der Oberkante
        bcs .pn
        lda phalf               ; waagerecht: Fuesse ueber dem 48 Pixel breiten Brett?
        clc
        adc #9
        cmp e_x, x
        bcc .pn
        beq .pn
        lda e_x, x
        clc
        adc #21
        cmp phalf
        bcc .pn
        lda ptmp
        sec
        sbc #BOX_H
        sta py
        lda #0
        sta vy_lo
        sta vy_hi
        sta py_frac
        lda #1
        sta on_ground
        stx riding
        rts                     ; A = 1
.pn     dex
        bpl .pl
        lda #0
        rts

; A = Sprite-Block (Kontur) fuer Figur X
enemy_block
        lda frame               ; normale Animation: zwei Phasen im Wechsel
        lsr
        lsr
        lsr
        and #1
        sta tmp
        ldy e_type, x
        cpy #T_SLIME
        bne +
        lda e_state, x          ; getroffener Schleim bleibt platt
        beq .eb
        lda #1
        sta tmp
        bne .eb
+       cpy #T_FROG
        bne +
        lda #0                  ; Frosch: sitzend oder im Sprung
        sta tmp
        lda e_timer, x
        and #63
        cmp #FROG_AIR
        bcs .eb
        inc tmp
        bne .eb
+       cpy #T_FISH
        bne .eb
        lda #0                  ; Fisch: Kopf oben beim Steigen, unten beim Fallen
        sta tmp
        lda e_timer, x
        and #127
        cmp #FISH_AIR / 2
        bcc .eb
        inc tmp
.eb     lda e_dir, x
        asl
        ora tmp
        clc
        adc eb_off, y
        tay
        lda eb_frames, y
        rts

; je Typ vier Bloecke: rechts Phase 1/2, links Phase 1/2
eb_off  !byte 0, 0, 4, 8, 12, 16, 20, 24, 28
eb_frames
        !byte SPR_SLIME_1, SPR_SLIME_2, SPR_SLIME_1, SPR_SLIME_2
        !byte SPR_SPIKY_1_R, SPR_SPIKY_2_R, SPR_SPIKY_1_L, SPR_SPIKY_2_L
        !byte SPR_BAT_1, SPR_BAT_2, SPR_BAT_1, SPR_BAT_2
        !byte SPR_BEETLE_1_R, SPR_BEETLE_2_R, SPR_BEETLE_1_L, SPR_BEETLE_2_L
        !byte SPR_FROG_SIT_R, SPR_FROG_JUMP_R, SPR_FROG_SIT_L, SPR_FROG_JUMP_L
        !byte SPR_FISH_UP, SPR_FISH_DOWN, SPR_FISH_UP, SPR_FISH_DOWN
        !byte SPR_GHOST_1, SPR_GHOST_2, SPR_GHOST_1, SPR_GHOST_2
        !byte SPR_PLATFORM, SPR_PLATFORM, SPR_PLATFORM, SPR_PLATFORM
enemy_colours   !byte 0, COL_SLIME, COL_SPIKY, COL_BAT, COL_BEETLE, COL_FROG, COL_FISH, COL_GHOST, COL_PLATFORM
stompable       !byte 0, 1, 0, 1, 1, 1, 0, 0, 0
hop_tab         ; Hoehe des Frosches waehrend eines Huepfers
        !byte 0, 3, 7, 9, 12, 14, 17, 18, 20, 21, 22, 23, 24, 24, 24, 24
        !byte 23, 22, 21, 20, 18, 17, 14, 12, 9, 7, 3, 0
fish_tab        ; Hoehe des Fisches waehrend eines Sprungs
        !byte 0, 5, 9, 13, 17, 21, 25, 28, 32, 35, 38, 40, 43, 45, 47, 49
        !byte 50, 52, 53, 54, 55, 55, 56, 56, 56, 56, 55, 55, 54, 53, 52, 50
        !byte 49, 47, 45, 43, 40, 38, 35, 32, 28, 25, 21, 17, 13, 9, 5, 0

; ============================================================================
!zone sprites
update_sprites
        ; ---- Fuchs: Sprite 0 = Kontur, Sprite 1 = Farben
        ldy #3                  ; Sprung
        lda on_ground
        beq .have
        ldy #2                  ; steht
        lda moving
        beq .have
        lda frame               ; laeuft: zwei Phasen im Wechsel
        lsr
        lsr
        lsr
        and #1
        tay
.have   lda facing
        beq +
        tya
        clc
        adc #4
        tay
+       lda fox_frames, y
        clc
        adc #$80
        sta SCREEN + $3f8
        adc #1
        sta SCREEN + $3f9
        lda #SPR_OUTLINE
        sta $d027
        lda #COL_FOX
        sta $d028
        lda #%00000011
        sta enable
        lda #0
        sta msb
        clc
        lda px_lo
        adc #24
        sta $d000
        sta $d002
        lda px_hi
        adc #0
        beq +
        lda #%00000011
        sta msb
+       lda py
        clc
        adc #50
        sta $d001
        sta $d003

        ; ---- Figuren: Sprites 2/3, 4/5, 6/7
        lda #0
        sta xexp
        ldx #2
.loop   lda e_type, x
        beq .next
        jsr hidden              ; abgetauchter Fisch: nicht zeigen
        bne .next
        txa
        asl
        tay                     ; Y = 2 * Gegner
        jsr .block
        clc
        adc #$80
        sta SCREEN + $3fa, y
        adc #1
        sta SCREEN + $3fb, y
        lda #SPR_OUTLINE
        sta $d029, y
        sty save_y
        ldy e_type, x
        lda enemy_colours, y
        ldy save_y
        sta $d02a, y
        tya
        asl
        tay                     ; Y = 4 * Gegner
        lda #0
        sta xhi
        lda e_x, x
        asl
        rol xhi
        ora e_sub, x
        clc
        adc #24
        bcc +
        inc xhi
+       sta $d004, y
        sta $d006, y
        lda e_y, x
        clc
        adc #50
        sta $d005, y
        sta $d007, y
        lda pair_mask, x
        ora enable
        sta enable
        lda e_type, x
        cmp #T_PLATFORM         ; Plattformen werden doppelt breit gezeigt
        bne +
        lda pair_mask, x
        ora xexp
        sta xexp
+       lda xhi
        beq .next
        lda pair_mask, x
        ora msb
        sta msb
.next   dex
        bpl .loop
        lda msb
        sta $d010
        lda xexp
        sta $d01d
        lda enable
        sta $d015
        rts
.block  sty save_y              ; enemy_block benutzt Y
        jsr enemy_block
        ldy save_y
        rts

; ============================================================================
; Sterne drehen sich, Wasser bewegt sich: Zeichendaten austauschen
!zone animate
animate
        lda frame
        and #7
        bne .water
        lda frame
        and #%00011000          ; Phase 0-3 ...
        asl
        asl                     ; ... mal 32
        tax
        ldy #0
-       lda anim_star, x
        sta CHARSET + ANIM_STAR_CHAR * 8, y
        inx
        iny
        cpy #32
        bne -
.water  lda frame
        and #15
        cmp #4
        bne .done
        lda frame
        and #%00010000
        asl                     ; Phase 0-1 mal 32
        tax
        ldy #0
-       lda anim_water_top, x
        sta CHARSET + ANIM_WATER_TOP_CHAR * 8, y
        inx
        iny
        cpy #32
        bne -
.done   lda frame               ; Juwelen funkeln
        and #15
        cmp #8
        bne +
        lda frame
        and #%00010000
        asl
        tax
        ldy #0
-       lda anim_gem, x
        sta CHARSET + ANIM_GEM_CHAR * 8, y
        inx
        iny
        cpy #32
        bne -
+       rts

; ============================================================================
!zone screen
; Baut den Bildschirm screen_no auf und setzt die Gegner
enter_screen
        lda #$0b                ; Bild aus, solange gezeichnet wird
        sta $d011
        lda #0
        sta $d015
        ldx screen_no
        lda map_lo, x
        sta mapptr
        lda map_hi, x
        sta mapptr + 1
        lda scr_sky, x          ; Himmel und Schriftfarbe des Levels
        sta $d021
        lda scr_text, x
        sta text_col
        jsr clear_screen

        ; ---- Dekoration (liegt hinter den Kacheln)
        ldx screen_no
        lda deco_lo, x
        sta lptr
        lda deco_hi, x
        sta lptr + 1
        ldy #0
.deco   lda (lptr), y
        bmi .map
        tax
        iny
        lda (lptr), y
        sta dcol
        iny
        lda (lptr), y
        sta drow
        iny
        sty save_y
        jsr draw_deco
        ldy save_y
        jmp .deco

        ; ---- Karte
.map    lda #0
        sta trow
        sta map_run
.row    lda #0
        sta tcol
.col    ldy map_run
        lda (mapptr), y
        beq +
        jsr draw_tile
+       inc map_run
        inc tcol
        lda tcol
        cmp #20
        bne .col
        inc trow
        lda trow
        cmp #12
        bne .row

        ; ---- Gegner
        ldx screen_no
        lda enemy_lo, x
        sta lptr
        lda enemy_hi, x
        sta lptr + 1
        ldy #0
        ldx #0
.enemy  lda (lptr), y
        sta e_type, x
        iny
        lda (lptr), y
        sta e_x, x
        iny
        lda (lptr), y
        sta e_y, x
        sta e_base, x
        iny
        lda (lptr), y
        sta e_min, x
        iny
        lda (lptr), y
        sta e_max, x
        iny
        lda #0
        sta e_sub, x
        sta e_dir, x
        sta e_state, x
        lda stagger, x          ; Fische springen nicht alle gleichzeitig
        sta e_timer, x
        inx
        cpx #3
        bne .enemy

        lda px_lo               ; hier geht es nach einem Fehler weiter
        sta entry_xlo
        lda px_hi
        sta entry_xhi
        lda py
        sta entry_y
        jsr draw_status
        jsr update_sprites
        lda #$1b
        sta $d011
        rts

; Kachel A an Kachelposition (tcol, trow) zeichnen
draw_tile
        tax
        lda trow
        asl
        tay
        iny                     ; Zeichenzeile = 1 + 2 * trow
        lda tcol
        asl
        clc
        adc row_lo, y
        sta scr
        sta colp
        lda row_hi, y
        adc #0
        sta scr + 1
        clc
        adc #>(COLRAM - SCREEN)
        sta colp + 1
        ldy #0
        lda tt_char0, x
        sta (scr), y
        lda tt_col0, x
        sta (colp), y
        iny
        lda tt_char1, x
        sta (scr), y
        lda tt_col1, x
        sta (colp), y
        ldy #40
        lda tt_char2, x
        sta (scr), y
        lda tt_col2, x
        sta (colp), y
        iny
        lda tt_char3, x
        sta (scr), y
        lda tt_col3, x
        sta (colp), y
        rts

; Dekoration X an Zeichenposition (dcol, drow) zeichnen, leere Zeichen auslassen
draw_deco
        lda deco_chr_lo, x
        sta ptr
        lda deco_chr_hi, x
        sta ptr + 1
        lda deco_col_lo, x
        sta ptr2
        lda deco_col_hi, x
        sta ptr2 + 1
        lda deco_w, x
        sta dw
        lda deco_h, x
        sta dh
.drow   ldy drow
        lda row_lo, y
        clc
        adc dcol
        sta scr
        sta colp
        lda row_hi, y
        adc #0
        sta scr + 1
        clc
        adc #>(COLRAM - SCREEN)
        sta colp + 1
        ldy dw
        dey
.dchar  lda (ptr), y
        beq +
        sta (scr), y
        lda (ptr2), y
        sta (colp), y
+       dey
        bpl .dchar
        lda ptr
        clc
        adc dw
        sta ptr
        bcc +
        inc ptr + 1
+       lda ptr2
        clc
        adc dw
        sta ptr2
        bcc +
        inc ptr2 + 1
+       inc drow
        dec dh
        bne .drow
        rts

; ============================================================================
!zone text
; Statuszeile: Sterne und Leben
draw_status
        jsr clear_top
        lda #<txt_stars
        ldy #>txt_stars
        ldx #1
        jsr print
        lda star_tens
        ora #$f0                ; Ziffer: $30 + $c0
        sta SCREEN + 8
        lda star_ones
        ora #$f0
        sta SCREEN + 9
        lda #<txt_level
        ldy #>txt_level
        ldx #15
        jsr print
        ldy screen_no           ; Anzeige "LEVEL 3/2": Level / Bildschirm im Level
        ldx #21
        lda scr_level, y
        cmp #10
        bcc +
        sbc #10
        pha
        lda #$f1                ; Zehnerstelle "1"
        sta SCREEN, x
        inx
        pla
+       ora #$f0
        sta SCREEN, x
        lda #$ef                ; "/"
        sta SCREEN + 1, x
        lda scr_sub, y
        ora #$f0
        sta SCREEN + 2, x
        lda #<txt_lives
        ldy #>txt_lives
        ldx #31
        jsr print
        lda lives
        ora #$f0
        sta SCREEN + 37
        rts

clear_top
        ldx #39
-       lda #0
        sta SCREEN, x
        lda text_col            ; Farbe 0-7 = hochaufgeloeste Schrift
        sta COLRAM, x
        dex
        bpl -
        rts

; Text (A/Y = Adresse, endet mit $ff) in Zeile 0 ab Spalte X ausgeben
print
        sta ptr
        sty ptr + 1
        ldy #0
-       lda (ptr), y
        bmi +
        ora #$c0
        sta SCREEN, x
        inx
        iny
        bne -
+       rts

; Meldung zeigen und auf Sprungtaste warten
message
        pha
        tya
        pha
        jsr clear_top
        pla
        tay
        pla
        ldx #2
        jsr print
-       jsr wait_frame          ; erst loslassen ...
        jsr read_input
        lda input
        and #IN_JUMP
        bne -
-       jsr wait_frame          ; ... dann druecken
        jsr read_input
        lda input
        and #IN_JUMP
        beq -
        rts

txt_stars !scr "sterne"
        !byte $ff
txt_lives !scr "leben"
        !byte $ff
txt_over  !scr "game over - sprungtaste druecken"
        !byte $ff
txt_level !scr "level"
        !byte $ff
txt_next  !scr "level geschafft! - sprungtaste"
        !byte $ff

; ============================================================================
!zone events
player_die
        ldx #SFX_DIE
        jsr sfx
        lda #40
        sta die_cnt
-       jsr wait_frame
        lda die_cnt
        sta $d020
        dec die_cnt
        bne -
        lda #BORDER
        sta $d020
        dec lives
        bne .again
        jsr draw_status
        lda #<txt_over
        ldy #>txt_over
        jsr message
        jmp title               ; alle Leben weg: zurueck zur Startseite
.again  lda entry_xlo
        sta px_lo
        lda entry_xhi
        sta px_hi
        lda entry_y
        sta py
        jsr stop_player
        jmp enter_screen

win
        ldx #SFX_WIN
        jsr sfx
        ldx screen_no
        inx
        cpx #NUM_SCREENS
        bcc .next
        jmp game_won            ; letztes Level geschafft
.next   stx cur_start           ; naechstes Level, Sterne und Leben bleiben
        lda #<txt_next
        ldy #>txt_next
        jsr message
        ldx #$ff
        txs
        jsr goto_level_start
        jsr enter_screen
        jmp main

; ---------------------------------------------------------------- Soundeffekte
; Jeder Effekt ist eine Liste "Wellenform, Tonhoehe" - ein Eintrag pro Bild,
; Ende mit 0. Gespielt wird auf Stimme 1 mit voller Lautstaerke; solange ein
; Effekt laeuft, pausieren dort die Akkorde der Musik.
; Wellenformen: $41 Rechteck, $21 Saegezahn, $81 Rauschen
SFX_JUMP = 0
SFX_STAR = 1
SFX_BONUS = 2
SFX_STOMP = 3
SFX_DIE = 4
SFX_WIN = 5
SFX_EXTRA = 6                   ; Extra-Leben fuer je 10 Sterne

; Effekt X starten (ersetzt einen laufenden)
sfx
        lda sfx_tab_lo, x
        sta sfx_ptr
        lda sfx_tab_hi, x
        sta sfx_ptr + 1
        lda #1
        sta sfx_on
        lda #0                  ; Stimme 1 gehoert jetzt dem Effekt (sonst: Akkorde)
        sta $d404
        sta $d405               ; sofort volle Lautstaerke ...
        lda #$f8
        sta $d406               ; ... und kurz ausklingen
        rts

; einmal pro Bild: naechsten Eintrag des laufenden Effekts spielen
sfx_tick
        lda sfx_on
        beq ++
        ldy #0
        lda (sfx_ptr), y
        bne +
        sta sfx_on              ; Ende: Ton ausklingen lassen
        lda sfx_wave
        and #$fe
        sta $d404
        rts
+       sta sfx_wave
        iny
        lda (sfx_ptr), y
        sta $d401
        lda sfx_wave
        sta $d404
        clc
        lda sfx_ptr
        adc #2
        sta sfx_ptr
        bcc ++
        inc sfx_ptr + 1
++      rts

sfx_tab_lo !byte <sfx_jump, <sfx_star, <sfx_bonus, <sfx_stomp, <sfx_die, <sfx_win, <sfx_extra
sfx_tab_hi !byte >sfx_jump, >sfx_star, >sfx_bonus, >sfx_stomp, >sfx_die, >sfx_win, >sfx_extra

sfx_jump        ; schneller Aufwaerts-Bogen
        !byte $41, $0c, $41, $10, $41, $14, $41, $19, $41, $1f, $41, $26, $41, $2e, $41, $37, $41, $41, 0
sfx_star        ; heller Dreiklang
        !byte $41, $54, $41, $54, $41, $70, $41, $70, $41, $a8, $41, $a8, $41, $a8, $41, $a8, $41, $a8, 0
sfx_bonus       ; Tonleiter aufwaerts
        !byte $21, $2a, $21, $2a, $21, $35, $21, $35, $21, $3f, $21, $3f, $21, $54, $21, $54
        !byte $21, $6a, $21, $6a, $21, $7e, $21, $7e, $21, $7e, $21, $7e, 0
sfx_stomp       ; Knall, dann fallender Ton
        !byte $81, $50, $81, $30, $41, $1c, $41, $16, $41, $11, $41, $0d, $41, $09, $41, $06, 0
sfx_die         ; Knall, langer Abwaertslauf, Grollen
        !byte $81, $60, $81, $40
        !byte $21, $38, $21, $34, $21, $30, $21, $2c, $21, $28, $21, $24, $21, $20, $21, $1d
        !byte $21, $1a, $21, $17, $21, $14, $21, $12, $21, $10, $21, $0e, $21, $0c, $21, $0a
        !byte $21, $09, $21, $08, $21, $07, $21, $06
        !byte $81, $10, $81, $0c, $81, $08, $81, $05, 0
sfx_win         ; Fanfare
        !byte $41, $22, $41, $22, $41, $22, $41, $22, $41, $2b, $41, $2b, $41, $2b, $41, $2b
        !byte $41, $34, $41, $34, $41, $34, $41, $34, $41, $45, $41, $45, $41, $45, $41, $45
        !byte $41, $34, $41, $34, $41, $34
        !byte $41, $45, $41, $45, $41, $45, $41, $45, $41, $45, $41, $45, $41, $45, $41, $45, $41, $45, $41, $45, 0
sfx_extra       ; Extra-Leben: Rausch-Anschlag, dann zitternd aufsteigender Jubel
        !byte $81, $90, $81, $70
        !byte $21, $14, $21, $20, $21, $18, $21, $2a, $21, $22, $21, $38
        !byte $21, $2c, $21, $48, $21, $36, $21, $60, $21, $48, $21, $80, 0

; ============================================================================
; Startseite und Endseite
!zone pages
G_F = 0
G_U = 1
G_C = 2
G_H = 3
G_S = 4
G_L = 5
G_A = 6
G_G = 7
G_E = 8
G_T = 9

STRIP_TOP = 13                  ; die Landschaft belegt die Bildschirmzeilen 13-24
SPLIT_LINE = 50 + STRIP_TOP * 8 - 1

; Startseite: oben steht der Titel fest, unten zieht eine Landschaft durchs Bild.
; Dafuer wird das Bild in jeder Runde an SPLIT_LINE geteilt: darueber normale
; Darstellung, darunter um xscr Pixel verschoben (38-Spalten-Modus verdeckt den Rand).
show_title
        jsr page_begin
        lda #<big_title
        ldy #>big_title
        jsr big_text
        lda #<txt_t1
        ldy #>txt_t1
        jsr text_out
        lda #<txt_t2
        ldy #>txt_t2
        jsr text_out
        lda #CHR_BG             ; Rahmen in Himmelsfarbe, dann faellt der schmalere
        sta $d020               ; Bildausschnitt der Landschaft nicht auf
        jsr strip_reset         ; Landschaft: die ersten 40 Spalten einschieben
        ldx #40
-       jsr shift_strip
        dex
        bne -
        lda #7
        sta xscr
        lda #148                ; der Fuchs laeuft auf der Stelle
        sta px_lo
        lda #1
        sta on_ground
        sta moving
        jsr page_show
.tloop  jsr wait_frame
        lda #$18                ; oberer Teil: unverschoben, 40 Spalten
        sta $d016
        dec xscr                ; ein Pixel weiter; nach 8 Pixeln alles ein Zeichen ruecken
        bpl +
        lda #7
        sta xscr
        jsr shift_strip
+       inc frame
        jsr read_input
        jsr update_sprites
        jsr animate
        lda frame               ; "Sprungtaste druecken" blinkt
        and #%00100000
        beq +
        lda #<txt_press
        ldy #>txt_press
        bne ++
+       lda #<txt_blank
        ldy #>txt_blank
++      jsr text_out
-       lda $d012               ; auf die Teilungszeile warten
        cmp #SPLIT_LINE
        bne -
        lda xscr                ; unterer Teil: verschoben, 38 Spalten
        ora #$10
        sta $d016
        jsr jump_pressed
        beq .tloop
        lda #$18
        sta $d016
        lda #BORDER
        sta $d020
        rts

strip_reset
        lda #<strip_chars
        sta strip_ptr
        lda #>strip_chars
        sta strip_ptr + 1
        lda #<strip_colours
        sta stripc_ptr
        lda #>strip_colours
        sta stripc_ptr + 1
        lda #0
        sta strip_col
        rts

; Spiel gewonnen: Endseite zeigen, danach zurueck zur Startseite
game_won
        ldx #$ff
        txs
        jsr page_begin
        lda #<big_end
        ldy #>big_end
        jsr big_text
        lda #<txt_e1
        ldy #>txt_e1
        jsr text_out
        lda #<txt_e2
        ldy #>txt_e2
        jsr text_out
        lda star_tens           ; gesammelte Sterne hinter den Text setzen
        ora #$f0
        sta SCREEN + 14 * 40 + 28
        lda star_ones
        ora #$f0
        sta SCREEN + 14 * 40 + 29
        lda #1
        sta COLRAM + 14 * 40 + 28
        sta COLRAM + 14 * 40 + 29
        lda #<txt_e3
        ldy #>txt_e3
        jsr text_out
        ldx #3                  ; eine Reihe Sterne ...
        stx tcol
-       ldx #1
        stx trow
        lda #TT_STAR
        jsr draw_tile
        inc tcol
        inc tcol
        lda tcol
        cmp #17
        bcc -
        lda #1                  ; ... und die Zielfahne
        sta tcol
        lda #8
        sta trow
        lda #TT_FLAG_TOP
        jsr draw_tile
        inc trow
        lda #TT_FLAG_POLE
        jsr draw_tile
        lda #<270               ; der Fuchs steht rechts neben dem Text
        sta px_lo
        lda #>270
        sta px_hi
        jsr page_show
.eloop  jsr page_frame
        lda frame               ; der Fuchs huepft vor Freude
        lsr
        and #15
        tax
        lda #147
        sec
        sbc hop, x
        sta py
        ldy #0                  ; in der Luft: Sprungbild
        lda hop, x
        bne +
        iny
+       sty on_ground
        jsr jump_pressed
        beq .eloop
        jmp title

; Gemeinsamer Aufbau: Bild aus, Tageshimmel, leerer Bildschirm, Boden unten
page_begin
        lda #$0b
        sta $d011
        lda #0
        sta $d015
        sta e_type
        sta e_type + 1
        sta e_type + 2
        sta e_sub
        sta e_dir
        sta e_state
        sta px_hi
        sta facing
        sta moving
        sta input
        sta prev_input
        lda #CHR_BG
        sta $d021
        lda #1
        sta text_col
        lda #147
        sta py
        jsr clear_screen
        lda #0
        sta tcol
-       lda #10
        sta trow
        lda #TT_GROUND_TOP
        jsr draw_tile
        inc trow
        lda #TT_GROUND_FILL
        jsr draw_tile
        inc tcol
        lda tcol
        cmp #20
        bne -
        rts

page_show
        jsr update_sprites
        lda #$1b
        sta $d011
        rts

; Ein Bild weiter: warten (Musik laeuft), Eingabe lesen, Sprites und Animation
page_frame
        jsr wait_frame
        inc frame
        jsr read_input
        jsr update_sprites
        jmp animate

; Z-Flag geloescht (bne), wenn die Sprungtaste gerade neu gedrueckt wurde
jump_pressed
        lda prev_input
        and #IN_JUMP
        bne +
        lda input
        and #IN_JUMP
        rts
+       lda #0
        rts

clear_screen
        ldx #0
        lda #0
-       sta SCREEN, x
        sta SCREEN + $100, x
        sta SCREEN + $200, x
        sta SCREEN + $2e8, x
        inx
        bne -
        rts

; Text ausgeben. A/Y = Adresse von: Zeile, Spalte, Text, $ff
text_out
        sta ptr
        sty ptr + 1
        ldy #0
        lda (ptr), y
        tax
        iny
        lda (ptr), y
        clc
        adc row_lo, x
        sta scr
        sta colp
        lda row_hi, x
        adc #0
        sta scr + 1
        clc
        adc #>(COLRAM - SCREEN)
        sta colp + 1
        clc
        lda ptr
        adc #2
        sta ptr
        bcc +
        inc ptr + 1
+       ldy #0
-       lda (ptr), y
        bmi +
        ora #$c0
        sta (scr), y
        lda text_col
        sta (colp), y
        iny
        bne -
+       rts

; Grosse Schrift aus Ziegeln. A/Y = Adresse von: Zeile, Spalte, Farbe, Buchstaben, $ff
big_text
        sta ptr
        sty ptr + 1
        ldy #0
        lda (ptr), y
        sta drow
        iny
        lda (ptr), y
        sta dcol
        iny
        lda (ptr), y
        sta tmp
        iny
.letter lda (ptr), y
        bmi .bdone
        sty save_y
        sta dw                  ; Buchstabe * 5 = Anfang in der Tabelle
        asl
        asl
        clc
        adc dw
        tax
        lda #0
        sta dh
.grow   lda drow
        clc
        adc dh
        tay
        lda row_lo, y
        clc
        adc dcol
        sta scr
        sta colp
        lda row_hi, y
        adc #0
        sta scr + 1
        clc
        adc #>(COLRAM - SCREEN)
        sta colp + 1
        lda glyphs, x
        sta flags_tmp
        ldy #0
.gbit   lda flags_tmp
        and bit3, y
        beq +
        lda tt_char0 + TT_BRICK
        sta (scr), y
        lda tmp
        sta (colp), y
+       iny
        cpy #3
        bne .gbit
        inx
        inc dh
        lda dh
        cmp #5
        bne .grow
        lda dcol
        clc
        adc #4
        sta dcol
        ldy save_y
        iny
        bne .letter
.bdone  rts

bit3    !byte 4, 2, 1
glyphs  !byte %0111, %0100, %0110, %0100, %0100      ; F
        !byte %0101, %0101, %0101, %0101, %0111      ; U
        !byte %0111, %0100, %0100, %0100, %0111      ; C
        !byte %0101, %0101, %0111, %0101, %0101      ; H
        !byte %0111, %0100, %0111, %0001, %0111      ; S
        !byte %0100, %0100, %0100, %0100, %0111      ; L
        !byte %0111, %0101, %0111, %0101, %0101      ; A
        !byte %0111, %0100, %0101, %0101, %0111      ; G
        !byte %0111, %0100, %0110, %0100, %0111      ; E
        !byte %0111, %0010, %0010, %0010, %0010      ; T
hop     !byte 0, 0, 7, 13, 18, 22, 24, 25, 25, 24, 22, 18, 13, 7, 0, 0

big_title !byte 1, 3, 10, G_F, G_U, G_C, G_H, G_S, G_L, G_A, G_U, G_F, $ff      ; rote Ziegel
big_end   !byte 6, 3, 15, G_G, G_E, G_S, G_C, G_H, G_A, G_F, G_F, G_T, $ff      ; goldene Ziegel
txt_t1  !byte 7, 5
        !scr "ein jump and run fuer den c64"
        !byte $ff
txt_t2  !byte 9, 3
        !scr "a/d + leertaste  oder  joystick 2"
        !byte $ff
txt_press !byte 11, 10
        !scr "sprungtaste druecken"
        !byte $ff
txt_blank !byte 11, 10
        !scr "                    "
        !byte $ff
txt_e1  !byte 12, 5
        !scr "alle level durchgespielt!"
        !byte $ff
txt_e2  !byte 14, 5
        !scr "gesammelte sterne:"
        !byte $ff
txt_e3  !byte 17, 5
        !scr "sprungtaste = zur startseite"
        !byte $ff

; ============================================================================
; Musik: alle drei SID-Stimmen, Noten und Akkorde aus music.inc
;   Stimme 2: Melodie - Rechteck mit wandernder Pulsbreite, Vibrato auf langen Noten
;   Stimme 3: Bass (Saegezahn), dazwischen Schlagzeug (Bassdrum und Snare)
;   Stimme 1: Akkorde als schnelles Arpeggio (pausiert, solange ein Effekt laeuft)
; Wird einmal pro Bild aufgerufen; ein Schritt dauert MUSIC_STEP_FRAMES Bilder.
!zone music
music_tick
        jsr sfx_tick
!ifdef TEST_NOMUSIC {
        rts                     ; nur fuer Testlaeufe: Effekte ohne Musik aufnehmen
}
        inc m_tick
        lda m_count
        beq .step
        dec m_count
        beq +
        jmp .voices
+       ldx m_pos               ; letztes Bild des Schritts: Stimmen loslassen,
        lda music_lead, x       ; die gleich eine neue Note (oder Pause) bekommen
        bmi +
        lda #$40
        sta $d40b
+       lda music_bass, x
        bmi +
        lda #$20
        sta $d412
+       jmp .voices

.step   ldx m_pos
        lda music_lead, x
        bmi .bass               ; Note klingt weiter
        bne +
        sta lead_on             ; Pause
        beq .bass
+       tay
        lda freq_lo - 1, y
        sta lead_flo
        sta $d407
        lda freq_hi - 1, y
        sta lead_fhi
        sta $d408
        lda #$41                ; Rechteck, anschlagen
        sta $d40b
        lda #0
        sta lead_age
        lda #1
        sta lead_on
.bass   lda music_bass, x
        bmi .drum               ; Note klingt weiter
        sta bass_cur
        beq .drum               ; Pause
        tay
        lda freq_lo - 1, y
        sta $d40e
        lda freq_hi - 1, y
        sta $d40f
        lda #$21                ; Saegezahn, anschlagen
        sta $d412
.drum   txa                     ; Schlagzeug nach festem Muster ueber 16 Schritte
        and #15
        tay
        lda drum_pattern, y
        beq .next
        tay
        lda drum_lo - 1, y
        sta drum_ptr
        lda drum_hi - 1, y
        sta drum_ptr + 1
        lda #1
        sta drum_on
.next   inx
        cpx #MUSIC_STEPS
        bcc +
        ldx #0
+       stx m_pos
        lda #MUSIC_STEP_FRAMES - 1
        sta m_count

.voices
        ; ---- Schlagzeug: uebernimmt fuer ein paar Bilder die Bass-Stimme
        lda drum_on
        beq .arp
        ldy #0
        lda (drum_ptr), y
        beq .drumend
        pha
        iny
        lda (drum_ptr), y
        sta $d40f
        lda #0
        sta $d40e
        pla
        sta $d412
        clc
        lda drum_ptr
        adc #2
        sta drum_ptr
        bcc .arp
        inc drum_ptr + 1
        bne .arp
.drumend
        sta drum_on             ; Schlag vorbei: Bassnote wieder aufnehmen
        ldy bass_cur
        beq +
        lda freq_lo - 1, y
        sta $d40e
        lda freq_hi - 1, y
        sta $d40f
        lda #$21
        bne ++
+       lda #$20
++      sta $d412

        ; ---- Akkorde: alle zwei Bilder der naechste Ton des Dreiklangs
.arp    lda sfx_on
        bne .lead
        lda m_pos
        lsr
        lsr
        lsr
        tax                     ; Akkord wechselt jeden halben Takt
        lda m_tick
        lsr
        and #3
        tay
        cpy #1
        bne +
        lda music_chord_b, x
        bne .have
+       cpy #2
        bne +
        lda music_chord_c, x
        bne .have
+       lda music_chord_a, x
        cpy #3
        bne .have
        clc
        adc #12                 ; vierter Ton: Grundton eine Oktave hoeher
.have   tay
        lda freq_lo - 1, y
        sta $d400
        lda freq_hi - 1, y
        sta $d401
        lda #$00
        sta $d405
        lda #$70                ; leiser als Melodie und Bass
        sta $d406
        lda #$41
        sta $d404

        ; ---- Melodie: Pulsbreite wandert, lange Noten bekommen Vibrato
.lead   lda m_tick
        lsr
        and #15
        tax
        lda pw_tab, x
        sta $d40a
        lda lead_on
        beq .done
        lda lead_age
        cmp #12
        bcs +
        inc lead_age
        rts
+       lda lead_fhi            ; Hub = etwa ein Sechstel Halbton
        lsr
        clc
        adc lead_fhi
        sta m_tmp
        lda m_tick
        and #7
        tax
        lda vib_tab, x
        beq .plain
        bmi .down
        clc
        lda lead_flo
        adc m_tmp
        sta $d407
        lda lead_fhi
        adc #0
        sta $d408
        rts
.down   sec
        lda lead_flo
        sbc m_tmp
        sta $d407
        lda lead_fhi
        sbc #0
        sta $d408
        rts
.plain  lda lead_flo
        sta $d407
        lda lead_fhi
        sta $d408
.done   rts

pw_tab  !byte $03, $04, $05, $06, $07, $08, $09, $0a, $0b, $0a, $09, $08, $07, $06, $05, $04
vib_tab !byte 0, 1, 1, 0, 0, $ff, $ff, 0
; Schlagzeug-Muster ueber einen Takt (16 Schritte): 1 = Bassdrum, 2 = Snare
drum_pattern !byte 1, 0, 0, 0, 2, 0, 0, 0, 1, 0, 1, 0, 2, 0, 0, 0
drum_lo !byte <drum_kick, <drum_snare
drum_hi !byte >drum_kick, >drum_snare
; je Bild: Wellenform, Tonhoehe - Ende mit 0
drum_kick  !byte $81, $28, $41, $0e, $41, $08, $11, $05, 0
drum_snare !byte $81, $60, $81, $48, $81, $38, $81, $28, 0

; ============================================================================
; Tabellen
fox_frames
        !byte SPR_FOX_WALK1_R, SPR_FOX_WALK2_R, SPR_FOX_IDLE_R, SPR_FOX_JUMP_R
        !byte SPR_FOX_WALK1_L, SPR_FOX_WALK2_L, SPR_FOX_IDLE_L, SPR_FOX_JUMP_L
pair_mask       !byte %00001100, %00110000, %11000000
stagger         !byte 0, 45, 90
sine            !byte 0, 2, 4, 5, 6, 5, 4, 2, 0, 254, 252, 251, 250, 251, 252, 254
mul20           !byte 0, 20, 40, 60, 80, 100, 120, 140, 160, 180, 200, 220
row_lo
        !for .i, 0, 24 { !byte <(SCREEN + .i * 40) }
row_hi
        !for .i, 0, 24 { !byte >(SCREEN + .i * 40) }

; Dekorationen: Nummern wie DECO_ORDER in levels/levels.py
deco_chr_lo     !byte <tile_tree, <tile_bush, <tile_cloud, <tile_hill
deco_chr_hi     !byte >tile_tree, >tile_bush, >tile_cloud, >tile_hill
deco_col_lo     !byte <tile_tree_col, <tile_bush_col, <tile_cloud_col, <tile_hill_col
deco_col_hi     !byte >tile_tree_col, >tile_bush_col, >tile_cloud_col, >tile_hill_col
deco_w          !byte TILE_TREE_W, TILE_BUSH_W, TILE_CLOUD_W, TILE_HILL_W
deco_h          !byte TILE_TREE_H, TILE_BUSH_H, TILE_CLOUD_H, TILE_HILL_H

        !source "sprites/tiles.inc"

        !if * > SPRDATA { !error "Code reicht in die Sprite-Daten" }

* = SPRDATA
        !binary "sprites/sprites.bin"
        !if * > CHARSET { !error "Zu viele Sprites" }

* = CHARSET
        !binary "sprites/chars.bin"
        !if * > FONT { !error "Zu viele Zeichen" }

* = $4000
        !source "levels/levels.inc"
        !source "music/music.inc"
        !source "levels/title.inc"

; Titel-Landschaft ein Zeichen nach links ruecken und rechts die naechste Spalte
; anfuegen. Ausgerollt (kein Schleifenzaehler), damit es vor dem Bildaufbau fertig ist.
shift_strip
        !for .r, STRIP_TOP, STRIP_TOP + STRIP_ROWS - 1 {
                !for .x, 0, 38 {
                        lda SCREEN + .r * 40 + .x + 1
                        sta SCREEN + .r * 40 + .x
                        lda COLRAM + .r * 40 + .x + 1
                        sta COLRAM + .r * 40 + .x
                }
        }
        ldy #0
        !for .r, STRIP_TOP, STRIP_TOP + STRIP_ROWS - 1 {
                lda (strip_ptr), y
                sta SCREEN + .r * 40 + 39
                lda (stripc_ptr), y
                sta COLRAM + .r * 40 + 39
                iny
        }
        clc
        lda strip_ptr
        adc #STRIP_ROWS
        sta strip_ptr
        bcc +
        inc strip_ptr + 1
+       clc
        lda stripc_ptr
        adc #STRIP_ROWS
        sta stripc_ptr
        bcc +
        inc stripc_ptr + 1
+       inc strip_col
        lda strip_col
        cmp #STRIP_COLS
        bcc +
        jmp strip_reset         ; Landschaft zu Ende: wieder von vorn
+       rts
        !if * > WORK { !error "Level zu gross" }
