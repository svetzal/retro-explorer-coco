"""Model the fill and the moving band in display order."""

import numpy as np
from graphics import XROAR, XROAR_COCO3, VdgColour

SCREEN = 0x2400
ROWS, BYTES_PER_ROW = 192, 32
PALETTE_ORDER = (VdgColour.GREEN, VdgColour.YELLOW, VdgColour.BLUE, VdgColour.RED)


def picture(frame: int, variant: str) -> bytes:
    """The fill is blue. The band takes six rows on a green screen."""
    size = ROWS * BYTES_PER_ROW
    if variant != "band":
        return bytes([0xAA]) * size
    top_row = 60 if frame % 2 else 122
    # From left to right, each group of four pixels takes one colour code.
    first = (1, 3, 2, 3, 1, 0)
    last = (3, 2, 1, 2, 0, 3)
    colours = first + (2,) * 90 + (1,) * 90 + last
    band = bytes(colour * 0x55 for colour in colours)
    start = top_row * BYTES_PER_ROW
    return bytes(start) + band + bytes(size - start - len(band))


def verify_ram(ram: bytes, symbols: dict[str, int], frame: int, variant: str, target: str) -> None:
    """Compare all 6144 bytes and the two guard bytes."""
    # Tepolt PDF 29 and 56: BASIC's map on a 128 KiB CoCo 3.
    offset = 0x10000 if target == "coco3" else 0
    at = SCREEN + offset
    if variant == "band":
        saved = offset + symbols["s_before"]
        restored = offset + symbols["s_after"]
        flags = offset + symbols["cc_after_before"]
        if ram[saved : saved + 2] != ram[restored : restored + 2]:
            raise ValueError("The copy changed the system stack pointer.")
        if ram[flags] != ram[flags + 1]:
            raise ValueError("The copy changed the caller's condition codes.")
    expected = picture(frame, variant)
    if ram[at - 1] != 0xA5 or ram[at + len(expected)] != 0x5A:
        raise ValueError("A write crossed the edge of the screen.")
    actual = ram[at : at + len(expected)]
    if actual != expected:
        index = next(
            i for i, pair in enumerate(zip(actual, expected, strict=True)) if pair[0] != pair[1]
        )
        raise ValueError(
            f"Screen byte ${SCREEN + index:04X}: expected ${expected[index]:02X}, got ${actual[index]:02X}."
        )


def expected_frame(frame: int, variant: str, target: str) -> np.ndarray:
    """Each CG6 byte in this picture contains four pixels of the same colour."""
    palette = XROAR_COCO3 if target == "coco3" else XROAR
    rgb = np.array([palette.rgb(colour, 0) for colour in PALETTE_ORDER], dtype=np.uint8)
    codes = np.frombuffer(picture(frame, variant), dtype=np.uint8) & 3
    return np.repeat(rgb[codes].reshape(ROWS, BYTES_PER_ROW, 3), 16, axis=1)
