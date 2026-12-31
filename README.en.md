# Xiaomi Monitor Light Bar for ESPHome

This experimental external component drives the original Xiaomi Mi Computer Monitor Light Bar (MJGJD01YL) from one ESP32-S3. The paired 2.4 GHz dial keeps working. Home Assistant exposes two sliders and five buttons through its built-in [ESPHome integration](https://www.home-assistant.io/integrations/esphome/). The lamp provides no state feedback.

**Set brightness (0–100%) and color temperature (2700–6500 K) directly.** Both sliders worked on the test lamp. Each axis has 16 positions. Zero brightness means the lowest level. Use Toggle to turn the light off. Kelvin values are nominal.

The ESP32 waits 700 ms after the last slider update and keeps the latest target on each axis. Both targets can share one Wi-Fi disconnect and reboot. In three tests with two targets each, the encrypted API returned after 2.9–4.0 seconds. Wait for availability before the next change. Home Assistant may take longer to reconnect. Avoid automatic retries, especially for Toggle.

The sliders display the nearest supported target. The original dial can change the lamp without updating Home Assistant. Setting a new target uses the full-range protocol and does not rely on the previous estimate. Estimates survive the command reboot in RTC memory. After a power loss, set each target again to initialize its estimate.

**Upgrading from 0.1.0** — Change the GitHub reference to `@v0.2.0` and copy the `brightness` and `color_temperature` entries from [lightbar-github.yaml](lightbar-github.yaml) into your existing `xiaomi_lightbar` block. Keep your existing button names, secrets and partition layout. Both sliders are optional.

## Installation

1. Use a dedicated ESP32-S3 with at least 4 MB flash. Back it up before installing new firmware. The example uses ESPHome 2026.12.3 with ESP-IDF 5.5.5. Keep the IDF version pinned because the radio driver depends on internal APIs.
2. If you need the dial ID, first install [ESP-SDR](https://espargos.net/espsdr/) v6 burst firmware with RX16 on the S3. Disconnect the browser from the serial port. In a checkout, install the dependencies from `tools/requirements.txt` and run `python tools/learn.py --port /dev/ttyUSB0` with the correct port. Turn only your own dial near the board. The tool checks the CRC and three distinct counters before printing the ID.
3. Copy [lightbar-github.yaml](lightbar-github.yaml) into ESPHome Device Builder, or use [lightbar.yaml](lightbar.yaml) in a local checkout. Fill in the five values from [secrets.example.yaml](secrets.example.yaml) in your private `secrets.yaml`. Keep the six hexadecimal digits quoted. Generate a unique API key using `openssl rand -base64 32` and a separate OTA password using `openssl rand -hex 24`.
4. Install over USB. The example configures an OTA partition layout. In Home Assistant go to **Settings → Devices & services**, add **Xiaomi Monitor Light Bar** and provide its API key. For manual discovery use `xiaomi-lightbar.local` on port 6053.
5. Turn on the bar at medium brightness. Place the board 10–30 cm away for the first test. Press Dimmer, wait for reconnection and press Brighter. These controls have been tested on hardware. The packets for Cooler, Warmer and Toggle have been tested in software. Each direction accepts 1–4 relative steps.

This project uses the S3 radio exclusively during transmission. Avoid sharing the board with BLE or ESP-NOW. Radiated power, emissions and maximum range have not been characterized. The Wi-Fi power setting does not calibrate the lamp waveform. Use only with your own equipment and observe local radio rules.

[Source and licensing](THIRD_PARTY_NOTICES.md) · [GPL-3.0-or-later](LICENSE) · [German documentation](README.md)
