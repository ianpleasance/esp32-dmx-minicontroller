# HTTP API (v0.3.0)

Base URL: `http://esp32-dmx.local` (port 80) or the board's IP address. All API paths start with `/api`. Requests and responses are JSON. CORS is enabled (`Access-Control-Allow-Origin: *`).

- **Universes** are numbered from 0. With the default config the valid values are `0` and `1`.
- **Channels** are numbered 1 to 512.
- **Values** are 0 to 255. Values outside the range are clamped; channels outside 1 to 512 are ignored.
- Changes take effect on the next DMX frame (about 25 ms).
- Levels are not saved; they reset to 0 when the board restarts.
- The web UI at `/` uses this same API.

## Authentication

If an API key is set (default from `API_KEY` in `config.h`, changeable at runtime with `POST /api/key`), every `/api` request must include the header:

```
X-API-Key: your-key
```

A missing or wrong key returns `401 {"error":"unauthorized"}`. The key is sent unencrypted over HTTP.

## Endpoints

### GET /api/status

```json
{"version":"0.3.0","mode":"sta","ip":"192.168.1.50","rssi":-55,"uptime_s":120,
 "universes":2,"artnet_packets":0,"ble_connected":false,"free_heap":180000,
 "time_synced":true,"programme_running":""}
```

`mode` is `sta` (joined your WiFi) or `ap` (fallback hotspot).

### GET /api/universes

```json
[{"id":0,"output":true,"tx_pin":26},{"id":1,"output":true,"tx_pin":32}]
```

### GET /api/universes/{u}

Returns all 512 channel values. `channels[0]` is channel 1.

```json
{"universe":0,"channels":[255,128,0, "...512 values..."]}
```

### POST or PUT /api/universes/{u}

Sets channels. Send either or both of these fields:

| Field | Meaning |
|---|---|
| `channels` | Array of values written to consecutive channels, starting at `start` |
| `start` | First channel for `channels` (default 1) |
| `values` | Object of `"channel": value` pairs for scattered channels |

```sh
# channels 1-3 on universe 0
curl -X POST http://esp32-dmx.local/api/universes/0 -H 'Content-Type: application/json' -d '{"channels":[255,128,0]}'

# 3 channels starting at channel 10
curl -X POST http://esp32-dmx.local/api/universes/0 -H 'Content-Type: application/json' -d '{"start":10,"channels":[255,255,255]}'

# scattered channels on universe 1
curl -X POST http://esp32-dmx.local/api/universes/1 -H 'Content-Type: application/json' -d '{"values":{"1":255,"20":64}}'
```

Response: `{"ok":true,"changed":3}`. `changed` counts the writes attempted, including any that were ignored for being out of range.

### POST /api/universes/{u}/blackout

Sets all 512 channels of one universe to 0. Response `{"ok":true}`.

### POST /api/blackout

Same, for every universe.

### GET /api/universes/{u}/channels/{c}

```json
{"universe":0,"channel":5,"value":200}
```

### POST or PUT /api/universes/{u}/channels/{c}

Body `{"value":200}` or query string `?value=200`.

```sh
curl -X POST "http://esp32-dmx.local/api/universes/0/channels/5?value=200"
```

Response `{"ok":true,"value":200}`.

### POST /api/wifi

Saves new WiFi credentials and restarts the board.

```sh
curl -X POST http://esp32-dmx.local/api/wifi -H 'Content-Type: application/json' -d '{"ssid":"MyWiFi","pass":"secret"}'
```

If the new network can't be joined within 15 seconds the board falls back to its own hotspot.

## Time, programmes and schedule (v0.3.0)

Programme files and the weekly schedule are described in [programmes.md](programmes.md). Endpoints:

