# Changelog

## 0.3.0 - 2026-12-14

- PCB: USB-C input protection. VBUS goes through a 1.1 A resettable fuse (F1), a 5 V TVS to ground (D2, SMF5.0A) and a series Schottky (D1, B5819W) that blocks reverse polarity. The 5 V rail is now about 0.3-0.6 V below USB VBUS (AMS1117 still has headroom). The regulator, caps and power LED moved 14 mm east; the case LED hole moved with them and the STLs were regenerated.
- Firmware: sACN (E1.31) input with multicast (`docs/sacn.md`).
- Firmware: ArtPollReply, so Art-Net software discovers the board.
- Firmware: OTA updates (web upload, `POST /api/update`, ArduinoOTA). Partition table changed to `min_spiffs.csv`: LittleFS grows from about 128 KB to about 190 KB.
- Firmware: hotspot setup page with captive portal, WiFi scan, Settings tab, runtime API key (`POST /api/key`).
- Breaking: the first flash of 0.3.0 changes the partition table and erases saved programmes and WiFi settings. Re-import programmes afterwards.

## 0.2 - 2026-12-14

- Firmware: stored programmes (JSON on LittleFS) with list, load, save, delete, run and stop through the API and the web UI; weekly schedule; NTP clock when connected to WiFi (UK time by default, changeable); sample programme `demo-show` written on first boot. `/api/status` reports `time_synced` and `programme_running`. DELETE added to the CORS methods. JSON endpoints now return a clear 400 when called with a form Content-Type.
- Docs: new `docs/programmes.md` and `docs/sample-programme.json` (2 RGB lights, a smoke machine, 2 RGB moving heads). The curl examples now send `Content-Type: application/json`, which the v0.1 examples left out.
- PCB 0.2: USB-C power input with CC resistors replaces the 5 V screw terminal; two 3-pin female XLR sockets are on the board instead of screw terminals; red LED moved to the 5 V rail; layout reworked.
- Case: new 3D-printable case in `case/` (STL files and generator script).
- Known: still no hardware testing, and the new parts' footprints are not verified against the manufacturers' drawings (see `pcb/README.md`).

## 0.1 - 2026-12-14

First release.

- Firmware: two DMX universes, web UI, REST API, Art-Net input, BLE write characteristic, WiFi station with access-point fallback.
- Activity LEDs driven from the firmware (GPIO18 green = universe 0, GPIO19 blue = universe 1).
- PCB 0.1: 72 x 60 mm, 2 layers, ESP32-WROOM-32E, 2x SP3485, AMS1117-3.3, red power LED, green and blue activity LEDs, BOOT/EN buttons, UART header.
- Known: untested hardware; see README for limitations.
