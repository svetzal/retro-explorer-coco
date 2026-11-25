# Write blocks with stack blasting

Use stack blasting to fill a buffer or copy groups of bytes on a 6809.
One stack instruction moves several registers and advances a pointer.
The [example][example] uses a stock 6809 on the standard NTSC CoCo 1, 2,
2B and 3 targets in the pinned XRoar.

## Know what the CPU moves

**Published behaviour.** A push decreases the pointer before each write.
A pull reads at the pointer before it increases the pointer. A push or pull
takes five cycles plus one cycle per byte. The processor fixes the order from
the register mask. The order in which you list the registers has no effect.
[Motorola manual, §4.2.6.1][stacking] [Appendices A and F][cpu]

For `PSHU D,X,Y`, the three words at the new `U` read as `D`, `X`, `Y`
in increasing address order. Each word has its high byte first. For
example, with `U=$2006`, `D=$1122`, `X=$3344`, and `Y=$5566`, the
six bytes at `$2000` become `11 22 33 44 55 66`. The new `U` is `$2000`.

Glen's article gives the fill and copy approach. Its comment thread gives a
conflicting example of word placement. Use Motorola's stacking diagram for
the order in memory. [Motorola manual][stacking] [Glen's Weblog][glen]

## Fill with the user stack

**Our adaptation.** Put the same word in `D`, `X` and `Y`. Point `U` one
byte past the buffer. Repeat `PSHU D,X,Y` until `U` reaches the start.
The example writes eight groups of six bytes before it checks the pointer.
Select a block size that divides the buffer, or write the remainder
separately. A wrong starting address can shift the entire fill by one byte.

This use leaves `S` available for interrupts and calls. Reserve `U` for the
fill while it runs. Preserve any registers that the caller still needs.
An interrupt handler that uses `U` must preserve it under your program's
calling convention. [Motorola manual, §§3.3–3.4 and 4.2.6.1][stacking]

Use this fill for a solid screen, a hidden page, or a run of identical
bytes. The same routine can clear temporary data or fill an app's work
buffer. Short runs can cost less with ordinary stores because those stores
need fewer setup instructions. Count the setup and any remainder for the
size you intend to write. [Motorola manual, Appendix F][timing]

## Copy a prepared block

**Published approach and our adaptation.** Glen shows a forward pull from
the source and a backward push to the destination. For a six-byte group,
use `PULU D,X,Y` followed by `PSHS D,X,Y`. Reverse the **groups** in the
source. Keep the six bytes inside each group in their usual order.
Use separate source and destination ranges. [Glen's Weblog][glen]

In the example, 32 pairs copy a band of 192 bytes. One burst erases the
old band. A second burst draws the band at its new position. The pattern
has distinct ends, so the check catches reversed groups and misplaced bytes.
A band uses full rows.

For a narrow sprite, skip the gap from one row to
the next. For an opaque sprite with holes, split each row into spans.
Clip the spans at the screen edges before you copy them.

### Keep control of the system stack

Borrow `S` only when no device can assert NMI. The processor uses `S`
for an interrupt, and software cannot mask NMI. [Motorola manual,
§§1.11.10 and 3.2–3.4][stacking]

Save the caller's condition codes. Mask IRQ and FIRQ. Save `S` before
pointing it at the destination. Keep calls, returns, and ROM services out
of the burst.

Restore `S` first. Restore the saved condition codes when
you return. The example stores the saved pointer in a fixed RAM slot.
That slot belongs to one call at a time.

If sound or another interrupt needs a short response, make shorter bursts
or keep `S` available.

For a copy with a live system stack, consider
`PULU D,X` with indexed stores through `Y`. This loads four bytes at a
time and advances the source pointer. The stores can follow a forward
destination. Compare the whole routine with a simple indexed copy for
your source layout. [Glen's Weblog][glen]

The article also patches the operand of an immediate `LDS`. Its listing
shows a three-cycle saving on that restore. That approach needs writable
code and an exclusive save slot. The example uses a RAM variable.
[Glen's Weblog][glen]

## Compare the costs

**Measured in the pinned XRoar.** Each run used the normal CPU clock.
Each fill wrote 48 bytes per loop. The counts start at the first instruction
of the routine and end before its return instruction.

| Operation | Bytes | 6809 cycles |
| --- | ---: | ---: |
| Fill with indexed stores | 6,144 | 25,475 |
| Fill with pushes | 6,144 | 12,303 |
| Copy one prepared band | 192 | 733 |

The push fill saves 13,172 cycles, about 52% of this indexed fill's time.
A faster indexed routine with fixed displacements could change the margin.
The block copy count includes saving and restoring `S`. It excludes
`PULS CC,PC`, which takes eight cycles. The copy has no indexed baseline
in this measurement.

**Derived.** The indexed loop uses 24 eight-cycle stores, a four-cycle
compare and a three-cycle branch, 128 times. Its setup adds three cycles.
The push loop uses eight eleven-cycle pushes, a five-cycle compare and a
three-cycle branch, 128 times. Its setup adds 15 cycles. The copy uses
32 pairs at 22 cycles per pair. Its setup and pointer restore add 29
cycles. [Motorola manual, Appendix F][timing]

### Repeat the measurement

Make a copy of the [example][example] in an ignored folder. In that copy,
save `CC` and mask IRQ and FIRQ before the call to `fill_screen`.
Restore `CC` after the call. The mask removes interrupt time from the
measurement.

For the fill, set `[check].checkpoint` in `coco.toml` to
`fill_screen`. Run `coco.py snapshot --video` for the copied example.
Repeat with `fill_done`. Save the first log before the second run.
Use the main and `indexed` builds. For the `band` build, use
`copy_band` and `copy_done`.

Read the tick count in each `COCO_CHECKPOINT` log line. Subtract the
first count from the second. The normal-rate runs used 16 master ticks
per CPU cycle. The tick differences were 407,600, 196,848 and 11,728
for the three rows of the table.

### Repeat the memory controls

Run each control on a separate copy of the example. Use
`coco.py check --target coco1` for that copy.

1. Increase both the initial `U` and the loop end comparison by one in
   the stack fill. The high guard byte must fail.
2. Exchange the first two bytes of `packed_band`. The comparison must
   report a different screen byte.
3. Replace the band's return with `LEAS 1,S` and `RTS`. The condition
   code check must fail because the routine leaves the masks set.

## Bounce a sprite

**Our adaptation.** The [bouncing sprite][sprite] tests a one-pixel move.
CG6 packs four pixels in a byte. Prepare four copies with the pixels shifted
by zero, one, two, or three positions. Use `x / 4` for the byte address and
`x AND 3` for the copy. Keep the top-to-bottom order of the rows.
Reverse the groups within each row for the stack copy.
[Motorola MC6847 data sheet, PDF 18–19][vdg]

The two pages have separate previous positions. Each page sees the sprite
two updates apart, so its byte address moves by at most one column.
Pad each row with one blank byte at both ends. The new draw clears the old
side on the overlapping rows. Clear only the old rows outside the new
height.

This works for one sprite on a flat background.
Use a saved or persistent background for scenery.

**Measured in the pinned XRoar.** The table gives the sixth erase and draw
on the stock 6809. It excludes position updates and the wait for field sync.
The rates are approximate picture updates per second.

| Build | Sprite | Cycles | CoCo 1, 2, 2B | CoCo 3 |
| --- | --- | ---: | ---: | ---: |
| Main | 64 × 64 | 5,049 | 60 | 60 |
| Large | 96 × 96 | 9,920 | 60 | 60 |
| Tall | 100 × 120 | 12,551 | 60 | 60 |
| Wide, early start | 116 × 115 | 14,147 | 60 | 60 |
| Wide, delayed start | 116 × 115 | 14,147 | 30 | 60 |
| Giant, early start | 100 × 132 | 13,789 | 60 | 60 |
| Indexed | 100 × 120 | 22,418 | 30 | 30 |

The indexed comparison uses unrolled loads and stores with fixed offsets.
It draws the same pixels as the tall build. The stack copy saves 44%
of its erase and draw time.

The wide builds use the same draw routine.
Starting at falling field sync gives the wide build more time on CoCo 1,
2 and 2B. This uses the end of the active picture. Check the same timing
before you use the early start with another video mode.
[Motorola MC6847 data sheet, PDF 22][vdg]

The wide build covers the most pixels in this test. Its four phases take
14,720 bytes. Its draw leaves less than 1 ms of a field for the rest of
the work. It has room for three horizontal steps. The giant build uses
14,784 bytes and gives 19 horizontal steps.

**Derived memory bound.** The four phases have 14,840 bytes after the
pointer table. For a width divisible by four, each row takes
`width / 4 + 3` bytes per phase. Check the heights that fit for each
width up to 116 pixels. The maximum area in this layout is 116 × 115.

The stack routine groups up to 32 rows in each loop. In the giant build,
that change saves 253 cycles over a four-row loop. The main build uses
fewer cycles and leaves more time for input, sound and game logic.

The [sprite check][sprite] compares both screens, the rendered frame and
the count of missed fields.

To time the draw again, make an ignored copy.
Set its checkpoint to `work_start`. Run `coco.py snapshot --frame 6 --video`.
Repeat with `work_done`. Subtract the logged `COCO_CHECKPOINT` ticks.
Divide by 16 for cycles.

For the frame rate, compare consecutive hits at `published`. To test the
checks, force phase zero or omit
`erase_exposed`. The first breaks alignment. The second leaves a trail.

## Study BOING's selective restore

**Disk inspection.** The examined Disk BASIC image contains `BOING.BIN`
with an entry at `$1200`. Its image SHA-256 starts with `42694cad376dfb5c`.
Robert Sitton's June 2026 report shows the warp-bubble demo. The local
binary reached its publish and span-restore addresses in the pinned XRoar
on an NTSC CoCo 3 with a 6809 and 512 KiB. [The CoCo Nation, episode 471][boing]

The disassembly shows two uses of the stack:

- The line loops at `$1683` and related addresses draw a word with an
  indexed store. They also push its screen address onto a list with
  `PSHU X`. At `$173E`, the restore code pulls two addresses at a time
  into `X` and `Y`. It copies the background words back to those
  addresses.
- The restore path at `$1811` uses the old bubble position for a source
  in the background and a destination in the back buffer. It saves
  `S` and jumps to `$3F5B`. The unrolled routine skips gaps with
  `LEAU` and `LEAS`. It pairs pulls and pushes for each span.
  The masks vary with the span length and sometimes include `DP`.
  At the end it jumps back to restore `S` and `DP`.

**Derived from the binary.** The restore from `$3F5B` to `$4229` uses 88
pull and push pairs. It transfers 502 bytes in one call. To repeat the count,
disassemble that range. Add the widths of the registers in each push mask.

The main loop changes which buffer it draws into and publishes at field
sync. The copy works on damaged regions. That saves transfers even if
another routine can copy a whole screen quickly. Separate the choice of
**which bytes to update** from the choice of **how to write them**.
See [animation and redraw](animation.md) and [moving objects](moving-objects.md).

**Proposed uses.** A game can restore a sprite's old spans from a clean
background. A demo can precompute spans for a logo or an effect that
moves over fixed art. An app can blank a pane or replace consecutive
cells in a text buffer. Measure the cost of preparing the data and
tracking changed regions as well as the writes.

## Sources and open questions

- Motorola, *MC6809-MC6809E Microprocessor Programming Manual* (1981),
  §4.2.6.1 and Appendices A and F. Read 24 November 2026. [Manual][cpu]
- Glen, *Optimizing 6809 Assembly Code: Part 3 – Stack Blasting and Self
  Modifying Code*, Glen's Weblog, 16 September 2017. Read 24 November
  2026. [Article][glen] [Archive][archive]
- L. Curtis Boyle, Mark Overholser and Rick Ulland, *The CoCo Nation News
  stories for Episode 471*, 27 June 2026. Read 24 November 2026.
  [Demo report][boing]
- [Stack blasting example][example] and its `coco.py check`. This check
  covers the exact bytes, guard bytes and rendered band positions on all
  four standard targets. It also checks the return from the draw routine.

Physical timings are open. Time the same routines on a stock machine to
compare them with the XRoar counts. The interrupt latency of a real game
with an active sound timer is also open. Check that game's timer deadlines
with the selected burst size. The BOING inspection establishes the role
of the two restore paths. Their share of BOING's frame time is open.

[example]: ../../examples/stack-blasting/README.md
[cpu]: https://www.maddes.net/m6809pm/
[stacking]: https://www.maddes.net/m6809pm/sections.htm#sec4_2_6_1
[timing]: https://www.maddes.net/m6809pm/appendix_f.htm
[glen]: https://nowhereman999.wordpress.com/2017/09/16/optimizing-6809-assembly-code-part-3-stack-blasting-and-self-modifying-code/
[boing]: https://thecoconation.com/the-coco-nation-news-stories-for-episode-471-june-27-2026-june-20-26/
[archive]: https://web.archive.org/web/20251206165214/https://nowhereman999.wordpress.com/2017/09/16/optimizing-6809-assembly-code-part-3-stack-blasting-and-self-modifying-code/
[sprite]: ../../examples/bouncing-sprite/README.md
[vdg]: <https://colorcomputerarchive.com/repo/Documents/Datasheets/MC6847%20MOS%20Video%20Display%20Generator%20(Motorola).pdf>
