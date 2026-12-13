* Find out which GIME is in a CoCo 3: the 1986 or the 1987 revision.
*
* The 1986 GIME adds 2 to the timer value and the 1987 GIME adds 1. With the
* value 1 and one count for each line, the timer ends every 3 lines or every
* 2 lines. Count how many times that is in one field.
*
* The example is one part, the subroutine between ">>> EXAMPLE" and
* "<<< END EXAMPLE". The context prints its result and returns to BASIC.
*
* Sources:
*   Kowalski, GIME register reference, $FF94-$FF95: the value 1 counts as 3
*     on the 1986 GIME and as 2 on the 1987 GIME. A write to $FF94 starts
*     the timer. A write to $FF95 does not.
*   Tandy, Color Computer 3 Service Manual:
*     PDF 9: a line is 63.5 us and a field is 16.667 ms.
*     PDF 11: $FF90 bit 5 = IEN, $FF91 bit 5 = 0 for one count a line,
*       $FF92 bit 5 = timer and bit 3 = vertical border.
*   Tepolt, Assembly Language Programming for the CoCo3:
*     PDF 50: a read of $FF92 shows the sources and releases the request.
*     PDF 56-57: BASIC sets Init0 to $CE and the timer to $FFF.
*   Color Basic Unravelled II, PDF 27: the character output call at $A002.

        org $3000
* --- CONTEXT: call the example, then print the name and the count.
start   jsr find_gime
        stb offset
        sta count
        ldx #name86
        cmpb #2
        beq named
        ldx #name87
named   bsr print
        ldx #digits     the count as three decimal digits
        ldb count
        lda #100
        bsr digit
        lda #10
        bsr digit
        addb #'0
        stb ,x
        ldx #digits
        bsr print
* The check takes its snapshot here.
printed rts

* --- CONTEXT: print the text at X, up to a zero byte.
print   lda ,x+
        beq endtext
        jsr [$A002]
        bra print
endtext rts

* --- CONTEXT: store the digit of B for the unit in A. Leave the rest in B.
digit   sta unit
        lda #'0-1
more    inca
        subb unit
        bcc more
        addb unit
        sta ,x+
        rts

* >>> EXAMPLE 1 of 1: Find the GIME revision.
* Output: B = the counts that this GIME adds to a timer value: 2 for the 1986
* GIME, 1 for the 1987 GIME. A = the timer events in one field.
* It takes up to two fields, 33 ms. Interrupts are masked for that time.
find_gime
        pshs cc
        orcc #$50       mask IRQ and FIRQ
* BASIC's $CE with IEN (bit 5) set, and the slow timer input.
        lda #$EE
        sta $FF90
        clr $FF91
        lda #$28        the timer and the vertical border
        sta $FF92
* Write the low byte first. The write to $FF94 starts the timer, and the
* first period uses the low byte that $FF95 has at that time.
        lda #1
        sta $FF95
        clr $FF94
        lda $FF92       release old requests
* Wait for the start of a field.
field   lda $FF92
        bita #8
        beq field
* Count the timer events until the next field starts. The loop takes less
* time than one line, so it sees each event.
        clrb
event   lda $FF92
        bita #$20
        beq border
        incb
border  bita #8
        beq event
* Put back the values that BASIC uses.
        clr $FF92
        lda $FF92
        lda #$CE
        sta $FF90
        lda #$FF
        sta $FF95
        lda #$0F
        sta $FF94
* About 87 events is a 1986 GIME. About 131 is a 1987 GIME.
        tfr b,a
        ldb #2
        cmpa #117
        blo known
        decb
known   puls cc,pc
* <<< END EXAMPLE

name86  fcc "1986 GIME, COUNT "
        fcb 0
name87  fcc "1987 GIME, COUNT "
        fcb 0
digits  fcb 0,0,0,13,0
unit    fcb 0
offset  fcb 0
count   fcb 0
        end start
