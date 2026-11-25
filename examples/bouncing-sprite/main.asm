* Two example parts select a pixel offset and write the sprite with the stack.
* Context sets up CG6, flips two screens and bounces a geometric test pattern.
*
* Tandy Color Computer Technical Reference Manual, PDF 13-15 and 31.
* Motorola MC6847 datasheet, PDF 18-19 and 21-22.
* Tepolt Assembly Language Programming for the CoCo3, PDF 29, 46 and 56-57.
* Motorola 6809 Programming Manual, sections 1.11.10, 3.2-3.4, 4.2.6.1.
* https://www.maddes.net/m6809pm/

        ifdef GIANT
        include "giant-code.inc"
        else
        ifdef WIDE
        include "wide-code.inc"
        else
        ifdef TALL
        include "tall-code.inc"
        else
        ifdef LARGE
        include "large-code.inc"
        else
        include "main-code.inc"
        endc
        endc
        endc
        endc
SCREEN_A equ $0400
SCREEN_B equ $2400
LEFT    equ 4
RIGHT   equ 123-WIDTH
BOTTOM  equ 192-HEIGHT

        org $1C01
* --- CONTEXT: initialise both pages and select CG6 at SCREEN_A.
start   sts entry_s          check the stack stays above the sprite data
        ldu #SCREEN_A
        lbsr clear_page
        ldu #SCREEN_B
        lbsr clear_page

* Set guards for the check. SCREEN_A starts at the BASIC text screen.
        lda #$A5
        sta SCREEN_B-1
        lda #$5A
        sta SCREEN_A+6144
        sta SCREEN_B+6144

        clr missed_fields
        lda #1
        sta page
        lda #$FF
        sta previous_y
        sta previous_y+1
        sta dx
        sta dy
        lda #LEFT+2
        sta xpos
        lda #2
        sta ypos

* SAM offsets F=2 and F=18 differ in F4. Both use SAM V=110.
        sta $FFC6
        sta $FFC9
        sta $FFCA
        sta $FFCC
        sta $FFCE
        sta $FFD0
        sta $FFD2
        sta $FFC0
        sta $FFC3
        sta $FFC5
        lda $FF22
        anda #%00000111
        ora #%11100000
        sta $FF22
* Poll the PIA field flag. Disable its IRQ. Start with the falling edge.
        lda $FF03
        anda #%11111100
        ora #%00000100
        sta $FF03
        bra work_start

* --- CONTEXT: switch to the new hidden page. Some builds wait for rising FS.
next_picture
        ifndef EARLY
        lda $FF03
        ora #2
        sta $FF03
        lda $FF02
rise    lda $FF03
        bpl rise
        anda #%11111101
        sta $FF03
        endc

        lda page
        eora #1
        sta page
        bsr advance

work_start
        lda $FF02                 clear the previous field flag
        bsr erase_exposed
        lbsr place_sprite
work_done
* Count work that has already missed a falling edge before it can flip.
        lda $FF03
        bpl fall
* The first frame starts at an arbitrary point in the field.
        ldd previous_y
        cmpa #$FF
        beq skip_count
        cmpb #$FF
        beq skip_count
        inc missed_fields
skip_count
        lda $FF02
fall    lda $FF03
        bpl fall
        tst page
        beq show_a
        sta $FFCF
        bra published
show_a  sta $FFCE
published
        bra next_picture

* --- CONTEXT: move one pixel on each axis. Reverse on reaching each limit.
advance lda xpos
        adda dx
        sta xpos
        cmpa #LEFT
        beq turn_x
        cmpa #RIGHT
        bne advance_y
turn_x  neg dx
advance_y
        lda ypos
        adda dy
        sta ypos
        beq turn_y
        cmpa #BOTTOM
        bne moved
turn_y  neg dy
moved   rts

* >>> EXAMPLE 1 of 2: select a prepared phase and keep the old page position.
* Each row has padding for a one-byte change in X on the same page.
* Copy the new rows over the old rows. Erase only rows outside the new Y range.
erase_exposed
        ldb page
        ldx #previous_y
        lda b,x
* Row 128 is valid. Only $FF marks a page with no old sprite.
        cmpa #$FF
        beq erase_done
        lda ypos
        suba b,x
        beq erase_done
        lslb
        ldx #previous_start
        ldu b,x
        tsta
        bpl clear_exposed
* A is -1 or -2. Locate the first abandoned row below the new sprite.
        leau (HEIGHT-1)*32,u
        nega
        cmpa #1
        beq clear_exposed
        leau -32,u
clear_exposed
        sta rows_left
        leau SPAN,u
        ldd #0
        ldx #0
        ldy #0
erase_next
        ERASE_ROW
        leau 32+SPAN,u
        dec rows_left
        bne erase_next
erase_done
        rts

place_sprite
        lda #32
        ldb ypos
        mul
        tst page
        beq draw_a
        addd #SCREEN_B-1
        bra draw_base
draw_a  addd #SCREEN_A-1
draw_base
        tfr d,x
        ldb xpos
        lsrb
        lsrb
        abx
        ldb page
        ldy #previous_y
        lda ypos
        sta b,y
        ldy #previous_start
        lslb
        stx b,y

        ldb xpos
        andb #3
        lslb
        ldy #sprite_table
        ldu b,y
* <<< END EXAMPLE

* >>> EXAMPLE 2 of 2: copy the prepared rows to the hidden screen.
* X is the start of the screen span. U is the prepared data for the phase.
        ifdef INDEXED
        ldy #HEIGHT
sprite_row
        DRAW_BATCH
        leay -1,y
        bne sprite_row
        rts
        else
* Use this burst only on a machine where no device can assert NMI.
* DP carries a pixel byte in each seven-byte transfer.
        pshs cc,dp
        orcc #$50
        sts saved_s
        leax SPAN,x
        tfr x,s
        lda #HEIGHT/BATCH_ROWS
        sta rows_left
sprite_row
        DRAW_BATCH
        dec rows_left
        lbne sprite_row
        lds saved_s
        puls cc,dp,pc
        endc
* <<< END EXAMPLE

* --- CONTEXT: clear a 6144-byte page at U before it becomes visible.
clear_page
        tfr u,d
        addd #6144
        tfr d,u
        lda #128
        sta rows_left
        ldd #0
        ldx #0
        ldy #0
clear_next
        pshu d,x,y
        pshu d,x,y
        pshu d,x,y
        pshu d,x,y
        pshu d,x,y
        pshu d,x,y
        pshu d,x,y
        pshu d,x,y
        dec rows_left
        bne clear_next
        rts

page    rmb 1
xpos    rmb 1
ypos    rmb 1
dx      rmb 1
dy      rmb 1
rows_left rmb 1
previous_y rmb 2
previous_start rmb 4
saved_s rmb 2
entry_s rmb 2
missed_fields rmb 1

code_end equ *-1
        org $4400
        ifdef GIANT
        include "giant-data.inc"
        else
        ifdef WIDE
        include "wide-data.inc"
        else
        ifdef TALL
        include "tall-data.inc"
        else
        ifdef LARGE
        include "large-data.inc"
        else
        include "main-data.inc"
        endc
        endc
        endc
        endc
last    equ *-1
        end start
