; Tiny character-level neural network for the NES (inside SMB).  Integer model: see NET.md.
.debuginfo +
.include "syms.inc"
.import putc, newline, getline, lfsr
.importzp seed
DELAY = 6                                ; extra frames per letter, so that viewers can follow
.ifndef BRAIN
BRAIN = 1
.endif
.if BRAIN
.import wait, scroll, clrrow
.importzp cl
.endif
.export core_init
LINE = $0100
.segment "CODE"
.include "weights.inc"
.ifndef NAMES
NAMES = 3
.endif
NO = 27
N  = .max(H,NO) + (.max(H,NO) & 1)      ; accumulators (even, because of the padding nibble)
EB = E/2                                 ; bytes per embedding row
.assert E = 8 || E = 4, error, "E must be 4 or 8 (longer code for others)"
.assert 27*EB <= 256, error, "embedding table > 256 bytes"
.assert N <= 64, error, "too many outputs"
.assert K >= 2 && SH1 >= 1 && SH2 >= 1, error, "K, SH1, SH2 range"
; uninitialised variables live in the unused part of the stack page (LINE $0100-$013F, stack at the top)
acc  = $0140                             ; low bytes, then N high bytes
prod = acc+2*N                           ; 16 products a*w, index = nibble EOR 8
inp  = prod+16                           ; layer inputs: x[K*E] or h[H]
txt  = inp+.max(K*E,H)                   ; K zeros, then the symbols of the name
.assert txt+K+10 <= $01E0, error, "variables reach into the stack"

.segment "ZP" : zeropage
len:  .res 1
nam:  .res 1
ma:   .res 1
bsym: .res 1

fetch: lda W1                            ; next weight byte (self-modified pointer)
       inc fetch+1
       bne :+
       inc fetch+2
:      rts

; acc[X] += signed A (N flag must be that of A); keeps X, Y
addp:  tay
       lda prod,y
addv:  bpl :+
       dec acc+N,x
:      clc
       adc acc,x
       sta acc,x
       bcc :+
       inc acc+N,x
:      rts

; Gumbel-max: symbol with the largest z + G[random & 63], first wins; no end (0) before 3 letters
sample: ldx len
       cpx #3
       bcs :+
       lda #$C0                          ; any letter beats this
       sta acc+N
:      ldx #0
       stx bsym
@o:    ldy #8                            ; next random byte
:      jsr lfsr
       dey
       bne :-
       lda seed
       and #63
       lsr
       tay
       lda G,y                           ; 64 nibbles 0-15 (only differences count)
       bcc :+
       lsr
       lsr
       lsr
       lsr
:      and #15
       jsr addv
       ldy bsym
       lda acc,y
       cmp acc,x
       lda acc+N,y
       sbc acc+N,x
       bpl :+
       stx bsym
:      inx
       cpx #NO
       bne @o
       lda #<W1                          ; back to the first weight
       sta z:fetch+1
       lda #>W1
       sta z:fetch+2
       lda bsym
       rts

; one layer: X = inputs in inp, Y = outputs, A = shift.  Weights then biases come from fetch.  Result: acc
layer: stx z:@nin+1
       sty z:@nout+1
       sty z:@nou2+1
       sta z:@sh+1
       ldx #2*N-1
       lda #0
:      sta acc,x
       dex
       bpl :-
       sta z:@in+1
@in:   ldx #0
       lda inp,x
       sta ma
       asl
       asl
       asl
       ldy #15
:      sec                               ; 7a, 6a ... -8a
       sbc ma
       sta prod,y
       dey
       bpl :-
       ldx #0
@out:  jsr fetch
       eor #$88
       pha
       and #15
       jsr addp
       inx
       pla
       lsr
       lsr
       lsr
       lsr
       jsr addp
       inx
@nout: cpx #0
       bcc @out
       inc @in+1
       lda @in+1
@nin:  cmp #0
       bne @in
       ldx #0
@bias: jsr fetch
       sta ma
       ldy #16
:      lda ma
       jsr addv
       dey
       bne :-
@sh:   ldy #0
:      lda acc+N,x
       asl
       ror acc+N,x
       ror acc,x
       dey
       bne :-
       inx
@nou2: cpx #0
       bcc @bias
       rts

nib:   and #15
       eor #8
       sec
       sbc #8
       sta inp,x
       inx
       rts
.segment "CODE"
.if BRAIN
shade: .byte $24,$26,$27,$25           ; blank, dark red, red, white
.endif
; add symbol A to the text, beep and print it; keeps Y
push:  ldx len
       sta txt+K,x
       asl
       asl
       asl
       sta $4006                         ; pitch = letter
       lda #$09
       sta $4007
       lda txt+K,x
       inc len
       clc
       adc #9
       jmp putc

core_init:
       lda #2                            ; square 2 on, fast decay, no sweep
       sta $4015
       sta $4004
       sta $4005
main:  jsr newline
  lda #cMINUS
       jsr getline
       lda #NAMES
       sta nam
again: ldx #K-1
       lda #0
       sta len
:      sta txt,x
       dex
       bpl :-
       tay
pre:   lda LINE,y
       iny
       cmp #cENTER
       beq gen
       sbc #8                            ; C = 0 here: subtracts 9 -> 1-26 (getline only takes letters)
       jsr push
       bne pre                           ; always: putc returns Z = 0
done:
.if BRAIN
       jsr wait                          ; wipe the activity row
       lda cl+1
       jsr clrrow
.endif
       jsr newline
       dec nam
       bne again
       beq main
more:  beq done
       jsr push
       ldy #DELAY
:      jsr wait
       dey
       bne :-
gen:   lda len
       cmp #10
       bcs done
       ldx #0
@slot: txa                               ; decode the embeddings of the last K symbols
.if E = 8
       lsr
       lsr
       lsr
.elseif E = 4
       lsr
       lsr
.else
       ldy #255
:      iny
       sec
       sbc #E
       bcs :-
       tya
.endif
       clc
       adc len
       tay
       lda txt,y
.if EB = 4
       asl
       asl
.elseif EB = 2
       asl
.elseif EB = 8
       asl
       asl
       asl
.else
       sta ma
       ldy #EB-1
:      clc
       adc ma
       dey
       bne :-
.endif
       tay
.if E = 8 || E = 4
:      lda emb,y
       pha
       jsr nib
       pla
       lsr
       lsr
       lsr
       lsr
       jsr nib
       iny
       txa
       and #E-1
       bne :-
.else
       lda #EB
       sta ma
:      lda emb,y
       pha
       jsr nib
       pla
       lsr
       lsr
       lsr
       lsr
       jsr nib
       iny
       dec ma
       bne :-
.endif
       cpx #K*E
       bne @slot
       ldy #H
       lda #SH1
       jsr layer
.if BRAIN
       jsr wait                          ; the hidden units show as H tiles in the row under the name
       lda cl+1
       sta $2006
       lda cl
       sta $2006
.endif
       ldx #H-1
@h:    lda acc+N,x
       bmi @z
       bne @m
       lda acc,x
       cmp #16
       bcc @s
@m:    lda #15
       .byte $2C                         ; skip the next instruction
@z:    lda #0
@s:    sta inp,x
.if BRAIN
       lsr
       lsr
       tay
       lda shade,y
       sta $2007
.endif
       dex
       bpl @h
.if BRAIN
       jsr scroll
.endif
       ldx #H
       ldy #NO
       lda #SH2
       jsr layer
       jsr sample
       jmp more
