# Xiaomi Monitor Light Bar for ESPHome

Control the original **Xiaomi Mi Computer Monitor Light Bar (MJGJD01YL)** in Home Assistant with a single **ESP32-S3**. The BLE version keeps Wi-Fi connected while you dim the lamp or change its color temperature. The original dial still works. You need no extra radio, soldering, cloud service or HACS installation.

**Experimental · [v0.3.0](https://github.com/cepheiden/esphome-xiaomi-lightbar/releases/tag/v0.3.0) · [Installation guide](AGENTS.md) · [BLE configuration](lightbar-ble.yaml) · [Four-channel configuration](lightbar.yaml)**

**Testing an ESP32-C6?** The [C6 setup and power measurements](examples/README.md) cover [Wi-Fi](lightbar-c6-wifi.yaml) and [Thread](lightbar-c6-thread.yaml) on `main`. Both use the BLE sender and require a known dial ID. Thread controlled the lamp at low power, but the device sometimes became unavailable. For everyday use, start with the S3 BLE setup below.

The BLE transport and native light are adapted from [mb26-dev's ESPHome component](https://github.com/mb26-dev/esphome-xiaomi-lightbar-ble). This version also keeps the original buttons and sliders, includes tools to learn the dial ID, and offers the four-channel sender as a separate firmware choice.

## Set it up with a coding agent

Connect the ESP32-S3 to your computer with a USB data cable. Give a coding agent with local command and USB access this prompt.

```text
Set up my ESP32-S3 for Home Assistant using https://github.com/cepheiden/esphome-xiaomi-lightbar
Follow AGENTS.md, use the BLE example, confirm before flashing and help me test the lamp.
If I already have this device in Home Assistant, preserve its identity, credentials and controls.
```

The agent can build and install ESPHome and verify the encrypted connection. You supply Wi-Fi details privately and check the lamp. If the dial ID is unknown, turn your dial near the board for a few seconds when prompted. The same S3 runs the temporary receiver and then the final firmware.

## Check S3 compatibility

| Item | What you need |
| --- | --- |
| Lamp | First-generation MJGJD01YL with a working paired 2.4 GHz rotary dial. The 1S and other models are untested. |
| Board | Dedicated ESP32-S3 with at least 4 MB flash. The examples use the `esp32-s3-devkitc-1` profile. |
| Network | 2.4 GHz Wi-Fi and Home Assistant access to the board on TCP port 6053. |
| Computer | USB data cable, Git, Python 3.13 and internet access for the first build. Close serial monitors and disconnect any browser using the port. |

A first USB installation can replace the bootloader, partition table, application and stored data. Back up the entire board and verify the backup before flashing. Keep credentials, backups and built firmware private.

## Choose a sender

| | BLE advertising | Four-channel radio |
| --- | --- | --- |
| Local build | [lightbar-ble.yaml](lightbar-ble.yaml) | [lightbar.yaml](lightbar.yaml) |
| ESPHome Device Builder | [lightbar-ble-github.yaml](lightbar-ble-github.yaml) | [lightbar-github.yaml](lightbar-github.yaml) |
| Lamp frequencies | 2406 and 2468 MHz | 2406, 2415, 2443 and 2468 MHz |
| Wi-Fi while sending | Stays connected | Reboots after each batch, typically 2.9–4.0 s to reconnect to the API in our tests |
| Home Assistant controls | Native light, two sliders and seven buttons | Two sliders and five buttons |

**Start with BLE.** The S3 embeds the lamp's own commands in Bluetooth 5 extended advertising packets. The lamp needs no Bluetooth pairing. Set `wifi.power_save_mode` to `light`. The component owns the Bluetooth controller, so reserve the board for the lamp and leave out Bluetooth Proxy, BLE trackers, ESP-NOW and other Bluetooth components.

Use the original four-channel configuration if reception with BLE is unreliable. It uses private ESP-IDF radio interfaces and needs exclusive access to the radio. Keep the two configurations separate. Switching requires a firmware update.

## Using the light in Home Assistant

- **Native light** controls power, brightness and white temperature. The lamp supports 16 levels on each axis, approximately 2700–6500 K. Displayed values are estimates.
- **Brightness** and **Color temperature** keep the separate slider controls. On the separate brightness slider, 0% selects the lowest lit level. On the native light, zero brightness means off. Setting a BLE slider while the light appears off requests power on.
- **Brighter / Dimmer** move two steps by default. **Cooler / Warmer** move one. Each accepts `steps` from 1 to 4. **Toggle** reverses power.
- **Sync Power** flips only the displayed power state. Use it if the physical dial and Home Assistant disagree. **Resend Levels** reapplies both displayed levels when the light appears on. These two buttons are specific to BLE.

The lamp sends no state back. Changes made with the original dial are invisible to Home Assistant. Power is a toggle, so avoid automatic retries. BLE restores the saved estimate at boot without sending a command and initially assumes the lamp is on.

**Timing.** BLE waits 120 ms for changes to settle and keeps the latest target while the transmitter is busy. One slider uses two frames of 240 ms each. Allow about 0.6 seconds for one axis or 1.1 seconds for both, excluding network delays. The optional `send_time` under `xiaomi_lightbar_ble` accepts 40 ms to 1 s per frame. The tested value is 240 ms. Shorter bursts can reduce reliability. The four-channel build collects slider changes for 700 ms and requires a reconnection after sending.

**Hardware check.** On one ESP32-S3 and MJGJD01YL, we observed dim/warm, bright/cool and medium settings using the native light and separate sliders. Home Assistant stayed connected and all 75 device-info requests in the observed run completed over one encrypted API connection. We also checked rapid button and slider inputs over the API. Range, power switching and behavior on other boards have not been independently verified.

## Install it yourself

1. Follow [AGENTS.md](AGENTS.md) for the exact commands to identify the board, make a verified backup and learn the dial ID. Install [requirements.txt](requirements.txt) in a Python 3.13 virtual environment.
2. With a known dial ID, run `python -m tools.configure`. Otherwise install the temporary receiver as described in the guide, then run `python -m tools.configure --learn PORT` with the actual USB port. Keep the resulting private `secrets.yaml` for updates.
3. Build with `esphome compile lightbar-ble.yaml`. After checking the board identity, install with `esphome upload lightbar-ble.yaml --device PORT`. The examples pin ESP-IDF 5.5.5 and were built with ESPHome 2026.12.3.
4. In Home Assistant, open **Settings → Devices & services**. Configure the discovered **Xiaomi Monitor Light Bar** or add the [ESPHome integration](https://www.home-assistant.io/integrations/esphome/) with `xiaomi-lightbar.local` or the board's IP and port `6053`. Enter `lightbar_api_key` privately.
5. Turn the lamp on and place the board about 10–30 cm away. Try 20% / 3000 K, 80% / 6000 K and 53% / 4200 K. Check the actual light and the connection. A successful API response alone cannot confirm lamp reception.

For ESPHome Device Builder, copy the appropriate GitHub YAML from the table and merge the five entries from [secrets.example.yaml](secrets.example.yaml) into your private secrets. Keep the six hexadecimal digits of the ID quoted, including leading zeros. Each GitHub example pins the component to v0.3.0.

## Upgrade from v0.2.0

Back up the current configuration and working firmware. Keep the dial ID, Wi-Fi details, API key, OTA password, device name, board profile and partition layout. You can skip the receiver. Use the same upload method as before. On a custom single-app layout, preserve the existing app-only installation process.

- **Switch to BLE.** Start from the BLE example matching your build method. Select `xiaomi_lightbar_ble`, change Wi-Fi power saving to `light` and remove the old radio-specific SDK options. The dial ID stays under `xiaomi_lightbar_ble`. The individual button and slider definitions now belong under the corresponding `light` platform entry. Copy your original names and step sizes there to keep existing automations. Check the native light and both sliders after updating.
- **Stay on four channels.** Keep the existing schema. For the GitHub version, set the source to `github://cepheiden/esphome-xiaomi-lightbar@v0.3.0` with component `xiaomi_lightbar`. To switch back later, rebuild your saved four-channel configuration.

## Upgrade from v0.1.0

Existing button-only configurations still work. To add sliders to the four-channel configuration, copy the `brightness` and `color_temperature` entries from [lightbar.yaml](lightbar.yaml) under `xiaomi_lightbar`. For BLE follow the migration above.

## Development and credits

Run `python -m unittest -v` with the dependencies installed and a C compiler available as `cc`. Tests use simulated radio samples, temporary settings and mock devices. They do not operate a board or a lamp.

The [external components](https://esphome.io/components/external_components/) implement the same dial packet format. A target first selects the low end and then applies a level with a new counter. BLE uses LE 2M and compensates for Bluetooth whitening. The original radio sends 2 Mbit/s GFSK directly, repeating each command ten times per channel. Radiated power, emissions and maximum range have not been characterized. Use only your own equipment and observe local radio rules.

This independent project builds on [mb26-dev's BLE implementation](https://github.com/mb26-dev/esphome-xiaomi-lightbar-ble), [ESP-SDR](https://github.com/ESPARGOS/esp-sdr), [esp32-iq-tx](https://github.com/whstudio123/esp32-iq-tx) and [lamperez's protocol documentation](https://github.com/lamperez/xiaomi-lightbar-nrf24). See the [third-party notices](THIRD_PARTY_NOTICES.md) and [GPL-3.0-or-later license](LICENSE).
