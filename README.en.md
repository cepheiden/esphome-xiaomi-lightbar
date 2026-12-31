# Xiaomi Monitor Light Bar for ESPHome

This experimental external component drives the original Xiaomi Mi Computer Monitor Light Bar (MJGJD01YL) from one ESP32-S3. The paired 2.4 GHz dial keeps working. Home Assistant exposes five buttons through its built-in [ESPHome integration](https://www.home-assistant.io/integrations/esphome/). The lamp provides no state feedback.

**Each press disconnects Wi-Fi, sends one command and reboots the ESP32.** The encrypted API returned after 3.1 and 8.3 seconds in two hardware tests. Wait for availability before pressing another button. Home Assistant may take longer to reconnect. Avoid automatic retries, especially for Toggle.

1. Use a dedicated ESP32-S3 with at least 4 MB flash. Back it up before installing new firmware. The example uses ESPHome 2026.12.3 with ESP-IDF 5.5.5. Keep the IDF version pinned because the radio driver depends on internal APIs.
2. If you need the dial ID, first install [ESP-SDR](https://espargos.net/espsdr/) v6 burst firmware with RX16 on the S3. Disconnect the browser from the serial port. In a checkout, install the dependencies from `tools/requirements.txt` and run `python tools/learn.py --port /dev/ttyUSB0` with the correct port. Turn only your own dial near the board. The tool checks the CRC and three distinct counters before printing the ID.
3. Copy [lightbar-github.yaml](lightbar-github.yaml) into ESPHome Device Builder, or use [lightbar.yaml](lightbar.yaml) in a local checkout. Fill in the five values from [secrets.example.yaml](secrets.example.yaml) in your private `secrets.yaml`. Keep the six hexadecimal digits quoted. Generate a unique API key using `openssl rand -base64 32` and a separate OTA password using `openssl rand -hex 24`.
4. Install over USB. The example configures an OTA partition layout. In Home Assistant go to **Settings → Devices & services**, add **Xiaomi Monitor Light Bar** and provide its API key. For manual discovery use `xiaomi-lightbar.local` on port 6053.
5. Turn on the bar at medium brightness. Place the board 10–30 cm away for the first test. Press Dimmer, wait for reconnection and press Brighter. These controls have been tested on hardware. The packets for Cooler, Warmer and Toggle have been tested in software. Each direction accepts 1–4 relative steps.

This project uses the S3 radio exclusively during transmission. Avoid sharing the board with BLE or ESP-NOW. Radiated power, emissions and maximum range have not been characterized. The Wi-Fi power setting does not calibrate the lamp waveform. Use only with your own equipment and observe local radio rules.

[Source and licensing](THIRD_PARTY_NOTICES.md) · [GPL-3.0-or-later](LICENSE) · [German documentation](README.md)
