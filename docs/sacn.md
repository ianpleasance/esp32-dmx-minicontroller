# sACN (E1.31) input (v0.3.0)

The board receives sACN data on **UDP 5568**, multicast and unicast, once it has joined WiFi. Disable it with `SACN_ENABLED 0` in `config.h`.

| sACN universe | Board universe | Connector | Multicast group |
|---|---|---|---|
| 1 | 0 | J2 (DMX 0) | 239.255.0.1 |
| 2 | 1 | J3 (DMX 1) | 239.255.0.2 |

`SACN_UNIVERSE_OFFSET` (default 1) sets the mapping: sACN universe N goes to board universe N minus the offset. Universes outside the range are ignored.

Set your software (QLC+, xLights, Vixen, etc.) to send sACN/E1.31 for universes 1 and 2, multicast or unicast to the board's IP.

Limits: only start code 0 data is used; priority, sync and multiple-source merging are not implemented, so the latest packet wins. Do not send sACN and Art-Net to the same universe at once. Multicast needs a WiFi access point that forwards it; if it does not, use unicast. The multicast join is untested on hardware.

`GET /api/status` shows `sacn_packets`.
