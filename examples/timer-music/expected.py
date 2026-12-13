"""Independent model of the two-voice tune: phases, screen cells, free CPU time and sound.

Written from the requirements in README.md and the cited sources, not from the
assembly or tune.asm. Functions take the build variant: "" (fast CPU clock),
"slow-clock", "native" (6309 native mode) or "native-copy" (native mode, with TFM in
the main loop). All must give the same samples; only the free CPU time differs.
"""

import numpy as np

# The tune as (MIDI note, length in eighth notes), written a second time by hand.
# MIDI note 69 is A4, 440 Hz.
UPPER = [
    *[(74, 2), (67, 1), (69, 1), (71, 1), (72, 1), (74, 2), (67, 2), (67, 2)],
    *[(76, 2), (72, 1), (74, 1), (76, 1), (78, 1), (79, 2), (67, 2), (67, 2)],
    *[(72, 2), (74, 1), (72, 1), (71, 1), (69, 1), (71, 2), (72, 1), (71, 1), (69, 1), (67, 1)],
    *[(66, 2), (67, 1), (69, 1), (71, 1), (67, 1), (69, 6)],
    *[(74, 2), (67, 1), (69, 1), (71, 1), (72, 1), (74, 2), (67, 2), (67, 2)],
    *[(76, 2), (72, 1), (74, 1), (76, 1), (78, 1), (79, 2), (67, 2), (67, 2)],
    *[(72, 2), (74, 1), (72, 1), (71, 1), (69, 1), (71, 2), (72, 1), (71, 1), (69, 1), (67, 1)],
    *[(69, 2), (71, 1), (69, 1), (67, 1), (66, 1), (67, 6)],
]
LOWER = [
    *[(55, 4), (57, 2), (59, 6), (60, 6), (59, 6), (57, 6), (55, 6)],
    *[(62, 2), (59, 2), (55, 2), (62, 2), (50, 1), (60, 1), (59, 1), (57, 1)],
    *[(59, 4), (57, 2), (55, 2), (59, 2), (55, 2), (60, 6)],
    *[(59, 2), (60, 1), (59, 1), (57, 1), (55, 1), (57, 4), (54, 2), (55, 4), (59, 2)],
    *[(60, 2), (62, 2), (50, 2), (55, 4), (43, 2)],
]
ROWS_PER_EIGHTH = 5  # the last row of each note is silent
SAMPLES_PER_ROW = 380

# With TINS set, the timer counts 4 ticks of 14,318,180 Hz (279.365 ns). It counts the
# reload value plus 2 on the 1986 GIME, or plus 1 on the 1987 GIME (Kowalski, GIME
# register reference, $FF91 and $FF94-$FF95).
TICK_HZ = 14_318_180
RELOAD = 470
EXTRA_COUNTS = {"coco3-1986": 2, "coco3-1987": 1, "coco3-6309": 2}
TUNED_FOR = "coco3-1986"
# One CPU cycle is 8 ticks at the fast clock and 16 at the slow clock
# (Tepolt, PDF 62: the fast clock doubles the speed).
FAST_TICKS, SLOW_TICKS = 8, 16


def ticks_per_cycle(variant: str) -> int:
    return SLOW_TICKS if variant == "slow-clock" else FAST_TICKS


# Handler cycles from Leventhal, Appendix C, PDF 553-555, plus 3 for JMP direct and 10
# for the FIRQ entry. No source in this starter gives the 10 for the 6809: this check
# measures it. The 6309 Book, PDF 212, gives 10 for the 6309.
USUAL, HALF_ROW, NEW_ROW = 76, 91, 139
# The main loop: LEAY 5, CMPX 6, BEQ 3. Drawing a cell: STY 7, STA 6, LDX 5, CMPX 4,
# BNE 3, LDY 4, BRA 3.
LOOP_CYCLES, DRAW_CYCLES = 14, 32
# The same instructions in native mode (HD63B09EP Technical Reference Guide, PDF 20-34).
NATIVE_USUAL, NATIVE_HALF_ROW, NATIVE_NEW_ROW = 65, 78, 119
NATIVE_LOOP_CYCLES, NATIVE_DRAW_CYCLES = 12, 29
# The TFM copy: PSHS 8, LDB 4, STB 4, LDX 3, LDY 4, LDW 4, TFM 6 + 3n, PULS 8.
BLOCK = 2048
TFM_CYCLES = 6 + 3 * BLOCK
COPY_LOOP_CYCLES = 35 + TFM_CYCLES + NATIVE_LOOP_CYCLES
COPY_DRAW_CYCLES = NATIVE_DRAW_CYCLES - 4
# An interrupt makes TFM read its last byte again (the same guide, PDF 12): 1 cycle.
# We deduce that it also starts again, 6 cycles. This check measures the sum.
TFM_RESUME_CYCLES = 7
COPY_PASS_TOLERANCE = 2
PASS_TOLERANCE = 3

# At reset, BASIC maps the executive pages $38-$3F (Tepolt, PDF 56). On this
# 128 KiB machine they occupy the upper 64 KiB of the RAM snapshot.
RAM_BASE = 0x10000
MIN_CORRELATION = 0.97
MIN_AC_RMS = 0.01


def sample_hz(target: str) -> float:
    return TICK_HZ / 4 / (RELOAD + EXTRA_COUNTS[target])


def row_steps(notes: list[tuple[int, int]]) -> list[int]:
    rows = []
    for midi, eighths in notes:
        hertz = 440 * 2 ** ((midi - 69) / 12)
        sounding = eighths * ROWS_PER_EIGHTH - 1
        rows += [round(hertz / sample_hz(TUNED_FOR) * 65536)] * sounding + [0]
    return rows


