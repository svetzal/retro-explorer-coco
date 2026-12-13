* Play a two-voice tune from the CoCo 3 GIME timer interrupt (FIRQ).
*
* Each interrupt adds a step to two 16-bit phases and writes the average of
* their high bytes to the DAC. Every 380 interrupts it loads the next row of
* the tune: one new step for each voice. The main loop is free to draw.
*
* The example is in three parts, each between ">>> EXAMPLE" and
* "<<< END EXAMPLE". The context fills one cell of the text screen for each
* row, and counts the passes of the main loop to measure the free CPU time.
*
* The method is from Simon Jonassen's player, described in "CoCo 3 6809 GIME
* FIRQ Dual-Voice Synthesizer" (4-page PDF, no date): phases and steps inside
* the instructions, a tune of ready-made steps, and a direct-page jump.
* This program and its tune are our own version.
*
* The NATIVE builds need a 6309. They add one instruction, LDMD, to part 2.
* The COPY build also keeps TFM busy in the main loop, as a test.
*
* Sources:
*   Tepolt, Assembly Language Programming for the CoCo3:
*     PDF 47-48: FIRQ pushes only CC and PC, and leads to $FEF4.
*     PDF 49-51: Init0 bit 4, Init1 bit 5 and FIRQEN bit 5 enable the fast
*       timer. A read of FIRQEN releases the request.
*     PDF 52: turn off the PIA sources and clear their flags first.
*     PDF 55-57: BASIC's map, Init0 = $CE, the jump table in RAM.
*     PDF 62: a write to $FFD9 selects the fast CPU clock.
*   Tandy, Color Computer 3 Service Manual:
*     PDF 9-10: the DAC is $FF20 bits 7-2. $FF01 and $FF03 bit 3 select it,
*       $FF23 bit 3 enables the sound.
*     PDF 11-12: $FF90-$FF95. A write to $FF94 starts the timer.
*   Leventhal, 6809 Assembly Language Programming, PDF 553-555: the cycle
*     counts in brackets. $0E is JMP direct.
*   Color Basic Unravelled II, PDF 27: BASIC writes $37 to $FF23, so the
*     cartridge FIRQ is on. It also makes $FF20 bits 7-1 outputs.
*   HD63B09EP Technical Reference Guide, PDF 5, 7 and 12: LDMD bit 0 selects
*     native mode. FIRQ still pushes only CC and PC. TFM can be interrupted.
*     PDF 20-34: the cycle counts in native mode.
*   Kowalski, GIME register reference, $FF94-$FF95: a period is the reload
*     value plus 2 counts (1986 GIME) or plus 1 (1987 GIME).

RELOAD  equ 470         472 counts of 279.365 ns: 7,584 samples a second
HALFROW equ 190         a row is two half rows: 380 samples, 50 ms
PAGE    equ $30         the direct page of the player
block   equ $4000       the COPY build moves this block
BLOCK   equ 2048

        org PAGE*256
* >>> EXAMPLE 1 of 3: The FIRQ handler. It must stay inside one page.
* The phases, the steps and the saved registers are the immediate operands
* of its instructions. "name+1" is the operand of the instruction at "name".
        setdp PAGE
player
handler std <saved_d+1  [5] FIRQ saves only CC and PC
* Release the request first. If this handler runs late, the next request
* then waits, and no sample is lost. On a 6309, do not use E, F or W here:
* FIRQ does not save W, and an interrupted TFM needs it.
        lda $FF93       [5]
phase1  ldd #0          [3] voice 1: phase = phase + step
step1   addd #0         [4]
        std <phase1+1   [5]
phase2  ldd #0          [3] voice 2
step2   addd #0         [4]
        std <phase2+1   [5]
* Average the two high bytes. RORA puts the carry in bit 7, so the sum
* cannot overflow. Bits 1-0 are not DAC bits: bit 1 is the RS-232 output.
        adda <phase1+1  [4]
        rora            [2]
sample  sta $FF20       [5]
        dec <count      [6]
        bne saved_d     [3] 378 of 380 interrupts stop here
        lda #HALFROW    [2]
        sta <count      [4]
        com <half       [6] 380 does not fit in one byte: count 190 twice
        bne saved_d     [3]
