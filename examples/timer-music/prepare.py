"""Write tune.asm for main.asm from the notes in tune.txt.

scripts/coco.py calls prepare(output) before assembling, because coco.toml names
this file. Each row of the tune holds two 16-bit phase steps, so the interrupt
handler needs no note table.
"""

from pathlib import Path

HERE = Path(__file__).resolve().parent

# The sample rate: the timer counts RELOAD + 2 periods of 279.365 ns on the 1986
# GIME (Kowalski, GIME register reference, $FF94-$FF95). RELOAD is in main.asm.
RELOAD = 470
SAMPLE_HZ = 14_318_180 / 4 / (RELOAD + 2)
ROWS_PER_EIGHTH = 5
SEMITONES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
REST = 0


def phase_step(name: str) -> int:
    """The 16-bit phase step of a note in equal temperament, with A4 = 440 Hz."""
    semitone = SEMITONES[name[0]] + name.count("#") + 12 * int(name[-1])
    hertz = 440 * 2 ** ((semitone - 57) / 12)
    return round(hertz * 65536 / SAMPLE_HZ)


def voice_rows(notes: str) -> list[int]:
    """One step for each row. The last row of a note is silent, so repeats are heard."""
    rows = []
    for note in notes.split():
        name, length = note.split(":")
        rows += [phase_step(name)] * (int(length) * ROWS_PER_EIGHTH - 1) + [REST]
    return rows


def tune_rows(text: str) -> list[tuple[int, int]]:
    rows = []
    for line in text.splitlines():
        if line and not line.startswith("# "):
            upper, lower = (voice_rows(part) for part in line.split("/"))
            rows += zip(upper, lower, strict=True)
    return rows


def prepare(output: Path) -> None:
    rows = tune_rows((HERE / "tune.txt").read_text())
    lines = (f"        fdb {upper},{lower}\n" for upper, lower in rows)
    (output / "tune.asm").write_text("".join(lines))