| Method | Path | Purpose |
|---|---|---|
| GET | `/api/time` | `{"synced":true,"tz":"...","local":"2026-12-14T20:00:01+0000","epoch":...}` |
| POST | `/api/timezone` | `{"tz":"CET-1CEST,M3.5.0,M10.5.0/3"}` POSIX TZ string, stored in flash |
| GET | `/api/programmes` | `{"programmes":[{"name","bytes"}],"fs_free":n}` |
| GET | `/api/programmes/{name}` | Programme JSON as stored |
| PUT (or POST) | `/api/programmes/{name}` | Save (validates first; 422 with a reason if invalid, 413 over 16 KB) |
| DELETE | `/api/programmes/{name}` | Delete |
| POST | `/api/programmes/{name}/run` | Start (replaces any running programme) |
| POST | `/api/programmes/stop` | Stop and black out. `?hold=1` stops but keeps the current levels |
| GET | `/api/programmes/status` | `{"running":true,"name","elapsed_ms","duration_ms","loop","step","steps"}` |
| GET | `/api/schedule` | `{"entries":[...]}` |
| PUT (or POST) | `/api/schedule` | Replace the schedule |

Names are 1-32 characters from `A-Z a-z 0-9 _ -`; `status` and `stop` are reserved. `/api/status` also reports `time_synced` and `programme_running`. DELETE is now included in the CORS allowed methods.

```bash
curl http://esp32-dmx.local/api/programmes
curl -X PUT http://esp32-dmx.local/api/programmes/demo-show -H 'Content-Type: application/json' --data-binary @docs/sample-programme.json
curl -X POST http://esp32-dmx.local/api/programmes/demo-show/run
curl -X POST http://esp32-dmx.local/api/programmes/stop
```

## Errors

| Status | Body | Cause |
|---|---|---|
| 400 | `{"error":"invalid JSON body"}` | Body isn't valid JSON |
| 400 | `{"error":"empty body or wrong Content-Type; ..."}` | JSON sent as a form (curl `-d` without `-H 'Content-Type: application/json'`) |
| 400 | `{"error":"missing value"}` | Channel set without `value` |
| 400 | `{"error":"ssid required"}` | `/api/wifi` without `ssid` |
| 401 | `{"error":"unauthorized"}` | API key missing or wrong |
| 404 | `{"error":"no such universe"}` | Universe number out of range |
| 404 | `{"error":"channel must be 1-512"}` | Bad channel in the path |
| 404 | `{"error":"not found"}` | Unknown path |
| 404 | `{"error":"no such programme"}` | Programme name doesn't exist |
| 413 | `{"error":"programme too large ..."}` | Over 16 KB |
| 422 | `{"error":"<reason>"}` | Programme or schedule failed validation |
| 507 | `{"error":"storage full ..."}` | Flash filesystem full (about 190 KB total) |

## Examples

Python:

```python
import requests
base = "http://esp32-dmx.local/api"
h = {"X-API-Key": "your-key"}          # omit if no key is set
requests.post(f"{base}/universes/0", json={"channels": [255, 0, 128]}, headers=h)
print(requests.get(f"{base}/status", headers=h).json())
```

JavaScript:

```js
await fetch("http://esp32-dmx.local/api/universes/1", {
  method: "POST",
  headers: { "Content-Type": "application/json", "X-API-Key": "your-key" },
  body: JSON.stringify({ values: { 1: 255, 2: 128 } }),
});
```

## Notes

- The API, Art-Net, BLE and running programmes all write to the same buffers. The most recent write wins, so don't run Art-Net software and API calls on the same channels at once.
- Don't send updates faster than about 40 per second; the DMX output can't go faster.

## Setup, key and firmware update (v0.3.0)

| Method | Path | Body | Notes |
|---|---|---|---|
| GET | `/api/wifi/scan` | | `{"networks":[{"ssid","rssi","open"}]}` |
| POST | `/api/wifi` | `{"ssid","pass"}` | Saves and restarts |
| POST | `/api/key` | `{"key":"..."}` | Sets the API key (min 4 characters); empty string removes it. Needs the current key |
| POST | `/api/update` | multipart form with the `.bin` | Flashes and restarts. Needs the key |

`GET /api/status` also returns `api_key_set`, `sacn_packets` and `ota`. See [setup.md](setup.md).
