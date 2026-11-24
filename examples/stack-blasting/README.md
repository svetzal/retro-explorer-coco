# Stack blasting

Use stack instructions to fill a screen or copy a prepared band.
The fill writes a solid blue screen. The copy moves a band between two
positions. The band is opaque.

## Choose a build

All builds use CG6 (PMODE 3) with colour set 0. This mode has four colours
and 128 × 192 pixels. The screen takes 6,144 bytes at CPU addresses
`$2400–$3BFF`. See [sources](#sources-and-evidence).

The builds use the standard NTSC targets at the normal 6809 clock.
The CoCo 1, 2 and 2B use 32 KiB. The CoCo 3 uses 128 KiB and the 1986 GIME.

| Build | Operation | Use |
| --- | --- | --- |
| Main | Eight pushes per 48 bytes. | Clear or colour a buffer. |
| `indexed` | 24 stores per 48 bytes. | Compare indexed stores. |
| `band` | Pull and push 192 bytes. | Erase and draw a band. |

## Read the code

1. Find Example 1 in `main.asm` at `fill_screen`. Put the fill word in
   `D`. The main build copies the word to `X` and `Y`. It starts `U` one
   byte past the screen. Each push writes six bytes and moves `U` down.
2. Find Example 2 at `copy_band` and `packed_band`. Pack the source in
   six-byte groups. Put the last group first. Keep the bytes in each group
   in display order. Pass the source address in `U`. Pass the address
   one byte past the destination in `D`. Use this routine only when
   no device can assert NMI. The routine masks IRQ and FIRQ while it
   borrows `S`. It restores `S` and the caller's condition codes.

The context selects CG6, sets a guard byte on each side of the screen, and
waits for field sync in the band build. `expected.py` models the screen in
display order. `coco.toml` names the targets and checkpoints.

## Run and check

Run these commands from the starter folder. Each command opens one build
in XRoar. Close the window to stop it.

```sh
# Stack fill
uv run python scripts/coco.py run examples/stack-blasting

# Indexed fill
uv run python scripts/coco.py run examples/stack-blasting --variant indexed

# Moving band
uv run python scripts/coco.py run examples/stack-blasting --variant band
```

```sh
uv run python scripts/coco.py check examples/stack-blasting
```

## Sources and evidence

- Motorola, *MC6809-MC6809E Microprocessor Programming Manual* (1981),
  §4.2.6.1 and Appendix A. These sections give the stack directions and byte
  order. §§1.11.10 and 3.2–3.4 describe interrupts and the system stack.
  [Motorola manual][cpu]
- Glen, *Optimizing 6809 Assembly Code: Part 3* (16 September 2017).
  The article shows example fills and copies with the stack.
  [Glen's Weblog][glen] [Archive][archive]
- Tandy, *Color Computer Technical Reference Manual*, PDF 13–15 and 31
  (resource `coco1-technical`). These pages give the field flag and the
  SAM and PIA settings. Tepolt, *Assembly Language Programming for the
  CoCo3* (1987), PDF 29, 46 and 56–57 (resource `tepolt-coco3`), describes
  compatibility mode and the stock memory map.
- Motorola, *MC6847/MC6847Y Video Display Generator* (1984), PDF 18–19
  and 21 (resource `mc6847`), gives the pixel order, dimensions and colours.
  Its PDF 22 describes field sync. Motorola's *MC6821 Peripheral Interface
  Adapter* datasheet, PDF 10, Figure 18, shows how a read clears the flag.
  [MC6821 datasheet][pia]

The check compares all 6,144 screen bytes and the guard bytes at three
checkpoints for each build. It also compares the rendered picture.
In the band build it checks that the previous band has cleared and that
the draw call preserves the system stack pointer and condition codes.
The checks cover the pinned XRoar. Physical timing and display remain open.

Read the [stack blasting guide][guide] for timing, tradeoffs and the BOING
case study.

[cpu]: https://www.maddes.net/m6809pm/
[glen]: https://nowhereman999.wordpress.com/2017/09/16/optimizing-6809-assembly-code-part-3-stack-blasting-and-self-modifying-code/
[pia]: https://sowerbutts.com/replica1-serial/6821.pdf#page=10
[guide]: ../../guidance/techniques/stack-blasting.md
[archive]: https://web.archive.org/web/20251206165214/https://nowhereman999.wordpress.com/2017/09/16/optimizing-6809-assembly-code-part-3-stack-blasting-and-self-modifying-code/
