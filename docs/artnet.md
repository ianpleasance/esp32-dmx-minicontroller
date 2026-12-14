# Art-Net input (v0.3.0)

The board listens for Art-Net on **UDP port 6454** once it has joined WiFi (or in access-point mode at `192.168.4.1`). It accepts **ArtDmx** packets (opcode `0x5000`) and ignores everything else.

## Universe mapping

Art-Net universe `N` is written to board universe `N - ARTNET_UNIVERSE_OFFSET`. The default offset is 0:

| Art-Net universe | Board universe | Connector |
|---|---|---|
| 0 | 0 | J2 (DMX 0) |
| 1 | 1 | J3 (DMX 1) |

Packets for other universes are dropped. Change `ARTNET_UNIVERSE_OFFSET` in `config.h` if your software starts at universe 1 (set it to 1).

## Setting up software

The board answers **ArtPoll** with an **ArtPollReply** (name `ESP32-DMX`, 2 output ports), so most Art-Net software lists it automatically. If yours does not, enter the board's IP address by hand and use unicast.

QLC+: *Inputs/Outputs* tab, select **Art-Net**, press Configure, and set the output IP to the board's address and the universe to 0 or 1. Other programs (Resolume, TouchDesigner, Chamsys, etc.) have an equivalent "Art-Net output, unicast, IP, universe" setting.

You can read the address from `GET /api/status` or the serial console. Using mDNS (`esp32-dmx.local`) works for tools that accept hostnames.

## Rates

The DMX output runs at about 40 frames per second. Send at 40 fps or less. The board reads one Art-Net packet per main-loop pass (about 1 ms), so keep the total below a few hundred packets per second.

## Packet format

| Offset | Size | Value |
|---|---|---|
| 0 | 8 | `Art-Net\0` |
| 8 | 2 | Opcode `0x5000`, little-endian (bytes `00 50`) |
| 10 | 2 | Protocol version 14, big-endian |
| 12 | 1 | Sequence (ignored) |
| 13 | 1 | Physical port (ignored) |
| 14 | 2 | Universe, little-endian |
| 16 | 2 | Data length, big-endian (1 to 512) |
| 18 | n | Channel data, channel 1 first |

## Test with Python

```python
import socket, struct

def artdmx(universe, data, seq=0):
    return (b"Art-Net\x00" + struct.pack("<H", 0x5000) + struct.pack(">H", 14)
            + bytes([seq, 0]) + struct.pack("<H", universe)
            + struct.pack(">H", len(data)) + bytes(data))

sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
sock.sendto(artdmx(0, [255, 128, 0] + [0] * 509), ("esp32-dmx.local", 6454))
```

Afterwards `GET /api/status` shows `artnet_packets` increasing.

## Notes

- Art-Net has no authentication. Anyone on the network can send data.
- Art-Net, the HTTP API and BLE share the same channel buffers; the most recent write wins. If you send Art-Net continuously, API changes to the same channels are overwritten on the next packet.
- Data shorter than 512 channels only updates the channels sent; the rest keep their last value.
- sACN is covered in [sacn.md](sacn.md). ArtPollReply does not report merge or per-port status.
