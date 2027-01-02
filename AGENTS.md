# Install the Xiaomi Light Bar remote

Use this guide when the owner asks for an installation. For code, documentation or build-only requests, leave attached devices alone. Work from the root of a fresh checkout of [this repository](https://github.com/cepheiden/esphome-xiaomi-lightbar) on the default branch. The version tags contain the firmware as originally released and may lack these setup tools.

**ESP32-C6** — For a C6, follow the separate [C6 guide](examples/README.md) on `main` for identification, backup, configuration, installation and recovery. Confirm whether the owner wants Wi-Fi or experimental Thread. Use the existing dial ID or learn it on a separate, authorized S3. Never flash the S3 receiver, four-channel firmware or the S3 bootloader on a C6. The instructions below target the S3.

**Goal** — One dedicated ESP32-S3, an encrypted ESPHome connection to the same board, a native light, two sliders and seven buttons in Home Assistant for the BLE example, and a visible change confirmed by the owner. The [README](README.md) explains the hardware and limitations.

## 1. Choose the shortest path

- Confirm the lamp is the original MJGJD01YL and its paired rotary dial works. Ask only for missing details. Use the owner's language.
- **Already running this component?** Preserve the existing configuration, credentials, device identity and layout. Follow the upgrade section in the README. Skip receiver installation, key generation and factory flashing. Reuse the authorized update method, including any custom app-only process. Compare the candidate size against the current app partition before uploading. Keep the existing backend unless the owner wants the BLE upgrade. Copy custom names and step sizes from the old hub into the BLE light entry when switching. Never mix both radio components in one build. If the owner only wants to add an existing device to Home Assistant, go straight to step 7.
- **Known six-digit dial ID?** Skip the temporary receiver in step 4. A complete existing `secrets.yaml` can also skip step 5.
- **Unknown ID?** The same S3 can learn it. Explain that this requires two installations and a short period of turning the dial. Never guess an ID or use the sample packet from the tests.
- **No local USB access?** Prepare and validate the build with dummy values in a separate temporary checkout if necessary. Hand the hardware steps to a local runner. State exactly what remains unverified.

Keep credentials, IDs, logs, backups and firmware images local. Use the host's protected secret input or let the owner enter values in a private local terminal. Keep secrets out of chat, command arguments, screenshots, commits and build reports. Generated C++ and firmware contain credentials. Do not publish a configured build.

**New installation.** Use [lightbar-ble.yaml](lightbar-ble.yaml) by default. Keep Wi-Fi power saving set to `light`. Do not add a Bluetooth proxy, BLE tracker, ESP-NOW or the four-channel sender to the same config. The optional [lightbar.yaml](lightbar.yaml) four-channel firmware uses an exclusive radio session and reboots after each batch. To install that version, substitute `lightbar.yaml` in the commands below, omit `--ble` from the API check and expect two sliders plus five buttons.

## 2. Prepare a clean environment

Use a short local path without spaces and Python 3.13. The commands below use a POSIX shell. On Windows, use `py -3.13 -m venv .venv`, activate `.venv\Scripts\Activate.ps1` in PowerShell, use `$PORT = 'COM5'` with the actual port and save text output as UTF-8. Keep files in a private user directory.

```sh
git clone https://github.com/cepheiden/esphome-xiaomi-lightbar.git
cd esphome-xiaomi-lightbar
git rev-parse HEAD
umask 077
python3.13 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
esphome version
python -m esptool version
python -m serial.tools.list_ports -v
```

Skip the clone when already in the checkout. Expect ESPHome 2026.12.3 and esptool 5.7.0. Use [lightbar-ble.yaml](lightbar-ble.yaml) for local BLE builds. Both examples pin the tested ESP-IDF 5.5.5. Keep this version for the four-channel driver. The first compile downloads a toolchain and can take several minutes.

## 3. Identify and back up the board

Use the port that appeared when the owner plugged in the S3. On macOS prefer `/dev/cu.*`, on Linux look for `/dev/ttyACM*` or `/dev/ttyUSB*`. Resolve any ambiguity with the owner. Close serial monitors and disconnect ESP-WebSDR. Probing can reset the running application.

Replace the port below. Use a fresh private directory for each backup. If `.local/board` already exists, preserve it and select a new path throughout this guide. Stop on any failed command.

```sh
PORT=/dev/ttyACM0
mkdir -p .local
mkdir .local/board
python -m esptool --port "$PORT" flash-id
python -m esptool --chip esp32s3 --port "$PORT" get-security-info
python -m esptool --chip esp32s3 --port "$PORT" read-mac > .local/board/identity.txt
```

Confirm ESP32-S3, at least 4 MB physical flash and compatibility with the example board profile. Stop on a different chip, active flash encryption, secure boot, restricted download mode or uncertain protection status. Never use `--force`, change eFuses or work around a protected board. Follow the [esptool guide](https://docs.espressif.com/projects/esptool/en/latest/esp32s3/esptool/basic-commands.html) for the read operation.

```sh
python -m esptool --chip esp32s3 --port "$PORT" --baud 460800 --after no-reset read-flash 0 ALL .local/board/original.bin
python -m esptool --chip esp32s3 --port "$PORT" verify-flash 0 .local/board/original.bin
python -c "from pathlib import Path; import hashlib; p=Path('.local/board/original.bin'); print(p.stat().st_size, 'bytes'); p.with_suffix('.sha256').write_text(hashlib.sha256(p.read_bytes()).hexdigest())"
```

Require the byte count to match the **physical** flash size and [verify-flash](https://docs.espressif.com/projects/esptool/en/latest/esp32s3/esptool/advanced-commands.html) to pass. Keep the backup, SHA-256 and identity together in a durable private location outside a disposable checkout. Never replace a good backup with a later copy of the temporary receiver.

**Before writing**, identify the selected board and port to the owner. Explain that USB installation can replace the bootloader, partitions, application and data. Obtain approval for this specific board and the intended writes, including the receiver if needed, unless already granted. Recheck `read-mac` against the saved identity immediately before each write and after any reconnect. Stop on a mismatch. Do not issue a blanket flash erase.

## 4. Learn an unknown dial ID

Skip this section for a known ID. If the S3 already runs ESP-SDR v6 burst with RX16, skip the receiver flash and go to step 5 with `--learn`.

```sh
python -m tools.fetch_receiver
```

This downloads three ESP32-S3 files from the [official ESP-SDR installer](https://espargos.net/espsdr/app/flash.html) and checks their sizes and pinned SHA-256 digests. It never writes to the board. Only after all three checks pass, the identity matches and the owner has approved installation, use the following commands.

```sh
python -m esptool --chip esp32s3 --port "$PORT" write-flash 0x0 .local/esp-sdr/0-bootloader.bin 0x8000 .local/esp-sdr/1-partition-table.bin 0x10000 .local/esp-sdr/2-esp_sdr.bin
python -m esptool --chip esp32s3 --port "$PORT" verify-flash 0x0 .local/esp-sdr/0-bootloader.bin 0x8000 .local/esp-sdr/1-partition-table.bin 0x10000 .local/esp-sdr/2-esp_sdr.bin
```

**If the upstream download changes**, leave the digests alone. Build the [tested ESP-SDR revision](https://github.com/ESPARGOS/esp-sdr/tree/1e8715f04a7776cadf5767db8613c9cd23200b75#build-and-flash) in a separate directory and shell. Use its `esp32s3` profile and the ESP-IDF revision from [firmware-targets.json](https://github.com/ESPARGOS/esp-sdr/blob/1e8715f04a7776cadf5767db8613c9cd23200b75/firmware-targets.json). Follow its build and flash instructions using the confirmed port and the same backup and approval checks. Return to this checkout and its original virtual environment for ESPHome.

After boot, list ports again. Update `PORT` if it changed. Release BOOT and press RESET if needed. Keep other serial clients closed.

## 5. Create the private configuration

Use exactly one path below. The helper accepts hidden prompts in a local terminal or protected environment inputs `LIGHTBAR_WIFI_SSID`, `LIGHTBAR_WIFI_PASSWORD` and, for a known ID, `LIGHTBAR_REMOTE_ID`. Scope inputs to the helper process. Never paste credentials into shell commands. If there is no private input channel, have the owner run the appropriate command locally.

**Known ID** — Use the owner's six hexadecimal digits, including any leading zeros.

```sh
python -m tools.configure
```

**Unknown ID** — Have the owner ready to turn only their paired dial back and forth about 20 cm from the board. Start the command, enter the Wi-Fi details and tell them when listening begins. Rotate normally to change brightness. The receiver waits up to 90 seconds for three distinct counters with valid checksums.

```sh
python -m tools.configure --learn "$PORT"
```

Both paths create a private `secrets.yaml` with the five entries in [secrets.example.yaml](secrets.example.yaml). The tool generates a random 32-byte API key and a separate OTA password, preserves leading zeros and refuses to overwrite an existing file. If an existing configuration is incomplete, merge only the missing fields privately. Never use placeholder credentials on hardware.

## 6. Build, upload and verify

If another node on this network already uses `xiaomi-lightbar`, choose a unique ESPHome name in a private copy such as `desk.local.yaml` in the checkout root. Use that file throughout and pass `--name` to the checker. For a standard first installation, run the following from the repository root.

```sh
esphome config lightbar-ble.yaml > .local/board/validation.log 2>&1
esphome compile lightbar-ble.yaml > .local/board/build.log 2>&1
```

Check each exit code. Diagnose failures privately. Never use `--show-secrets`. Require a successful **new** build with the intended configuration. A failed build can leave an older image in the build directory.

Confirm the USB identity again. Use the exact serial port in the [ESPHome CLI](https://esphome.io/guides/cli/). The first installation needs the complete USB image with its partition layout. Never substitute an OTA image or hand-pick application offsets.

```sh
python -m esptool --chip esp32s3 --port "$PORT" read-mac
esphome upload lightbar-ble.yaml --device "$PORT"
```

Require a successful upload and flash verification, then allow up to a minute for the device to join Wi-Fi. Run the following read-only check.

```sh
python -m tools.check_device --ble --identity .local/board/identity.txt
```

The checker connects to the encrypted API on `xiaomi-lightbar.local:6053`, checks the USB MAC and looks for a 2700–6500 K light, seven buttons and both slider ranges with `--ble`. It never sends a lamp command. If mDNS fails, supply `--host` with the IP from the router's DHCP lease. For an intentionally customized set of controls, check the configured entities directly in Home Assistant.

## 7. Connect Home Assistant and test the lamp

1. Use authorized local Home Assistant access or guide the owner through **Settings → Devices & services → Add integration → ESPHome**. Prefer the discovered device. For manual setup, use the device hostname or IP and port `6053`. Enter `lightbar_api_key` from the private file in the encrypted API key field. Skip this step if the same device is already registered.
2. Check the expected controls. For BLE, verify the light entity, both sliders, the five original buttons, Sync Power and Resend Levels. The light initially assumes power is on. Use Sync Power to correct the displayed state without transmitting a toggle. Ask the owner to turn on the lamp, set medium brightness and place the board about 10–30 cm away. Confirm they are ready to observe the test.
3. For BLE, send **20% / 3000 K** via the native light, **80% / 6000 K** via the separate sliders, then **53% / 4200 K** via the light. Leave several seconds between observations. Check that the same encrypted API session stays connected. Check Home Assistant separately if authorized. BLE groups rapid changes after 120 ms and allows about 480 ms for both frames on one axis at the default setting. For the four-channel firmware, try Dimmer and Brighter, waiting for availability after each. Slider values sent within 700 ms of each other share one reboot.
4. Ask what changed visibly. A successful upload, a reported target or a successful radio log cannot establish lamp reception. Never retry Toggle automatically. Leave the light at the owner's preferred setting.

Report the build revision, backup and configuration locations, upload result, API check, Home Assistant setup and owner-confirmed observations. Separate passed checks from anything still untested. Keep the owner’s private files available for future updates and recovery.

## Troubleshooting and recovery

| Symptom | Next action |
| --- | --- |
| Missing or busy serial port | Check the data cable and USB connector, close browser serial sessions and list ports again. To enter download mode, hold BOOT, tap RESET and release BOOT. Reconfirm identity. |
| Intermittent backup or upload | Retry the affected operation at 115200 baud using `--baud 115200` for esptool or `--upload_speed 115200` for ESPHome. Keep each backup attempt separate. |
| Receiver times out | Confirm the S3 burst firmware with RX16, check the serial port, move the dial closer and rotate it repeatedly. If several dials are detected, isolate the owner's dial before retrying. |
| Build fails | Verify Python, ESPHome and ESP-IDF versions. Use a short path without spaces and a shell without another active IDF environment. Check disk space and network access. |
| API unavailable | Check 2.4 GHz credentials, the actual DHCP address, matching key and TCP 6053 reachability. Verify the USB identity before any further flash operation. |
| Wrong power shown in Home Assistant | The original dial sends no state back. For BLE, use Sync Power once to flip only the estimate. Resend Levels reapplies both displayed settings when the light appears on. |
| BLE setup or radio errors | Check the S3 variant, ESP-IDF, Wi-Fi power saving and conflicting Bluetooth components. Start with 240 ms per frame. Consider the four-channel example if reception remains unreliable. |
| Controls appear but lamp ignores them | Confirm the physical dial works, check the model, distance and learned ID, and wait between commands. Relearning requires the receiver again. Preserve the current setup first. |

**Rollback** replaces everything on the selected board with the original backup. Use it only when requested or already authorized. Confirm the same board, original flash capacity and unchanged security settings. Validate the saved digest before writing and stop on any error.

```sh
python -c "from pathlib import Path; import hashlib,sys; p=Path('.local/board/original.bin'); sys.exit(0 if hashlib.sha256(p.read_bytes()).hexdigest()==p.with_suffix('.sha256').read_text().strip() else 1)"
python -m esptool --chip esp32s3 --port "$PORT" --after no-reset write-flash 0 .local/board/original.bin
python -m esptool --chip esp32s3 --port "$PORT" verify-flash 0 .local/board/original.bin
```

After verification, reset the board and check that the original application boots.
