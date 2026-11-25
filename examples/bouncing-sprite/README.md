# Bounce a sprite with stack blasting

Move a geometric test sprite by one pixel on each axis per update.
The example uses four prepared horizontal offsets. It draws into a hidden
screen. It restores the old sprite against a solid green background.

## Choose a build

All builds use CG6 (PMODE 3), colour set 0, at the normal 6809 clock.
This mode has four colours and 128 × 192 pixels. The two screens use
6,144 bytes each. The NTSC targets use 32 KiB on CoCo 1, 2 and 2B,
and 128 KiB on the CoCo 3 with the 1986 GIME.

| Build | Sprite | Operation |
| --- | --- | --- |
| Main | 64 × 64 | Stack copy with travel in both axes. |
| `large` | 96 × 96 | Stack copy with more work each field. |
| `tall` | 100 × 120 | Stack copy for the indexed comparison. |
| `wide` | 116 × 115 | Largest tested area. Start at falling field sync. |
| `wide-delayed` | 116 × 115 | The same copy waits for rising field sync. |
| `giant` | 100 × 132 | Tallest tested size. Start at falling field sync. |
| `indexed` | 100 × 120 | Unrolled indexed loads and stores. |

The main build has the most travel. The wide sprite moves just three
pixels horizontally. The giant sprite moves 19 pixels horizontally.
See the [measurements in the guide][guide].

## Read the code

1. Find Example 1 in `main.asm` at `erase_exposed` and `place_sprite`.
   Keep the previous position for each screen. Clear only old rows that
   the new draw cannot cover. Divide the horizontal position by four for
   the byte address. Use the remainder to select the prepared data.
2. Find Example 2 at `sprite_row`. Pull and push up to seven bytes at
   a time. Use `DP` for the seventh byte. Advance to the next screen row.
   Save `DP`, `S` and the condition codes around the draw.
   Borrow the system stack only when no device can assert NMI.

`prepare.py` packs a test pattern and emits batches of up to 32 rows.
It reverses the order of groups within a row for the stack build.
The two padding bytes cover the side of the old sprite as it moves.

The context sets up CG6 and moves the sprite. It flips pages at falling
field sync. The check compares both pages and counts missed fields.
The code uses space between the two pages. The prepared data starts at
`$4400`, above the CoCo 3 reset code.

## Run and check

Run these commands from the starter folder. Close the XRoar window to stop.

```sh
# 64 × 64
uv run python scripts/coco.py run examples/bouncing-sprite

# 96 × 96
uv run python scripts/coco.py run examples/bouncing-sprite --variant large

# 100 × 120 with stack copies
uv run python scripts/coco.py run examples/bouncing-sprite --variant tall

# 116 × 115 with an early start
uv run python scripts/coco.py run examples/bouncing-sprite --variant wide

# 116 × 115 with a delayed start
uv run python scripts/coco.py run examples/bouncing-sprite --variant wide-delayed

# 100 × 132
uv run python scripts/coco.py run examples/bouncing-sprite --variant giant

# 100 × 120 with indexed copies
uv run python scripts/coco.py run examples/bouncing-sprite --variant indexed
```

```sh
uv run python scripts/coco.py check examples/bouncing-sprite
```

## Sources and evidence

- Motorola, *MC6847/MC6847Y Video Display Generator* (1984), PDF 18–19
  and 21–22 (resource `mc6847`). These pages give the CG6 packing,
  colours and field timing. Motorola's *MC6821 Peripheral Interface
  Adapter* datasheet, PDF 10, Figure 18, shows how to clear the field flag.
  [MC6821 datasheet][pia]
- Tandy, *Color Computer Technical Reference Manual*, PDF 13–15 and 31
  (resource `coco1-technical`). These pages give the PIA and SAM settings.
  Tepolt, *Assembly Language Programming for the CoCo3* (1987), PDF 29,
  46 and 56–57 (resource `tepolt-coco3`), gives the compatibility mode
  and the memory map.
- Motorola, *MC6809-MC6809E Microprocessor Programming Manual* (1981),
  §§1.11.10, 3.2–3.4 and 4.2.6.1 and Appendix A. These sections give
  the stack order and interrupt behaviour. [Motorola manual][cpu]

The check compares the exact bytes of both screens and the rendered frame.
It covers all four horizontal offsets and both directions at the walls.
It also checks the page guards, the stack space and the field count.
Wrong-phase and skipped-erase controls fail in the pinned XRoar.
Physical display and interrupt latency remain open.

[guide]: ../../guidance/techniques/stack-blasting.md#bounce-a-sprite
[cpu]: https://www.maddes.net/m6809pm/
[pia]: https://sowerbutts.com/replica1-serial/6821.pdf#page=10
