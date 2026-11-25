"""Pack four pixel offsets and emit the transfers for a batch of rows."""

from pathlib import Path

SIZES = {
    "main": (64, 64),
    "large": (96, 96),
    "tall": (100, 120),
    "wide": (116, 115),
    "giant": (100, 132),
}
# The register list selects the first n bytes in memory order.
MASKS = ("", "a", "d", "a,x", "d,x", "d,dp,x", "d,x,y", "d,dp,x,y")


def test_pixel(x: int, y: int, width: int, height: int) -> int:
    """Draw an asymmetric test pattern inside a bevelled outline."""
    dx = min(x, width - 1 - x)
    dy = min(y, height - 1 - y)
    if dx + dy < 8:
        return 0
    if min(dx, dy) < 3 or dx + dy < 12:
        return 3
    if min(dx, dy) < 6 or dx + dy < 16:
        return 1
    return (2, 2, 3, 1)[((x + 2 * y) // 6) % 4]


def chunks(size: int, limit: int) -> list[int]:
    """Give the widths of consecutive transfers, from right to left."""
    whole, tail = divmod(size, limit)
    return [limit] * whole + ([tail] if tail else [])


def sprite_rows(width: int, height: int, phase: int) -> list[bytes]:
    # MC6847 data sheet PDF 19: the high pair of bits is the leftmost pixel.
    rows = []
    for y in range(height):
        packed = bytearray(width // 4 + 3)
        for x in range(width):
            offset = 4 + phase + x
            packed[offset // 4] |= test_pixel(x, y, width, height) << (6 - 2 * (offset % 4))
        rows.append(bytes(packed))
    return rows


def stack_order(row: bytes) -> bytes:
    end = len(row)
    packed = bytearray()
    for length in chunks(end, 7):
        packed.extend(row[end - length : end])
        end -= length
    return bytes(packed)


def asm_data(row: bytes) -> str:
    return "        fcb " + ",".join(f"${byte:02X}" for byte in row)


def emit_assets(width: int, height: int) -> str:
    names = [f"sprite_phase_{phase}" for phase in range(4)]
    lines = ["sprite_table", "        fdb " + ",".join(names)]
    for phase, name in enumerate(names):
        rows = sprite_rows(width, height, phase)
        lines.extend((name, "        ifdef INDEXED"))
        lines.extend(asm_data(row) for row in rows)
        lines.append("        else")
        lines.extend(asm_data(stack_order(row)) for row in rows)
        lines.append("        endc")
    return "\n".join(lines) + "\n"


def emit_macros(span: int, batch_rows: int) -> str:
    lines = ["DRAW_BATCH macro", "        ifdef INDEXED"]
    # Use fixed offsets to avoid the pointer update cost on every word.
    for offset in range(0, span, 2):
        load, store = ("lda", "sta") if offset == span - 1 else ("ldd", "std")
        operand = str(offset) if offset else ""
        lines.extend((f"        {load} {operand},u", f"        {store} {operand},x"))
    lines.extend((f"        leau {span},u", "        leax 32,x", "        else"))
    stack_row = []
    for length in chunks(span, 7):
        registers = MASKS[length]
        stack_row.extend((f"        pulu {registers}", f"        pshs {registers}"))
    stack_row.append(f"        leas {span + 32},s")
    lines.extend(stack_row * batch_rows)
    lines.extend(("        endc", "        endm"))
    # With D, X and Y all zero, any subset of them writes zeros.
    lines.append("ERASE_ROW macro")
    erase_masks = ("", "a", "d", "a,x", "d,x", "a,x,y", "d,x,y")
    for length in chunks(span, 6):
        lines.append(f"        pshu {erase_masks[length]}")
    lines.append("        endm")
    return "\n".join(lines) + "\n"


def prepare(output: Path) -> None:
    for name, (width, height) in SIZES.items():
        span = width // 4 + 3
        # Fit each batch in the gap between the two screen pages.
        batch_rows = max(rows for rows in range(1, 33) if height % rows == 0)
        constants = (
            f"WIDTH equ {width}\nHEIGHT equ {height}\n"
            f"SPAN equ {span}\nBATCH_ROWS equ {batch_rows}\n"
        )
        (output / f"{name}-code.inc").write_text(constants + emit_macros(span, batch_rows))
        (output / f"{name}-data.inc").write_text(emit_assets(width, height))