* Load the next row into the two ADDD instructions.
        stu <saved_u+1  [5]
row     ldu #tune       [3]
        cmpu #tune_end  [5]
        bne next        [3]
        ldu #tune       [3] play the tune again
next    pulu d          [7]
        std <step1+1    [5]
        pulu d          [7]
        std <step2+1    [5]
        stu <row+1      [5]
saved_u ldu #0          [3]
saved_d ldd #0          [3]
        rti             [6]
* The first interrupt loads the first row.
count   fcb 1
half    fcb $FF
player_end
        ifgt player_end-player-256
        error "the player does not fit in one page"
        endc
* <<< END EXAMPLE

start
* >>> EXAMPLE 2 of 3: Set up the sound, the CPU clock and the direct page.
        orcc #$50       mask IRQ and FIRQ
        ifdef NATIVE
        ldmd #1         6309 native mode, with the usual FIRQ
        endc
* Select the DAC in the audio mux.
        lda $FF01
        anda #$F7
        sta $FF01
        lda $FF03
        anda #$F7
        sta $FF03
* Enable the sound and turn off the cartridge FIRQ, which BASIC leaves on.
* Turn off the CD FIRQ. Read the data registers to clear their flags.
        lda $FF23
        anda #$FE
        ora #8
        sta $FF23
        lda $FF21
        anda #$FE
        sta $FF21
        lda $FF20
        lda $FF22
        ifndef SLOW
        sta $FFD9       the fast CPU clock
        endc
* The handler uses the direct page. Do not change DP while it plays.
        lda #PAGE
        tfr a,dp
* <<< END EXAMPLE

* --- CONTEXT: clear the text screen.
        ldx #$0400
        ldd #$6060
clear   std ,x++
        cmpx #$0600
        blo clear

        ifdef COPY
* --- CONTEXT: fill a block with the numbers 0 to 250, again and again.
        ldx #block
        clrb
fill    stb ,x+
        incb
        cmpb #251
        blo filled
        clrb
filled  cmpx #block+BLOCK
        blo fill
        endc

* >>> EXAMPLE 3 of 3: Start the timer interrupt.
* JMP direct ($0E) at $FEF4 takes 3 cycles, one less than JMP extended.
        ldd #$0E00+(handler&$FF)
        std $FEF4
* $FF90: BASIC's $CE with FEN (bit 4) set. $FF91: fast timer input.
* $FF93: the timer is the only FIRQ source. Release a request that waits.
        lda #$DE
        sta $FF90
        lda #$20
        sta $FF91
        sta $FF93
        lda $FF93
* STD writes $FF94 first, which starts the timer. Only the first period uses
* the old value of $FF95. That does not matter for music.
        ldd #RELOAD
        std $FF94
        andcc #$BF      unmask FIRQ
* <<< END EXAMPLE

* --- CONTEXT: fill one cell for each row. Change the colour for each pass.
* The operand of "row" moves when a new row starts, so the handler needs no
* other signal. Y counts the passes of the loop while a row plays.
        ldx #tune       [3]
        ldu #$0400      [3]
        lda #$AF        [2]
        ldy #0          [4]
idle
        ifdef COPY
* Move each byte of the block down one address, and the first byte to the
* end. One TFM lasts for many interrupts. A lost byte stays lost.
        pshs x,y
        ldb block
        stb block+BLOCK
        ldx #block+1
        ldy #block
        ldw #BLOCK
        tfm x+,y+
        puls x,y
        endc
        leay 1,y        [5]
        cmpx <row+1     [6]
        beq idle        [3]
        sty passes      [7] for the check only
        sta ,u+         [6]
        ldx <row+1      [5]
        cmpx #tune_end  [4]
        bne drawn       [3]
        ldu #$0400      [3]
        eora #$30       [2]
drawn
        ifndef COPY
        ldy #0          [4] the COPY build counts all passes
        endc
* The check takes its snapshot here, after each new row.
frame_ready
        bra idle        [3]

passes  fdb 0
tune    include "tune.asm"
tune_end
never   equ passes
        end start
