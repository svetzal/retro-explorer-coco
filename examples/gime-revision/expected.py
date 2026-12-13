"""Independent model of the GIME test: the events in one field and the printed result.

Written from the cited sources, not from the assembly.
"""

# A line is 63.5 us and a field is 16.667 ms (Tandy, CoCo 3 Service Manual, PDF 9).
LINES_PER_FIELD = 16_667 / 63.5
# The counts that each GIME adds to the timer value (Kowalski, GIME register reference,
# $FF94-$FF95).
ADDED_COUNTS = {"1986": 2, "1987": 1}
TIMER_VALUE = 1
# The field can start at any point of a timer period.
TOLERANCE = 1

# At reset, BASIC maps the executive pages $38-$3F (Tepolt, PDF 56). On this
# 128 KiB machine they occupy the upper 64 KiB of the RAM snapshot.
RAM_BASE = 0x10000
TEXT_SCREEN = range(RAM_BASE + 0x400, RAM_BASE + 0x600)


def screen_code(character: str) -> int:
    """Upper-case text and digits as BASIC stores them: bit 6 set, bits 5-0 of ASCII."""
    return 0x40 | ord(character) & 0x3F


def verify_ram(data: bytes, symbols: dict[str, int], frame: int, target: str) -> None:
    year = next(year for year in ADDED_COUNTS if year in target)
    added = ADDED_COUNTS[year]
    count = data[RAM_BASE + symbols["count"]]
    expected = LINES_PER_FIELD / (TIMER_VALUE + added)
    if abs(count - expected) > TOLERANCE:
        raise ValueError(f"{count} timer events in a field, expected {expected:.0f}.")
    if data[RAM_BASE + symbols["offset"]] != added:
        raise ValueError(f"The result is not {added} for the {year} GIME.")
    line = bytes(screen_code(c) for c in f"{year} GIME, COUNT {count:03}")
    if line not in data[TEXT_SCREEN.start : TEXT_SCREEN.stop]:
        raise ValueError("The text screen does not show the result.")
