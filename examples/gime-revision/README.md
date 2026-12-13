# Find out which GIME a CoCo 3 has

This example tells a program whether the CoCo 3 has the 1986 or the 1987 GIME.
The two revisions add a different number to the timer value. A subroutine uses
this difference and returns the number: 2 for the 1986 GIME, 1 for the 1987
GIME.

The example does not do these things:

- check that the computer is a CoCo 3
- find the CPU type, the RAM size or the video standard
- read a version number, because our sources show none

The context prints the name and the count, then returns to BASIC.

**This method is not tested on a real machine.** It depends on one published
source. XRoar obeys the same source, so the check cannot prove the difference.

## Know the two results

The example loads the timer with 1. The timer counts lines, so it ends every 3
lines or every 2 lines. The subroutine counts how many times it ends in one
field:

| GIME | Added to the timer value (B) | Lines in one timer period | Events in one field (A) |
| --- | --- | --- | --- |
| 1986 | 2 | 3 | About 87 |
| 1987 | 1 | 2 | About 131 |

The limit between the results is 117. By our calculation, a 50 Hz machine gives
about 105 or 157 events, so the same limit applies. We did not test that.

Use the result when the exact timer period is important:

```text
timer value = counts that you want - B
```

For example, [timer music](../timer-music/README.md) needs 472 counts. That is
470 on the 1986 GIME and 471 on the 1987 GIME. Without the correction, its tune
is 3.7 cents higher on the 1987 GIME. Most programs can ignore that.

Other ways to find the revision:

- Read the marks on the chip. For this, open the computer.
- Ask the user of your program.

## Find the revision

The example is the one `>>> EXAMPLE` part of [main.asm](main.asm), the
subroutine `find_gime`. Call it before you start your own interrupts. It uses
the registers A and B, and masks interrupts for up to 33 ms.

1. Save CC and mask the interrupts.
2. Write `$EE` to `$FF90`. This is BASIC's value `$CE` with IEN (bit 5) set.
   Clear `$FF91`, so that the timer counts lines.
3. Write `$28` to `$FF92` to select the timer and the vertical border.
4. Write 1 to `$FF95`, then 0 to `$FF94`. Use this order. The write to `$FF94`
   starts the timer with the value that `$FF95` has at that time.
5. Read `$FF92` until bit 3 shows the start of a field.
6. Read `$FF92` until bit 3 shows the next field. Count each time that bit 5 is
   set.
7. Put back the values that BASIC uses. If your program uses other values in
   `$FF90` to `$FF95`, change this step.

The count starts and stops at the same point of a field. Thus the result does
not depend on the CPU or on its clock.

## See and check the result

Start the commands in the starter folder. Close XRoar to stop.

```sh
# 1986 GIME
uv run python scripts/coco.py run examples/gime-revision
# 1987 GIME
uv run python scripts/coco.py run examples/gime-revision --target coco3-1987
```

To check both revisions, each with a 6809 and a 6309, use this command:

```sh
uv run python scripts/coco.py check examples/gime-revision
```

The check compares these items with [expected.py](expected.py):

- The count. It must be within 1 of the calculated value.
- The value that the subroutine returns.
- The text on the screen.

A negative control in `scripts/coco_spec.py` writes `$FF94` before `$FF95`.
BASIC leaves `$FF` in `$FF95`, so the first period is 257 lines, and the check
fails.

## Test a real machine

This command makes a disk image and prints its path:

```sh
uv run python scripts/coco.py disk examples/gime-revision --target coco3-1986
```

The program is the same for each CPU and each GIME. Use the image in drive 0
and reset the computer. Then type `LOADM"GIMEID":EXEC`.

- A count near 87 or 131 supports the source. The name is probably correct.
- A different count means that this method does not work on that machine. Do
  not use the name.

Compare the result with the marks on the chip, if you can. That result would
answer the open question in the
[GIME graphics guide](../../guidance/techniques/gime-graphics.md#open-questions).

## Sources

- John Kowalski, *GIME register reference*, `$FF94`–`$FF95`
  (`sock-gime-registers`): the value 1 counts as 3 on the 1986 GIME and as 2
  on the 1987 GIME. A write to `$FF94` starts the timer, and a write to `$FF95`
  does not. This is the report of one person.

- Tandy, *Color Computer 3 Service Manual*:
  - PDF 9: a line is 63.5 µs and a field is 16.667 ms.
  - PDF 11: the bits of `$FF90`, `$FF91` and `$FF92`.

- Tepolt, *Assembly Language Programming for the CoCo3*:
  - PDF 50: a read of `$FF92` shows the sources and releases the request.
  - PDF 56–57: BASIC sets the timer to `$FFF` and Init0 to `$CE`.

- *Color Basic Unravelled II*, PDF 27: the character output call at `$A002`.
  This is for the context.
