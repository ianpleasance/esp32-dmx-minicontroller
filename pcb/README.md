# PCB v0.3.0 (72 x 60 mm, 2 layer)

![layout](preview.png)

| Path | Contents |
|---|---|
| `generate_pcb.py` | Python script that defines the whole board (placement, routing, silkscreen) and writes every file below |
| `gerbers/` | Gerber and Excellon drill files (the drill files contain 4 plated slots) |
| `assembly/esp32-dmx-BOM.csv`, `assembly/esp32-dmx-CPL.csv` | JLCPCB assembly files (top side, SMD parts only, including the USB-C socket) |
| `production/esp32-dmx-v0.3.0-gerbers.zip` | The `gerbers/` folder zipped for upload |
| `preview.png` | Rendering of the layout |

Regenerate everything with `python3 pcb/generate_pcb.py pcb` (needs Python 3 and matplotlib). It re-runs a clearance check (0.20 mm), a hole-to-copper check and a connectivity check against the netlist each time. Remember to re-zip `gerbers/` afterwards.

**This board has not been opened in KiCad or any commercial DRC, and has not been built.** Upload the zip to JLCPCB (or JLCDFM), look at every layer in the viewer, and check the placement preview after uploading the BOM and CPL.

## What changed from v0.1

- Power: the screw terminal is gone. J1 is a USB-C receptacle (power only, no data) with two 5.1k pull-downs (R5, R6) on CC1 and CC2, so any USB-C charger or a USB-A-to-C cable supplies 5 V. There is no USB data connection; flash through the J4 header.
- DMX outputs: the screw terminals are gone. J2 (universe 0) and J3 (universe 1) are 3-pin female XLR sockets soldered to the board, facing the left edge.
- The red power LED now runs from the 5 V rail (1k, about 3 mA).
- Layout reworked: power block moved to the bottom edge next to the USB-C socket, SW1 (EN) moved right, mounting holes now (3.5, 2.8), (68.5, 2.8), (68.5, 57) and (32.5, 57.2). There is no hole at the top left; the XLR sockets sit there.

## Circuit

- USB-C VBUS (5 V) feeds an AMS1117-3.3 (U4). The input is 5 V only, so the regulator stays cool.
- U1 ESP32-WROOM-32E-N4. EN has 10k + 1uF, with EN and BOOT (IO0) buttons.
- U2 and U3 are SP3485 RS485 drivers with DE and /RE tied high (always transmitting). DI comes from GPIO26 (U2, J2, universe 0) and GPIO32 (U3, J3, universe 1).
- XLR pin order on J2 and J3: pin 1 = GND, pin 2 = D-, pin 3 = D+. Pin 1 connects to the ground plane directly, with no shield-to-case link.
- On universe 0 the D+ track hops under D- on the bottom layer through two vias, because the XLR pins sit in the opposite order to the driver pins.
- J4 UART header: GND, ESP TX, ESP RX. Use a 3.3 V USB-UART adapter, cross TX and RX. To flash: hold BOOT, tap EN, release BOOT.
- LEDs: red (LED1) = 5 V present. Green (LED2) = universe 0 activity on GPIO18. Blue (LED3) = universe 1 activity on GPIO19. The silkscreen labels the activity LEDs "0" (green) and "1" (blue).
- The 3V3 rail crosses the board on the bottom layer, as a slot in the ground plane.

## Ordering at JLCPCB