STEPS = np.array([row_steps(UPPER), row_steps(LOWER)])
ROWS = STEPS.shape[1]


def phases(count: int) -> np.ndarray:
    """Both phases after each of `count` samples. Sample 0 loads row 0, so it adds nothing."""
    row = (np.arange(count) - 1) // SAMPLES_PER_ROW
    steps = STEPS[:, row % ROWS] * (np.arange(count) > 0)
    return np.cumsum(steps, axis=1) % 65536


def expected_screen(frame: int, variant: str) -> bytes:
    """The context: one filled cell for each row, $AF in the first pass and $9F in the next."""
    screen = bytearray(b"\x60" * 512)
    for row in range(frame):
        screen[row % ROWS] = 0x9F if row // ROWS % 2 else 0xAF
    return bytes(screen)


def verify_ram(data: bytes, symbols: dict[str, int], frame: int, variant: str, target: str) -> None:
    """The tune's place, both phases after every sample so far, and the free CPU time."""
    ram = data[RAM_BASE:]

    def word(address: int) -> int:
        return int.from_bytes(ram[address : address + 2], "big")

    if symbols["tune_end"] - symbols["tune"] != 4 * ROWS:
        raise ValueError(f"The tune does not have {ROWS} rows.")
    half = SAMPLES_PER_ROW // 2
    in_row = half - ram[symbols["count"]] + (half if ram[symbols["half"]] else 0)
    samples = 1 + (frame - 1) * SAMPLES_PER_ROW + in_row
    expected = [int(phase) for phase in phases(samples)[:, -1]]
    actual = [word(symbols["phase1"] + 1), word(symbols["phase2"] + 1)]
    if actual != expected:
        raise ValueError(f"Row {frame}: the phases are {actual}, expected {expected}.")

    counted = word(symbols["passes"])
    period = (RELOAD + EXTRA_COUNTS[target]) * 4 / ticks_per_cycle(variant)
    if variant == "native-copy":
        verify_block(ram, symbols, counted, frame)
        passes, tolerance = copy_passes(samples, frame, period), COPY_PASS_TOLERANCE
    else:
        passes, tolerance = passes_in_a_row(variant, period), PASS_TOLERANCE
    if abs(counted - passes) > tolerance:
        raise ValueError(
            f"Row {frame}: the main loop made {counted} passes, expected {passes:.0f}."
        )


def handler_cycles(native: bool) -> int:
    """All the interrupts of one row."""
    if native:
        return 378 * NATIVE_USUAL + NATIVE_HALF_ROW + NATIVE_NEW_ROW
    return 378 * USUAL + HALF_ROW + NEW_ROW


def passes_in_a_row(variant: str, period: float) -> float:
    native = variant == "native"
    loop, draw = (NATIVE_LOOP_CYCLES, NATIVE_DRAW_CYCLES) if native else (LOOP_CYCLES, DRAW_CYCLES)
    return (period * SAMPLES_PER_ROW - handler_cycles(native) - draw) / loop


def copy_passes(samples: int, rows: int, period: float) -> float:
    """All passes since the start. Nearly every interrupt comes during a TFM."""
    resume = TFM_RESUME_CYCLES * TFM_CYCLES / COPY_LOOP_CYCLES
    free = samples * (period - handler_cycles(native=True) / SAMPLES_PER_ROW - resume)
    return (free - rows * COPY_DRAW_CYCLES) / COPY_LOOP_CYCLES


def verify_block(ram: bytes, symbols: dict[str, int], passes: int, frame: int) -> None:
    """Each pass moves the whole block by one byte, so one lost byte never goes away."""
    first = [i % 251 for i in range(BLOCK)]
    turn = passes % BLOCK
    if ram[symbols["block"] :][:BLOCK] != bytes(first[turn:] + first[:turn]):
        raise ValueError(f"Row {frame}: the block is wrong after {passes} TFM copies.")


def correlation(sound, frame: int, target: str, latest: float) -> float:
    """Compare the mixer output with the model's DAC values, at the model's sample times.

    The model has no free pitch or tempo: only the end of the recording can move, up to
    `latest` seconds. A wrong note, rate or row length puts the two signals out of step.
    """
    rate = sample_hz(target)
    seconds = min(1.5, (frame - 1) * SAMPLES_PER_ROW / rate)
    count = int(seconds * sound.rate)
    end = 1 + (frame - 1) * SAMPLES_PER_ROW
    values = phases(end + SAMPLES_PER_ROW) >> 8
    dac = (values.sum(axis=0) // 2 & 0xFC).astype(float)
    tail = sound.samples[-count:].astype(float)
    best = 0.0
    for shift in np.arange(-0.002, latest, 1 / sound.rate / 2):
        times = end / rate + shift - np.arange(count, 0, -1) / sound.rate
        model = dac[np.clip((times * rate).astype(int), 0, len(dac) - 1)]
        best = max(best, float(np.corrcoef(model, tail)[0, 1]))
    return best


def verify_sound(sound, frame: int, variant: str, target: str) -> dict[str, float]:
    """XRoar's mixer output is the tune, at the pitch and the tempo of the timer."""
    rms = float(np.std(sound.samples[-sound.rate // 25 :].astype(float) / 32768))
    if rms < MIN_AC_RMS:
        raise ValueError(f"Row {frame}: no tone in the mixer output (AC RMS {rms:.5f}).")
    # The main loop sees a new row only after a TFM, up to 5 ms late.
    match = correlation(sound, frame, target, 0.007 if variant == "native-copy" else 0.002)
    if match < MIN_CORRELATION:
        raise ValueError(
            f"Row {frame}: the mixer output does not follow the tune (correlation {match:.3f})."
        )
    return {"row": frame, "correlation": round(match, 4), "ac_rms": round(rms, 4)}
