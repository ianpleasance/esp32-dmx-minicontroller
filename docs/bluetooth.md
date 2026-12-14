# Bluetooth LE control (v0.3.0)

The board advertises as **ESP32-DMX** with one service and one write-only characteristic.

| Item | UUID |
|---|---|
| Service | `7d1f0001-5b6e-4c3a-9a10-d3a0c0ffee01` |
| Write characteristic | `7d1f0002-5b6e-4c3a-9a10-d3a0c0ffee01` |

The characteristic supports Write and Write Without Response. It can't be read and sends no notifications. After a client disconnects, the board starts advertising again.

## Packet format

Each write sets a run of channels:

| Byte | Meaning |
|---|---|
| 0 | Universe number (0 or 1 by default) |
| 1 | First channel, high byte (big-endian, 1-based) |
| 2 | First channel, low byte |
| 3 ... | Channel values, 0 to 255, one per consecutive channel |

Packets shorter than 4 bytes are ignored. Channels beyond 512 are ignored.

Example: `00 00 01 FF 80` sets universe 0, channel 1 = 255 and channel 2 = 128.

## Size limit

The board asks for an MTU of 247 bytes. A write can carry up to MTU minus 3 bytes, minus the 3-byte header, so about 240 channels per write when the phone accepts the large MTU. With the default 23-byte MTU it's 17 channels per write. For a full universe, send several writes.

## Testing with nRF Connect (phone)

1. Scan, connect to **ESP32-DMX**.
2. Open the service `7d1f0001...`, then the characteristic `7d1f0002...`.
3. Write the hex value `00 00 01 FF` to set universe 0, channel 1 to full.

## Python example (bleak)

```python
import asyncio
from bleak import BleakScanner, BleakClient

SERVICE = "7d1f0001-5b6e-4c3a-9a10-d3a0c0ffee01"
WRITE   = "7d1f0002-5b6e-4c3a-9a10-d3a0c0ffee01"

async def main():
    dev = await BleakScanner.find_device_by_filter(
        lambda d, ad: SERVICE in (ad.service_uuids or []))
    async with BleakClient(dev) as client:
        # universe 0, start channel 1, values 255 128 0
        await client.write_gatt_char(WRITE, bytes([0, 0, 1, 255, 128, 0]), response=False)

asyncio.run(main())
```

## Notes

- There is no pairing or authentication. Anyone in Bluetooth range can send data.
- BLE and WiFi share the ESP32's radio, so heavy use of both at once can add latency.
- The most recent write wins, whether it came from BLE, the HTTP API or Art-Net.
