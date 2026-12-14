#pragma once

#define FW_VERSION "0.3.0"

// ---------- Network ----------
#define WIFI_SSID      "YourWiFi"        // can be changed later via POST /api/wifi
#define WIFI_PASS      "YourPassword"
#define AP_SSID        "ESP32-DMX"       // fallback hotspot if WiFi fails
#define AP_PASS        "dmxcontrol"      // min 8 chars
#define HOSTNAME       "esp32-dmx"       // http://esp32-dmx.local
#define API_KEY        ""                // default key; set or change it at runtime on the setup page / POST /api/key (stored in flash)

// ---------- Time (NTP) ----------
// SNTP starts automatically once the board is connected to a WiFi network (not in AP mode).
// TZ_STRING is a POSIX TZ string; default is UK time with daylight saving. Can be changed at
// runtime with POST /api/timezone (stored in flash). Examples:
//   "CET-1CEST,M3.5.0,M10.5.0/3"  Central Europe     "EST5EDT,M3.2.0,M11.1.0"  US Eastern
#define TZ_STRING      "GMT0BST,M3.5.0/1,M10.5.0"
#define NTP_SERVER1    "pool.ntp.org"
#define NTP_SERVER2    "time.google.com"

// ---------- DMX ----------
#define DMX_SLOTS      512
#define MAX_UNIVERSES  2                 // 0-based universe index, same as Art-Net Port-Address

// One entry per universe: which hardware UART drives it and the TX pin.
// ESP32 has UART0/1/2. UART0 is the USB console, so 2 physical outputs by default.
// uart = 0 means "buffer only" (no output) - handy if you raise MAX_UNIVERSES
// to receive/store data without a physical port.
struct DmxOut { int uart; int txPin; int ledPin; };  // ledPin -1 = no activity LED
static const DmxOut DMX_OUT[MAX_UNIVERSES] = {
  {2, 26, 18},   // universe 0 -> UART2, GPIO26 -> RS485 U2 DI (J2, "DMX 0"), green LED on GPIO18
  {1, 32, 19},   // universe 1 -> UART1, GPIO32 -> RS485 U3 DI (J3, "DMX 1"), blue LED on GPIO19
};

// ---------- Art-Net input ----------
#define ARTNET_ENABLED 1
#define ARTNET_UNIVERSE_OFFSET 0         // Art-Net universe N -> our index N - offset

// ---------- sACN (E1.31) input ----------
#define SACN_ENABLED   1
#define SACN_UNIVERSE_OFFSET 1           // sACN universe N -> our index N - offset (sACN universes start at 1)

// ---------- OTA updates ----------
// Wireless firmware updates: PlatformIO upload_protocol = espota (password = API key) and
// POST /api/update from the web UI. The first flash still needs the UART header.
#define OTA_ENABLED    1

// ---------- Bluetooth LE ----------
#define BLE_ENABLED    1
#define BLE_NAME       "ESP32-DMX"
#define BLE_SERVICE_UUID "7d1f0001-5b6e-4c3a-9a10-d3a0c0ffee01"
#define BLE_WRITE_UUID   "7d1f0002-5b6e-4c3a-9a10-d3a0c0ffee01"
