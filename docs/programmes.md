# Stored programmes and schedule (v0.3.0)

A programme is a timeline of DMX commands. It is stored as a JSON file in the board's flash (LittleFS, about 190 KB in total), so it survives power cycles. You can create, edit, load, save, import, export, delete and run programmes from the web UI (**Programmes** tab) or the API. A weekly schedule can start programmes at set times, using the clock from NTP.

Programmes write to the same DMX buffers as the faders, API, Art-Net and BLE. The most recent write wins.

## Format

```json
{
  "name": "Demo show",
  "notes": "free text, ignored",
  "loop": false,
  "duration": 45000,
  "onEnd": "blackout",
  "steps": [
    { "t": 0,    "do": "blackout", "u": "all" },
    { "t": 0,    "do": "set",  "u": 0, "ch": { "1": 255, "2": 0, "3": 0 } },
    { "t": 2000, "do": "fade", "u": 0, "ch": { "1": 0, "3": 255 }, "ms": 1500 },
    { "t": 4000, "do": "set",  "u": 1, "start": 1, "data": [128, 128, 255] }
  ]
}
```

| Field | Meaning |
|---|---|
| `loop` | `true` repeats forever, with no drift. Needs `duration` of at least 100 ms. |
| `duration` | Programme length in ms. The real length is never shorter than the end of the last step or fade. |
| `onEnd` | `"blackout"` (default) sets every channel to 0 when a non-looping programme ends. `"hold"` leaves the last levels. |
| `name`, `notes`, `patch` | Documentation only. The stored name is the file name you save under. |

Steps are sorted by `t` (ms from the start), so their order in the file doesn't matter. Steps with the same `t` run in file order. Up to 600 steps and 16 KB per programme.

| `do` | Fields | Effect |
|---|---|---|
| `set` | `u`, then `ch` (object of channel to value) or `start` + `data` (array) | Sets channels immediately. |
| `fade` | as `set`, plus `ms` | Moves from the current value to the target in a straight line over `ms`. A later `set` or `fade` on the same channel replaces it. |
| `blackout` | `u` = a universe number or `"all"` | Sets every channel of that universe to 0. |

Universes are numbered from 0. Channels are 1-512 and values 0-255. Invalid programmes are refused when saved, with the reason in the error message.

## Sample programme: `demo-show`

`docs/sample-programme.json` is written to the board on first boot, if no programmes exist. It runs for 45 s: blue wash, red/green chase, moving heads sweeping, smoke burst (8 s to 11 s), magenta, white strobe, a colour cycle, warm white, then fade out.

**The channel layout is an assumption.** Check each fixture's DMX chart and edit the programme to match.

| Universe | Channels | Fixture | Assumed layout |
|---|---|---|---|
| 0 | 1-3 | RGB light A | R, G, B |
| 0 | 4-6 | RGB light B | R, G, B |
| 0 | 10 | Smoke machine | 0 = off, 255 = full output |
| 1 | 1-8 | RGB moving head 1 (8-channel mode) | Pan, Tilt, Dimmer, R, G, B, Strobe, Speed |
| 1 | 9-16 | RGB moving head 2 (8-channel mode) | same, offset by 8 |

Set the fixtures' start addresses to match (for example light A = 1, light B = 4 on universe 0). The strobe value 200 and the pan/tilt ranges are generic; moving heads differ a lot. Try it on a quiet rig with the fixtures aimed safely, and watch the first run.

**Smoke safety:** the programme turns the smoke machine on at 8 s and off at 11 s. If you stop a programme with the default `stop`, every channel goes to 0, including smoke. `stop?hold=1` and `onEnd: "hold"` keep the last levels, so avoid them when smoke is on. A power cut or reset also drops all DMX output; some machines then keep running their last state, so don't rely on the controller as the only safety control. Heat-up and time limits are the machine's job.

## Schedule

Up to 24 entries, saved in `/schedule.json` on the board:

```json
{ "entries": [
  { "id": "evening", "enabled": true, "action": "run", "programme": "demo-show", "time": "20:00", "days": ["fri", "sat"] },
  { "id": "close",   "enabled": true, "action": "stop", "time": "23:30" }
] }
```

| Field | Meaning |
|---|---|
| `action` | `run` starts `programme`. `stop` and `blackout` both stop any running programme and black out all universes. |
| `time` | `HH:MM`, 24-hour, local time. |
| `days` | Any of `sun mon tue wed thu fri sat`. Omit for every day. |
| `enabled` | `false` keeps the entry but skips it. |

Entries fire once, at the start of the matching minute. If the board is off at that time, the entry is skipped (there is no catch-up). Starting a programme replaces whatever is running.

## Time and NTP

When the board joins a WiFi network, it starts SNTP against `pool.ntp.org` and `time.google.com` (change them in `config.h`). The network needs internet access. `GET /api/time` shows whether the clock is synced. **Until it has synced, scheduled entries don't fire.** Manual runs always work. In hotspot (AP) mode there is no internet, so no clock and no schedule.

There is no battery-backed clock: after every power cut the board waits for NTP again.

The default time zone is UK time with daylight saving (`GMT0BST,M3.5.0/1,M10.5.0`). Change it in `config.h`, or at run time:

```bash
curl -X POST http://esp32-dmx.local/api/timezone -H 'Content-Type: application/json' -d '{"tz":"CET-1CEST,M3.5.0,M10.5.0/3"}'
```

## Limits

- No sub-millisecond timing. Steps run from the main loop, so expect a millisecond or two of jitter, more while the web server handles a request.
- Fades are linear, 8-bit, with no 16-bit pan/tilt.
- Flash holds roughly a dozen programmes of typical size. `GET /api/programmes` reports `fs_free`.
- Not yet tested on hardware or compiled in this repository (no CI).
