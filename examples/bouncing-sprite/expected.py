"""Model the sprite in pixel coordinates before converting to CG6."""

import numpy as np
from graphics import XROAR, XROAR_COCO3, VdgColour

SIZES = {
    "": (64, 64),
    "large": (96, 96),
    "tall": (100, 120),
    "indexed": (100, 120),
    "wide": (116, 115),
    "wide-delayed": (116, 115),
    "giant": (100, 132),
}
CODES = (VdgColour.GREEN, VdgColour.YELLOW, VdgColour.BLUE, VdgColour.RED)
PAGES = (0x0400, 0x2400)


def bounce(frame: int, travel: int) -> int:
    """Start two pixels from the lower limit and move toward it."""
    return abs((travel + 3 - frame) % (2 * travel) - travel)


def position(frame: int, variant: str) -> tuple[int, int]:
    width, height = SIZES[variant]
    return (4 + bounce(frame, 119 - width), bounce(frame, 192 - height))


def picture(frame: int, variant: str) -> np.ndarray:
    screen = np.zeros((192, 128), dtype=np.uint8)
    if frame == 0:
        return screen
    width, height = SIZES[variant]
    columns, rows = np.meshgrid(np.arange(width), np.arange(height))
    edge = np.minimum.reduce((columns, width - 1 - columns, rows, height - 1 - rows))
    bevel = np.minimum(columns, width - 1 - columns) + np.minimum(rows, height - 1 - rows)
    chevrons = np.array((2, 2, 3, 1), dtype=np.uint8)
    pixels = chevrons[((columns + 2 * rows) // 6) % 4]
    pixels[(edge < 6) | (bevel < 16)] = 1
    pixels[(edge < 3) | (bevel < 12)] = 3
    pixels[bevel < 8] = 0
    left, top = position(frame, variant)
    screen[top : top + height, left : left + width] = pixels
    return screen


def verify_ram(ram: bytes, symbols: dict[str, int], frame: int, variant: str, target: str) -> None:
    # Tepolt PDF 29 and 56: offset of BASIC's map on the 128 KiB CoCo 3.
    offset = 0x10000 if target == "coco3" else 0
    at = offset + symbols["entry_s"]
    stack = int.from_bytes(ram[at : at + 2], "big")
    if stack - symbols["last"] < 128:
        raise ValueError("The sprite data leaves fewer than 128 bytes below the entry stack.")
    for page, base in enumerate(PAGES):
        shown_frame = frame if page == frame % 2 else frame - 1
        at = base + offset
        packing = np.array([64, 16, 4, 1], dtype=np.uint8)
        expected = (picture(shown_frame, variant).reshape(192, 32, 4) @ packing).tobytes()
        if ram[at : at + 6144] != expected:
            index = next(
                i
                for i, (a, b) in enumerate(zip(ram[at : at + 6144], expected, strict=True))
                if a != b
            )
            raise ValueError(
                f"Page ${base:04X}, frame {shown_frame}: wrong byte at ${base + index:04X}."
            )
        if ram[at + 6144] != 0x5A or (page == 1 and ram[at - 1] != 0xA5):
            raise ValueError(f"A write crossed the edge of page ${base:04X}.")
    missed = ram[offset + symbols["missed_fields"]]
    fits_field = variant != "indexed" and (variant != "wide-delayed" or target == "coco3")
    if fits_field and missed:
        raise ValueError(f"The renderer missed {missed} fields by picture {frame}.")
    if not fits_field and frame == 6 and missed < 3:
        raise ValueError("The timing comparison did not miss its expected fields.")
    left, top = position(frame, variant)
    if ram[offset + symbols["xpos"]] != left or ram[offset + symbols["ypos"]] != top:
        raise ValueError(f"The sprite did not reach ({left}, {top}).")


def expected_frame(frame: int, variant: str, target: str) -> np.ndarray:
    palette = XROAR_COCO3 if target == "coco3" else XROAR
    rgb = np.array([palette.rgb(colour, 0) for colour in CODES], dtype=np.uint8)
    return np.repeat(rgb[picture(frame, variant)], 4, axis=1)
