; Tiny character-level neural network for the NES (inside SMB).  Integer model: see NET.md.
.debuginfo +
.include "syms.inc"
.import putc, newline, getline, lfsr
.importzp seed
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
.assert (E & 1) = 0, error, "E must be even"
.assert 27*EB <= 256, error, "embedding table > 256 bytes"
.assert N <= 64, error, "too many outputs"
.assert K >= 2 && SH1 >= 1 && SH2 >= 1, error, "K, SH1, SH2 range"
; uninitialised variables live in the unused part of the stack page (LINE $0100-$013F, stack at the top)
acc  = $0140                             ; low bytes, then N high bytes
prod = acc+2*N                           ; 16 products a*w, index = nibble EOR 8
inp  = prod+16                           ; layer inputs: x[K*E] or h[H]
ctx  = inp+.max(K*E,H)                   ; last K symbols, oldest first
.assert ctx+K <= $01D8, error, "variables reach into the stack"

.segment "ZP" : zeropage
len:  .res 1
nam:  .res 1
ma:   .res 1
blo:  .res 1
bhi:  .res 1
bsym: .res 1

fetch: lda $FFFF                         ; next weight byte (self-modified pointer)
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

rnd:   ldy #8                            ; next random byte -> A; keeps X
:      jsr lfsr
       dey
       bne :-
       lda seed
       rts

; one layer: X = inputs in inp, Y = outputs, A = shift.  Weights then biases come from fetch.  Result: acc
layer: stx @nin+1
       sty @nout+1
       sty @nou2+1
       sta @sh+1
       ldx #2*N-1
       lda #0
:      sta acc,x
       dex
       bpl :-
       sta @in+1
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

; add symbol A to the context and print it; keeps Y
push:  ldx #0
       pha
:      lda ctx+1,x
       sta ctx,x
       inx
       cpx #K-1
       bne :-
       pla
       sta ctx,x
       inc len
       clc
       adc #9
       jmp putc

.segment "CODE"
core_init:
main:  lda #cGT
       jsr getline
       lda #NAMES
       sta nam
again: ldx #K-1
       lda #0
       sta len
:      sta ctx,x
       dex
       bpl :-
       tay
pre:   lda LINE,y
       iny
       cmp #cENTER
       beq gen
       sbc #8                            ; C = 0 here: subtracts 9 -> 1-26 (getline only takes letters)
       jsr push
       bne pre                           ; (always: Y is never 0 here)
gen:   lda len
       cmp #10
       bcs done
       jsr think
       beq done
       jsr push
       jmp gen
done:  jsr newline
       dec nam
       bne again
       beq main
.segment "CODE"
think: lda #<W1
       sta fetch+1
       lda #>W1
       sta fetch+2
       ldx #0
@slot: txa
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
       tay
       lda ctx,y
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
       cpx #K*E
       bne @slot
       ldy #H
       lda #SH1
       jsr layer
       ldx #H-1
@h:    lda acc+N,x
       bmi @z
       bne @m
       lda acc,x
       cmp #16
       bcc @s
@m:    lda #15
       bne @s
@z:    lda #0
@s:    sta inp,x
       dex
       bpl @h
       ldx #H
       ldy #NO
       lda #SH2
       jsr layer
; Gumbel-max: largest z + G[random & 63], first wins; 0 (= end) not before 3 letters
       lda #$C0
       sta bhi
       ldx len
       cpx #3
       bcs :+
       sta acc+N                         ; very small: any letter beats it
:      ldx #0
@o:    jsr rnd
       and #63
       tay
       lda G,y
       jsr addv
       lda blo
       cmp acc,x
       lda bhi
       sbc acc+N,x
       bpl :+
       lda acc,x
       sta blo
       lda acc+N,x
       sta bhi
       stx bsym
:      inx
       cpx #NO
       bne @o
       lda bsym
       rts
nib:   and #15
       eor #8
       sec
       sbc #8
       sta inp,x
       inx
       rts
