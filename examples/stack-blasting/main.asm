* Two example parts show a constant fill and a copy from packed data.
* The context selects CG6 and moves a six-row band between two positions.
*
* CPU sources: Motorola MC6809-MC6809E Programming Manual (1981),
* section 4.2.6.1, Appendix A (PSH/PUL), and Appendix F (cycle tables).
* https://www.maddes.net/m6809pm/
* Glen, Optimizing 6809 Assembly Code: Part 3 (16 September 2017).
* https://nowhereman999.wordpress.com/2017/09/16/optimizing-6809-assembly-code-part-3-stack-blasting-and-self-modifying-code/

SCREEN  equ $2400
LIMIT   equ SCREEN+32*192
STRIDE  equ 32
BANDSIZE equ 6*STRIDE
TOPEND  equ SCREEN+66*STRIDE
LOWEND  equ SCREEN+128*STRIDE

        org $4400
* --- CONTEXT: guard bytes for the check. They bracket the screen in RAM.
start   lda #$A5
        sta SCREEN-1
        lda #$5A
        sta LIMIT

* Draw before selecting the display. The band uses green as its background.
        ifdef BAND
        ldd #$0000
        else
        ldd #$AAAA
        endc
        bsr fill_screen
        jsr show_screen

        ifdef BAND
* --- CONTEXT: wait for the PIA field flag without a BASIC IRQ clearing it.
* Tandy Color Computer Technical Reference Manual, PDF 13.
        lda $FF03
        anda #%11111100
        ora #%00000100
        sta $FF03
        ldd #TOPEND
        std next_band
        ldd #LOWEND
        std old_band

* Update both positions after field sync. Hold each picture for 12 fields.
draw    jsr wait_field
        ldu #blank_band
        ldd old_band
        bsr copy_band
        ldu #packed_band
        ldd next_band
* For the check, unmask IRQ and FIRQ before the call.
* Save S and CC to see that the call restores them.
        sts s_before
        andcc #%10101111
        pshs cc
        bsr copy_band
        pshs cc
        puls a,b
        std cc_after_before
        sts s_after
        ldd next_band
        ldx old_band
        std old_band
        stx next_band
        endc

* --- CONTEXT: the check snapshots the screen at this label.
ready   bra hold
hold
        ifdef BAND
        ldb #11
pause   jsr wait_field
        decb
        bne pause
        bra draw
        else
        bra ready
        endc

* >>> EXAMPLE 1 of 2: fill 48 bytes per loop.
* D contains the fill word. The main build uses D, X and Y as payload.
* Keep S available for calls and interrupts. Clobbers X, Y, U and flags.
        ifdef INDEXED
STORE_EIGHT macro
        std ,x++
        std ,x++
        std ,x++
        std ,x++
        std ,x++
        std ,x++
        std ,x++
        std ,x++
        endm
        endc

fill_screen
        ifdef INDEXED
        ldx #SCREEN
fill_loop
        STORE_EIGHT
        STORE_EIGHT
        STORE_EIGHT
        cmpx #LIMIT
        bne fill_loop
        else
        tfr d,x
        tfr d,y
        ldu #LIMIT
fill_loop
        pshu d,x,y
        pshu d,x,y
        pshu d,x,y
        pshu d,x,y
        pshu d,x,y
        pshu d,x,y
        pshu d,x,y
        pshu d,x,y
        cmpu #SCREEN
        bne fill_loop
        endc
fill_done
        rts
* <<< END EXAMPLE

        ifdef BAND
* >>> EXAMPLE 2 of 2: copy one prepared band of 192 bytes.
* U points to the source. D is one byte past the destination.
* This routine clobbers D, X, Y and U. It restores S and CC.
*
* CAUTION: Use this routine only when no device can assert NMI.
* Motorola Programming Manual sections 1.11.10 and 3.2-3.4.
COPY_EIGHT macro
        pulu d,x,y
        pshs d,x,y
        pulu d,x,y
        pshs d,x,y
        pulu d,x,y
        pshs d,x,y
        pulu d,x,y
        pshs d,x,y
        pulu d,x,y
        pshs d,x,y
        pulu d,x,y
        pshs d,x,y
        pulu d,x,y
        pshs d,x,y
        pulu d,x,y
        pshs d,x,y
        endm

copy_band
        pshs cc
        orcc #%01010000
        sts saved_s
        tfr d,s
        COPY_EIGHT
        COPY_EIGHT
        COPY_EIGHT
        COPY_EIGHT
        lds saved_s
copy_done
        puls cc,pc

saved_s rmb 2

* A push keeps bytes in order within each six-byte group.
* The first group goes at the high end of the destination.
* Distinct colours at the ends make the order of groups visible.
packed_band
        fcb $FF,$AA,$55,$AA,$00,$FF
        fill $55,90
        fill $AA,90
        fcb $55,$FF,$AA,$FF,$55,$00
blank_band
        fill $00,BANDSIZE
* <<< END EXAMPLE

* --- CONTEXT: wait for a falling edge of field sync.
* MC6821 datasheet PDF 10, Figure 18: reading the data clears the flag.
wait_field
        lda $FF02
field   lda $FF03
        bpl field
        rts
next_band rmb 2
old_band rmb 2
* Values for the check only.
s_before rmb 2
s_after rmb 2
cc_after_before rmb 2
        endc

* --- CONTEXT: select CG6 at $2400, colour set 0.
* Tandy Color Computer Technical Reference Manual, PDF 14-15 and 31.
* Inman and Inman with Dymax, Assembly Language Graphics, PDF 79-81.
* Tepolt, Assembly Language Programming for the CoCo3, PDF 46.
* $2400/512 = 18, so set offset bits F1 and F4.
show_screen
        sta $FFC6
        sta $FFC9
        sta $FFCA
        sta $FFCC
        sta $FFCF
        sta $FFD0
        sta $FFD2
        sta $FFC0
        sta $FFC3
        sta $FFC5
        lda $FF22
        anda #%00000111
        ora #%11100000
        sta $FF22
        rts
last    equ *-1
        end start
