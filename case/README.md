# 3D-printable case (v0.3.0)

A two-part case for the v0.3.0 board: a base with the XLR and USB-C openings, and a lid that clamps the board down.

| File | What it is |
|---|---|
| `case-base.stl` | Floor, four walls (XLR holes in the left wall, USB-C opening in the front wall), four PCB posts. 78.1 x 66.0 x 37.0 mm. |
| `case-lid.stl` | Lid plate with LED / button / service openings, a lip that fits inside the walls, and four columns that press on the board. Print it upside down, plate on the bed. |
| `test-fit-wall.stl` | Two thin slices with just the XLR opening and the USB-C opening. Print this first (a few minutes) and try your connectors in it. |
| `button-pin.stl` | A push pin for the EN or BOOT button through the lid. Print two. |
| `generate_case.py` | Generates all four files with numpy only: `python3 case/generate_case.py case`. All dimensions are at the top. |

## Parts and assembly

You need four M3 screws, 16 mm long (pan head), and the board.

1. Put the board in the base, XLR sockets towards the left wall: the socket noses go through the two round holes, and the sockets' back flange touches the inside of the wall.
2. Place the lid on top.
3. From underneath, push an M3 x 16 screw up through each counterbored hole in the floor, through the post and the board's mounting hole, and into the lid column. The lid columns have 2.5 mm blind pilot holes for self-tapping M3 screws (or enlarge them for heat-set inserts). Tighten gently.

The board sits 4 mm above the floor, so through-hole pins have room underneath. The screws clamp the board between the posts and the lid columns, and the lid's lip keeps the lid centred.

## Openings

| Opening | Where |
|---|---|
| XLR 1 (universe 0), XLR 2 (universe 1) | Left wall, round holes |
| USB-C | Front wall, 13.0 x 7.2 mm rounded slot, wide enough for most plug moulds |
| Red power LED | Lid hole, 4 mm |
| Green and blue activity LEDs and the J4 UART header | One service window in the lid, 4.8 x 12 mm |
| EN and BOOT | Lid holes, 4.4 mm, for the push pins |

## What is assumed, not measured

- **XLR height.** I took the socket axis to be 12.65 mm above the board's top surface (half the 25.3 mm body width listed for the Neutrik part). The round holes are 22.8 mm, a 22 mm nose plus 0.8 mm clearance, with the hole centres at that height. Neither number comes from the manufacturer's drawing. **Print `test-fit-wall.stl` and check both the nose size and the height, then change `XLR_AXIS_H` and `XLR_HOLE_D` at the top of the script.** The case interior is 37 mm tall to leave room for the socket bodies.
- **XLR depth.** The socket's flange is meant to touch the inside of the 2.4 mm wall, so the nose stands out about 0.3 mm. That comes from the KiCad footprint drawing, not from a measurement of a real part.
- **Button pins.** The pin length assumes a 6 x 6 x 4.3 mm tact switch. If yours is taller, shorten the pin.
- **Nothing was test printed.** The STL files are closed solids (the script checks every shell), but the fit is unproven.

## Printing

PLA or PETG, 0.2 mm layers, 3 walls, 20% infill. Print the base with the floor on the bed. The two XLR holes are 22.8 mm round holes in a vertical wall, so their top arch is a bridge; use supports for that arch or tune bridging. Print the lid upside down. If you lack a printer, the STL files go to any 3D printing service as they are.

No ventilation holes: the regulator dissipates well under a watt at 5 V.

The case is not rated for rough use and is not waterproof.
