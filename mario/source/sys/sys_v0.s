; UI for the cat name network. putc: A -> screen, keeps X,Y, one char per frame, no wrap.  newline keeps A,X,Y.
; getline: A = prompt char; -> LINE ended by $FE, X = length.  lfsr: one step of the 16-bit seed, keeps X,Y.
.include "syms.inc"
.import core_init
.export putc, newline, getline, sys_end, lfsr
.exportzp seed, inkey
LINE = $0100
MAXL = 10
CUR  = $27             ; red block
.segment "ZP" : zeropage
seed: .word $CA75
pl:   .word $2021        ; VRAM address of the cursor
cl:   .word $2041        ; start of the row after it (always kept empty)
scy:  .byte 0
left: .byte 25           ; new lines before the screen starts to scroll
lastk:.byte 0
p1:   .byte 0
inkey:
p2:   .byte 0
len:  .byte 0
ta:   .byte 0
rep:  .byte 0
cand: .byte 0            ; letter chosen with pad 1
      .res 1
.segment "CODE"
reset:
     ldx #0
     stx $2000
     stx $2001
     dex
     txs
     lda #$20
     sta $2006
     inx
     stx $2006
     ldy #4
     lda #cSPACE
:    sta $2007
     inx
     bne :-
     dey
     bne :-
     lda #$3F
     sta $2006
     stx $2006
     ldx #32
:    txa
     and #3
     tay
     lda pal,y
     sta $2007
     dex
     bne :-
:    lda bann,x
     bmi :+
     jsr putraw
     inx
     bne :-
:    jsr newline
     jsr newline
     lda #$10
     sta $2000
     lda #$0A            ; background only
     sta $2001
     jmp core_init
pal:  .byte $0F,$16,$06,$30   ; background, colour 3 (red), colour 2 (dark red), colour 1 (white): tiles $24, $27, $26, $25
bann: .byte LTR 'N',LTR 'E',LTR 'U',LTR 'R',LTR 'A',LTR 'L',cSPACE,LTR 'N',LTR 'E',LTR 'T',cSPACE,LTR 'C',LTR 'A',LTR 'T',cSPACE,LTR 'N',LTR 'A',LTR 'M',LTR 'E',LTR 'S',$FF
wait: bit $2002
     bpl wait
     rts
putc: jsr wait
putraw: jsr poke         ; print A at the cursor (in vblank)
     inc pl
     rts
poke: sta ta
     lda pl+1
     sta $2006
     lda pl
     sta $2006
     lda ta
     sta $2007
scroll:
     lda #0
     sta $2005
     lda scy
     sta $2005
     rts
newline:
     pha
     jsr wait
     lda cl
     sta pl
     clc
     adc #32
     sta cl
     lda cl+1
     sta pl+1
     adc #0
     cmp #$23
     bcc :+
     bit cl
     bpl :+
     bvc :+
     lda #$01
     sta cl
     lda #$20
:    sta cl+1
     sta $2006           ; clear the next row
     lda cl
     sta $2006
     lda #31
     sta ta
     lda #cSPACE
:    sta $2007
     dec ta
     bne :-
     dec left
     bpl :++
     inc left
     lda scy
     clc
     adc #8
     cmp #240
     bcc :+
     lda #0
:    sta scy
:    jsr scroll
     pla
     rts
lfsr: lsr seed+1
     ror seed
     bcc :+
     lda seed+1
     eor #$B4
     sta seed+1
:    rts
; --- keyboard: pad 2 = codes; pad 1 = by hand: Up/Down choose, Right accepts, Left deletes, Start = Enter (repeats every 16 frames)
getline:
     jsr putc
     ldx #0
     stx len
none: lda #CUR
     sta cand
gl:  jsr lfsr
     jsr wait
     ldx #8
     stx $4016
     inx
     stx $4016
     dex
     stx $4016           ; strobe 0-1-0
:    lda $4016
     lsr a
     rol p1
     lda $4017
     lsr a
     rol p2
     dex
     bne :-
     lda p2
     cmp lastk
     sta lastk
     beq hand
     eor #$FF
     cmp #$FF
     bne key
hand: lda p1
     bne :+
     sta rep
     beq idle
:    lda rep
     inc rep
     and #15
     bne idle
     ldx cand
     txa
     lsr p1
     bcs key
     lda #cBACK
     lsr p1
     bcs key
     lsr p1
     bcc :+
     dex
     cpx #10
     bcs :+
     ldx #35
:    lsr p1
     bcc :+
     inx
     cpx #36
     bcc :+
     ldx #10
:    stx cand
     lda #cENTER
     lsr p1
     bcs key
idle: lda cand           ; the cursor: a red block or the chosen letter
     jsr poke
     jmp gl
key: ldx len
     cmp #cENTER
     beq ent
     cmp #cBACK
     beq bs
     cmp #36
     bcs idle
     cmp #10
     bcc idle
     cpx #MAXL
     bcs idle
     sta LINE,x
     inc len
     jsr putraw
     jmp none
bs:  txa
     beq idle
     dec len
     lda #cSPACE
     jsr poke
     dec pl
     bne idle
ent: sta LINE,x
     lda #cSPACE
     jsr poke
     jsr newline
     ldx len
     rts
sys_end:
