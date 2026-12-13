# Play a two-voice tune from a timer interrupt

This example plays a tune with two sawtooth voices on the CoCo 3. The FIRQ
handler of the GIME timer makes every sample and also reads the tune. The main
loop is free to draw, and the music continues while it draws.

The example does not do these things:

- run on a CoCo 1 or CoCo 2, which have no GIME timer
- read input
- mix in sound effects, or change the volume or the waveform
- use bank switching
- return to BASIC

The context fills one cell of the text screen for each row of the tune. It
also counts the passes of the main loop, to measure the free CPU time.

The method is from Simon Jonassen's player. The owner of this starter gave us
the 4-page PDF that describes it. The program and the tune here are our own
version. For one steady tone, read [timer sound](../timer-sound/README.md).

## Choose the CPU clock

| Variant | CPU clock | Cycles in one sample period | CPU time of the handler | Free for the main loop |
| --- | --- | --- | --- | --- |
| (default) | Fast, 1.79 MHz | 236 | 32.3% | 67.7% |
| `slow-clock` | Slow, 0.89 MHz | 118 | 64.6% | 35.4% |

- Both play the same samples at 7,584 Hz. Use the fast clock for a game.
- Use the slow clock only when other code needs it, such as BASIC's cassette
  and serial routines.
- On the 1987 GIME the period is one count shorter: 235.5 or 117.75 cycles.
  The tune is 3.7 cents higher and 0.2% faster.

These are the settings that you can change:

| Setting | Place | Value here | Effect |
| --- | --- | --- | --- |
| `RELOAD` | `main.asm` and `prepare.py` | 470 | A smaller value gives a higher sample rate and more CPU time for the handler. |
| `HALFROW` | `main.asm` | 190 | The samples in half a row. A row is 380 samples, or 50 ms. |
| `ROWS_PER_EIGHTH` | `prepare.py` | 5 | The rows in an eighth note. |

```text
sample rate in Hz = 14,318,180 / 4 / (RELOAD + 2)
phase step        = note in Hz * 65,536 / sample rate
```

The player has 72 bytes of code and data. Each row of the tune has 4 bytes, so the
music uses 80 bytes each second. This tune has 480 rows: 1,920 bytes for 24
seconds. A rest is the step 0, which stops the phase of that voice.

## Start the music

The example is the three `>>> EXAMPLE` parts of [main.asm](main.asm):

1. At `player`, put the handler and its variables in one page. The direct page
   register points to this page.
   1. The two phases, the two steps and the saved registers are immediate
      operands inside the instructions. The handler changes its own code. An
      immediate operand is faster to read than a variable.
   2. Read `$FF93` first to release the request.
   3. Add each step to its phase. Add the two high bytes. `RORA` divides the
      sum by 2 and includes the carry, so the sum cannot overflow.
   4. Write the result to `$FF20`. Only then count the samples. The time from
      the interrupt request to the DAC write is thus the same for each path.
   5. After 380 samples, load two new steps from the tune.

2. At `start`, set up the sound, the CPU clock and the direct page.
   1. Mask the interrupts.
   2. Select the DAC in the audio mux and enable the sound.
   3. Turn off the PIA FIRQ sources. BASIC leaves the cartridge source on.
   4. Write to `$FFD9` to select the fast CPU clock.
   5. Load DP with the page of the player.

3. Start the timer interrupt.
   1. Write `JMP <handler` to `$FEF4`. The direct form takes 3 cycles.
   2. Write `$DE` to `$FF90` and `$20` to `$FF91` and `$FF93`.
   3. Write the reload value to `$FF94` and `$FF95`.
   4. Unmask FIRQ.

Obey these rules in your program:

- Do not change DP while the music plays. The jump at `$FEF4` uses DP.
- Do not mask FIRQ for longer than one sample period. The music loses samples.
- Do not write to `$FF20` in the main loop. Do not change the audio mux.
- Do not use the RS-232 port. The handler also writes bit 1 of `$FF20`, which
  is the RS-232 output. An `ANDA #$FC` before the write keeps that bit at 0
  and costs 2 cycles.
- Keep the pages of the handler and the tune in the memory map.