1. PCB: upload `production/esp32-dmx-v0.3.0-gerbers.zip`. 2 layers, 1.6 mm. The USB-C shield tabs are plated slots 0.65 mm wide. JLCPCB lists a minimum slot width, so look at the DFM check on upload.
2. Assembly (top side only): upload both CSV files from `assembly/`.
3. Check each part in the placement viewer. U1, U2, U3, U4, J1 and the LEDs are the most likely to need a rotation or offset fix. Pin 1 of U2 and U3 is the bottom-right pad of each chip. For each LED, cathode is pad 1. For J1, the socket opening must face the board edge.
4. Part numbers: C701341 (ESP32), C8963 (SP3485), C6186 (AMS1117), C14663, C15849, C72041 (blue LED), C23186 (5.1k 0603) and C165948 (USB-C TYPE-C-31-M-12, extended part, SMT assembly), C8598 (B5819W Schottky, basic), C3035812 (SMF5.0A TVS, extended) and C22366107 (1.1 A 6 V PTC 1206, SMT assembly) were confirmed on LCSC or JLCPCB part pages. C15850, C45783, C25804, C21190, C72043 and C22775 were not individually verified against current stock; the BOM tool will flag problems and you can pick an equivalent. C2286 (red LED) comes from a third-party list of basic parts.
5. The blue LED is a 5 mA part driven through 100 ohm (R4) so it isn't too dim at 3.3 V. Change R4 if it is too bright or dim.

## Input protection (v0.3.0)

USB VBUS goes F1 (PTC, 1.1 A hold) then D2 (SMF5.0A TVS to ground, clamps about 9 V) then D1 (B5819W Schottky, blocks reverse polarity) into the 5 V rail. The rail sits about 0.3-0.6 V below VBUS. The TVS stand-off is 5 V, so a charger that sits above 5.25 V will heat it. The PTC is rated 6 V. The new footprints (1206, SOD-123, SOD-123FL) use generic pad sizes and are unchecked; the SOD-123FL TVS shares the SOD-123 pads. Check the diode orientation (pin 1 = cathode, the banded end) and the rotation of D1, D2 in the JLCPCB placement preview, because their CPL rotations are not verified.

## Hand-soldered parts (not in BOM or CPL)

| Ref | Part |
|---|---|
| J2, J3 | Neutrik NC3FAH1 3-pin female XLR, right-angle PCB mount (LCSC C368476, through hole). Fit the board to the case first; the XLR sockets locate against the left wall. |
| J4 | 1x3 2.54 mm pin header |
| SW1, SW2 | 6 x 6 mm 4-pin through-hole tact switches (wired diagonally, so either orientation works) |

If you pick a different XLR, check that its pin and peg positions match; the footprint here is taken from the KiCad `Jack_XLR_Neutrik_NC3FAH1_Horizontal` footprint (pin 1 at the origin, pin 2 7.62 mm away, pin 3 in the middle, two 1.6 mm locating holes), rotated to face the left edge.

## Footprint sources and what is unverified

- **USB-C (J1):** pad and slot geometry is taken from the KiCad footprint `USB_C_Receptacle_HRO_TYPE-C-31-M-12`. I did not find JLCPCB's own footprint for C165948, and a third-party import tool reported that the two match to about 0.05 mm, so I treated them as the same. Check it in the JLCPCB placement preview. Only the power, ground, CC and shield contacts are used; the data and SBU pads are left unconnected.
- **XLR (J2, J3):** the footprint is the KiCad one for the Neutrik NC3FAH1. I did not compare it with Neutrik's own drawing, and the LCSC part C368476 is described as the NC3FAH1. Compare the Gerber against the datasheet before ordering. The 3D body size used by the case (see `../case/README.md`) is an assumption.
- The silkscreen outlines of the XLR sockets are a rough body outline, not a manufacturer drawing.

## Known limitations

- The ESP32 module's centre ground pad is not soldered. The module grounds through pins 1, 15 and 38. It works, but add the footprint from the datasheet if you want the thermal pad connected.
- ESP32 pad positions follow the datasheet's pad count and pitch plus the standard KiCad footprint geometry, not Espressif's land-pattern drawing, which I couldn't read. Compare `gerbers/esp32-dmx-F_Cu.gbr` against the datasheet before ordering.
- The module's antenna end sits at the board edge, with a copper-free keep-out on both layers. Keep metal and cables away from it.
- No ESD or surge protection and no termination resistor on the DMX lines. No fuse or reverse-polarity concern on the USB-C input beyond what the charger provides.
- The USB-C socket carries power only. A charger that insists on USB-PD negotiation will give 5 V only if it falls back to the default; some do not.
- Only two DMX universes (the ESP32 has two spare UARTs).
