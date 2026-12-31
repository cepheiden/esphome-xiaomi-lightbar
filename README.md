# Xiaomi Monitor Light Bar for ESPHome

Control the original **Xiaomi Mi Computer Monitor Light Bar (MJGJD01YL)** from Home Assistant with a single **ESP32-S3**. The board uses its built-in radio to send commands for your paired dial. The dial keeps working. No extra radio module, soldering, cloud service or HACS installation is required.

**Experimental · [Firmware v0.2.0](https://github.com/cepheiden/esphome-xiaomi-lightbar/releases/tag/v0.2.0) · [Installation guide for agents](AGENTS.md) · [ESPHome configuration](lightbar.yaml)**

## Set it up with a coding agent

Connect the ESP32-S3 to your computer with a USB data cable. Give a coding agent that can run local commands and access USB this prompt.

```text
Set up my ESP32-S3 for Home Assistant using https://github.com/cepheiden/esphome-xiaomi-lightbar
Follow AGENTS.md, confirm before flashing and help me test the lamp.
```

The agent can prepare the software, program the board and check the connection. You will need to identify the right board if several are connected, approve replacing its firmware, supply Wi-Fi details privately and watch the lamp. If you do not know your dial ID, the agent will ask you to turn the dial near the board for a few seconds. **You only need one S3.** It runs a temporary receiver first, then ESPHome.

A cloud-only agent can prepare a build. USB flashing and checking the local network require access to your computer or a local runner.

## Check compatibility

| Item | What you need |
| --- | --- |
| Lamp | First-generation MJGJD01YL with a working, paired 2.4 GHz rotary dial. The 1S and other models are untested. |
| Board | Dedicated ESP32-S3 with at least 4 MB flash. The example uses the `esp32-s3-devkitc-1` profile. The original ESP32, S2, C3 and S31 are unsupported. |
| Network | 2.4 GHz Wi-Fi and a Home Assistant instance that can reach the board on TCP port 6053. |
| Computer | USB data cable, Git, Python 3.13 and internet access for the first build. Close serial monitors and disconnect any browser using the port. |

Installing the example over USB can replace the bootloader, partition table, application and stored data. Use a board you own and can dedicate to this project. Keep the backup, private configuration and compiled images off public services.

## What appears in Home Assistant

| Control | Behavior | Tested on the lamp |
| --- | --- | --- |
| Brightness | 0–100% across 16 levels. **0% is the lowest lit level.** | Yes |
| Color temperature | Approximately 2700–6500 K across 16 levels, warm to cool | Yes |
| Brighter / Dimmer | Relative brightness, two steps by default | Yes |
| Cooler / Warmer | Relative color temperature, one step by default | Packet tests only |
| Toggle | Switch power on or off | Packet tests only |

**Drag to the target, then release.** After 700 ms without another slider change, the board sends the latest value for each changed slider. Adjust both within that window to share a single Wi-Fi interruption. Each transmission batch uses the radio exclusively and reboots the S3. In three tests the encrypted API returned in 2.9–4.0 seconds. Home Assistant can take longer. Wait for reconnection before sending another command.

**The sliders show estimates.** The lamp sends no state back. Home Assistant shows the nearest supported target and cannot track changes made with the original dial. Moving a slider sets a fresh target regardless of the previous position. Estimates survive a command reboot. After a power loss each estimate is unknown until you set it again.

## Install it yourself

The [step-by-step guide](AGENTS.md) includes the exact commands for USB discovery, a verified full backup, temporary receiver installation, dial learning, ESPHome installation, verification and recovery. You can follow it without an agent.

1. Clone the repository and install [requirements.txt](requirements.txt) in a Python 3.13 virtual environment. Follow the board identification and backup steps before any flash operation.
2. **Known dial ID** — Run `python -m tools.configure` from the repository root. **Unknown dial ID** — Follow the receiver instructions first, then run `python -m tools.configure --learn PORT`. Replace `PORT` with the actual USB port.
3. The tool writes [the five settings](secrets.example.yaml) to a private `secrets.yaml`, including a new API key and OTA password. Keep this file for updates. Build with `esphome compile lightbar.yaml` and install the verified configuration with `esphome upload lightbar.yaml --device PORT`.
4. In Home Assistant, open **Settings → Devices & services**. Configure the discovered **Xiaomi Monitor Light Bar**, or add the [ESPHome integration](https://www.home-assistant.io/integrations/esphome/) with `xiaomi-lightbar.local` or the board's IP address and port `6053`. Enter `lightbar_api_key` privately when prompted.
5. Turn the light on at medium brightness and place the S3 about 10–30 cm from it. Try **Dimmer**, wait for the device to reconnect and try **Brighter**. Confirm that the lamp actually changed.

**Using ESPHome Device Builder?** Once you have the dial ID and a verified backup, copy [lightbar-github.yaml](lightbar-github.yaml) into Device Builder. Merge the five entries from [secrets.example.yaml](secrets.example.yaml) into its private secrets file. Keep the six hexadecimal digits of the ID quoted, including leading zeros. The GitHub example pins the component to v0.2.0. The local example uses the checked-out source.

## Upgrade from v0.1.0

Keep your existing Wi-Fi details, API key, OTA password, dial ID, device name, button names and partition layout. For the GitHub configuration, change the source to `github://cepheiden/esphome-xiaomi-lightbar@v0.2.0`. Add either or both optional entries inside the existing `xiaomi_lightbar` block, then rebuild and update through your existing ESPHome installation.

```yaml
  brightness:
    name: Brightness
    mode: slider
  color_temperature:
    name: Color temperature
    mode: slider
```

Button-only configurations still work. The four relative buttons accept `steps` from 1 to 4. Omitting it selects one step.

## How it works

The ESPHome [external component](https://esphome.io/components/external_components/) sends 2 Mbit/s GFSK frames on 2406, 2415, 2443 and 2468 MHz, repeating each command ten times per channel. Each absolute target uses two commands with separate counters. The first selects the low end of the range and the second applies the desired level. The firmware never replays a queued command after reboot.

The driver uses internal ESP-IDF interfaces. Keep **ESPHome 2026.12.3** and **ESP-IDF 5.5.5** for the tested configuration. Reserve the board for the lamp and avoid BLE and ESP-NOW. Frequency correction was measured with one dial. Radiated power, emissions and maximum range have not been characterized. The Wi-Fi power setting does not calibrate lamp transmissions. Use only with your own equipment and observe local radio rules.

## Development and credits

Run `python -m unittest -v` from the checkout with the dependencies installed and a C compiler available as `cc`. Tests use simulated radio samples, temporary settings and mock devices. They do not flash a board or operate a lamp.

This independent project builds on [ESP-SDR](https://github.com/ESPARGOS/esp-sdr), [esp32-iq-tx](https://github.com/whstudio123/esp32-iq-tx) and [lamperez's protocol documentation](https://github.com/lamperez/xiaomi-lightbar-nrf24). See the [third-party notices](THIRD_PARTY_NOTICES.md) and [GPL-3.0-or-later license](LICENSE).