To play your own tune, write the notes in [tune.txt](tune.txt).
[prepare.py](prepare.py) changes them into steps at each build. The other parts
of `main.asm` are context.

The main loop compares the operand at `row` with its last value. Thus it knows
when a new row starts, and the handler needs no other signal.

## Hear and check each variation

Start the commands in the starter folder. Close XRoar to stop the program.

```sh
# Fast CPU clock
uv run python scripts/coco.py run examples/timer-music
# Slow CPU clock
uv run python scripts/coco.py run examples/timer-music --variant slow-clock
```

Add `--target coco3-1987` to a command to use the 1987 GIME.

To check both variations on both GIME revisions, use this command:

```sh
uv run python scripts/coco.py check examples/timer-music
```

The check takes a snapshot at rows 2, 41 and 482. Row 482 is in the second
pass of the tune. It compares these items with [expected.py](expected.py),
which holds the notes a second time:

- Both phases. They must agree with the sum of all steps from the first
  sample.
- The passes of the main loop in one row. They must agree with the cycles that
  the handler leaves free. The tolerance is 3 passes, or 0.11 cycles for each
  interrupt.
- XRoar's mixer output. The last 1.5 seconds must follow the calculated DAC
  values with a correlation of at least 0.97. A timer period that is wrong by
  one count gives less than 0.3 at rows 41 and 482.
- The 512 cells of the screen, for the context.

Three negative controls in `scripts/coco_spec.py` change a copy of the example:

| Change | Result |
| --- | --- |
| Read `$FF93` at the end of the handler | The fast build passes. The slow build loses one sample on each row, and the check fails. |
| Use `LSRA` in place of `RORA` | The phases and the timing pass. The sound check fails. |
| Reload value 471 | The check fails: the timing is wrong. |

The check does not measure the time of each DAC write. The CPU completes its
current instruction before it accepts an interrupt. Thus a long instruction in
the main loop can move a sample by its length.

The mixer output is XRoar's digital signal before the host audio driver. The
check does not prove the sound on a television or a physical CoCo.

## Sources

Read these pages before you change a register value.
Use [reference lookup](../../guidance/starter/references.md) to get them.
The [sound guide](../../guidance/techniques/sound.md) gives the source links.

- Simon Jonassen (player) and DYA (music), "CoCo 3 6809 GIME FIRQ Dual-Voice
  Synthesizer", a 4-page PDF, no date, read 13 December 2026. We know no public
  address for it. It gives the method. The
  [sound guide](../../guidance/techniques/sound.md#play-a-tune-from-the-timer-interrupt)
  lists the points where our measurements differ from it.

- Tepolt, *Assembly Language Programming for the CoCo3*:
  - PDF 47–48: FIRQ pushes only CC and PC, and leads to `$FEF4`.
  - PDF 49–51: the bits that enable the timer FIRQ. A read of FIRQEN releases
    the request.
  - PDF 52–53: the order of the setup steps. A slow handler can lose
    interrupts.
  - PDF 55–57: BASIC's map, the jump table in RAM, and Init0 `$CE`.
  - PDF 62: the CPU clock, and the BASIC routines that need the slow clock.

- Tandy, *Color Computer 3 Service Manual*, PDF 9–12: the PIA bits, the DAC,
  the RS-232 output, and `$FF90` to `$FF95`.

- *Color Basic Unravelled II*, PDF 27: BASIC writes `$37` to `$FF23` and makes
  bits 7–1 of `$FF20` outputs.

- Tandy, *Color Computer Technical Reference Manual*, PDF 28–29: a screen byte
  with bit 7 set is a block of four elements and a color. This is for the
  context.

- Leventhal, *6809 Assembly Language Programming*, Appendix C, PDF 553–555:
  the cycle counts.

- *HD63B09EP Technical Reference Guide*, PDF 12: IRQ and FIRQ occur only after
  the current instruction.

- John Kowalski, *GIME register reference*, `$FF91` and `$FF94`–`$FF95`:
  279.365 ns for each count, and the period on each GIME revision.

- Christian Petzold, Minuet in G major, BWV Anh. 114, bars 1–16. We wrote the
  notes from memory.

Only the check establishes that the FIRQ entry takes 10 cycles in the pinned
XRoar. A different value changes the count of the main loop.
