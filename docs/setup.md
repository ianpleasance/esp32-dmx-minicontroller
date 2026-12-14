# WiFi setup, API key and OTA updates (v0.3.0)

## First connection (hotspot setup page)

If no saved network is available (or it does not connect within 15 s), the board starts the hotspot `ESP32-DMX` (password from `AP_PASS` in `config.h`, default `dmxcontrol`). Join it; most phones open the setup page automatically, otherwise browse to `http://192.168.4.1`.

1. Press **Scan**, pick your network, enter the password.
2. Optionally enter an API key (min 4 characters).
3. **Save and connect**. The board restarts and joins your network: `http://esp32-dmx.local`.

The setup page is open to anyone who joins the hotspot. Change `AP_PASS` before deploying. Once a key is set, `/api` calls (including WiFi changes) need it. To clear a forgotten key, reflash over serial with a fresh flash erase (`pio run -t erase`).

In normal mode the same functions are on the **Settings** tab. API: `GET /api/wifi/scan`, `POST /api/wifi {"ssid","pass"}`, `POST /api/key {"key":"..."}` (empty string removes the key).

## API key

Stored in flash and used for the `X-API-Key` header and the OTA password. The traffic is plain HTTP, so the key can be sniffed on the local network. Treat it as a guard against accidents, not as strong security. Bluetooth and Art-Net/sACN have no authentication.

## OTA updates

Needs the two-slot partition table (`min_spiffs.csv`, set in `platformio.ini`). The first flash over the UART header must use this table, because it moves the filesystem and erases saved programmes.

- Web: **Settings > Firmware**, choose `.pio/build/esp32dev/firmware.bin`, Upload. Or `curl -H 'X-API-Key: KEY' -F fw=@firmware.bin http://esp32-dmx.local/api/update`.
- PlatformIO/Arduino OTA (port 3232): in `platformio.ini` enable `upload_protocol = espota` and `upload_flags = --auth=KEY`, then `pio run -t upload --upload-port esp32-dmx.local`.

Lights go to blackout during an update. A bad image that fails validation is rejected and the old firmware keeps running. If the new firmware crashes on start, reflash over serial.
