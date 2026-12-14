# ESP32 DMX Controller

Version **0.3.0** (untested on hardware).

A two-universe DMX512 controller on an ESP32. Control it from a web page, a REST API, Art-Net software, or Bluetooth LE.

![PCB layout](pcb/preview.png)

## Features

- 2 physical DMX universes (RS485 outputs), 512 channels each, about 40 frames/s.
- Web UI with faders, blackout and a programme editor, served by the board itself.
- Stored programmes: timed DMX sequences (set, fade, blackout) saved in flash, with a weekly schedule driven by NTP time over WiFi. See [docs/programmes.md](docs/programmes.md), which includes a sample show for 2 RGB lights, a smoke machine and 2 RGB moving heads.
- REST/JSON API with optional API key.
- Art-Net input (OpDmx) over WiFi.
- BLE GATT write characteristic for phones and small controllers.
- Custom 72 x 60 mm PCB with JLCPCB-ready Gerbers, BOM and CPL. Powered by a USB-C socket, with two XLR sockets on the board.
- 3D-printable case (STL files and the script that makes them).
- Status LEDs: red = power, green = universe 0 activity, blue = universe 1 activity.

## Repository layout

| Path | Contents |
|---|---|
| `firmware/` | PlatformIO project (Arduino framework, ESP32) |
| `pcb/` | PCB generator script, Gerbers, drill files, BOM, CPL, ordering notes |
| `case/` | 3D-printable case: STL files, generator script, assembly notes |
| `docs/api.md` | HTTP / REST API reference |
| `docs/programmes.md` | Stored programmes, schedule, NTP, sample programme |
| `docs/sample-programme.json` | The sample show, as written to the board on first boot |
| `docs/bluetooth.md` | BLE control protocol |
| `docs/artnet.md` | Art-Net setup and packet format |
| `CHANGELOG.md` | Release history |

## Quick start

1. Edit `firmware/src/config.h`: WiFi name and password, optional `API_KEY` (or set it later on the Settings tab).
2. `cd firmware && pio run -t upload`.
3. Open `http://esp32-dmx.local/` or the IP address printed on the serial console (115200 baud). If WiFi fails after 15 s, the board starts an access point called `ESP32-DMX` (password `dmxcontrol`) at `192.168.4.1`.
4. Try it: `curl -X POST http://esp32-dmx.local/api/universes/0 -H 'Content-Type: application/json' -d '{"channels":[255,128,0]}'`

## Universes and pins

Universes are numbered from 0, like Art-Net. Universe 0 is XLR socket J2 ("DMX 0"), universe 1 is J3 ("DMX 1"). XLR pin 1 = GND, pin 2 = D-, pin 3 = D+.

| Function | GPIO | Notes |
|---|---|---|
| Universe 0 DMX data (DI of RS485 U2) | 26 | UART2 |
| Universe 1 DMX data (DI of RS485 U3) | 32 | UART1 |
| Universe 0 activity LED (green) | 18 | toggles every DMX frame |
| Universe 1 activity LED (blue) | 19 | toggles every DMX frame |
| UART header TX / RX | 1 / 3 | UART0, programming and logs |
| BOOT button | 0 | |
| EN button | EN | |

The ESP32 has three UARTs and UART0 is the console, so two universes is the limit without extra hardware. Edit `DMX_OUT` in `config.h` to change pins.

Building on a breadboard instead of the PCB: each universe needs one 3.3 V RS485 transceiver (SP3485, MAX3485). Wire the ESP32 pin to DI, tie DE and /RE to 3V3, A to XLR pin 3, B to XLR pin 2, GND to XLR pin 1.

## Power

The board runs from 5 V through the USB-C socket (J1). It is power only, with no USB data connection, so flash it through the J4 UART header (see `pcb/README.md`). A phone charger or a USB-A-to-C cable works. The board draws well under 500 mA.

## PCB

See [pcb/README.md](pcb/README.md). Upload `pcb/production/esp32-dmx-v0.3.0-gerbers.zip` to JLCPCB for the board, and `pcb/assembly/*.csv` for assembly. **The board has not been built or checked in a commercial CAD/DRC tool; read the checklist in `pcb/README.md` first.**

## Case

See [case/README.md](case/README.md). Print `case/test-fit-wall.stl` first: the case's XLR socket dimensions come from a footprint drawing and an assumption, not from a measured part.

## Security

The HTTP API is plain HTTP, and the API key travels unencrypted. BLE and Art-Net have no authentication at all. Anyone who can reach the board can change your lights. Keep it on a trusted network.

## What is new in 0.3.0

USB input surge and reverse protection, sACN input, ArtPollReply, OTA updates, a hotspot WiFi setup page and a runtime API key. See [CHANGELOG.md](CHANGELOG.md), [docs/sacn.md](docs/sacn.md) and [docs/setup.md](docs/setup.md). The first flash changes the partition table, so it must be done over serial and erases saved data.

## Status and limitations (v0.3.0)

- Not tested on real hardware. The firmware, including the v0.2 programme code, has not been compiled (no toolchain was available when writing it), so expect to fix a compile error or two.
- DMX levels set by hand are not stored; they reset to 0 on boot. Programmes and the schedule are stored.
- Scheduled programmes need the clock, which needs the board on a WiFi network with internet access. There is no battery-backed clock.
- No ArtPoll reply, no sACN. Fades exist only inside programmes.
- The board's antenna sits at the board edge and needs a clear area; keep metal away from it.

## License

Not chosen yet. Add a `LICENSE` file before publishing.
