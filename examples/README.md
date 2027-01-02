# ESP32-C6 with Wi-Fi or Thread

These experimental examples on `main` control the original **Xiaomi MJGJD01YL**. Both use the same BLE advertising technique as the [S3 sender](../README.md#choose-a-sender). Wi-Fi or Thread carries encrypted ESPHome API commands from Home Assistant to the C6. The C6 sends the dial's proprietary 2.4 GHz commands to the lamp. The lamp needs no Bluetooth pairing or Matter setup.

| Choose one network | Build from the repository root | Requirements |
| --- | --- | --- |
| Wi-Fi | [lightbar-c6-wifi.yaml](../lightbar-c6-wifi.yaml) | 2.4 GHz Wi-Fi with `power_save_mode: light` |
| Thread | [lightbar-c6-thread.yaml](../lightbar-c6-thread.yaml) | Thread border router, active dataset and working IPv6 routing from the API client |

Both load [c6-common.yaml](c6-common.yaml) with the board settings, one light, two sliders and seven buttons. Use one configuration per board. The v0.3.0 tag and its Device Builder examples target the S3. The four-channel sender and the ESP-SDR receiver in this repository are S3-only.

**Reliability caveat.** We saw the lamp respond over both networks. The Thread device intermittently became unavailable in Home Assistant and over the direct API. Test at the intended location before relying on it for automations.

## What we measured

We used one 8 MB ESP32-C6 development board, one USB power meter and the same lamp. Readings cover the controller board only. Battery life remains untested.

| Network | USB power source | Observed input power |
| --- | --- | --- |
| Wi-Fi | Wall supply | 150–180 mW at idle |
| Thread | Computer with USB data active | About 90 mW |
| Thread | Wall supply | About 35 mW at idle, including times when the API was unreachable |
| Thread | Wall supply, after lifting the board | About 45 mW when the connection returned |

During one connection loss the meter briefly showed 350 mW. The first successful encrypted Thread API check after changing power sources took about four minutes. In a separate connected 60-second window, the firmware reported 48.2 seconds in light sleep. USB data can keep the chip awake, so use a separate power supply when measuring idle consumption.

On Thread we sent **20% / 3000 K**, **80% / 6000 K**, then **53% / 4200 K**. One run ended with six additional transmissions and a reported brightness of 40%. The cause is unknown. A repeat using the native light for all three commands produced the expected visible changes. The final setting held for 30 seconds. The lamp never reports its state.

Later, mDNS still returned the expected address while six consecutive direct API checks timed out. Connectivity returned when the board was lifted slightly. That single observation leaves placement, routing and sleep behavior open as possible factors. The successful lamp tests used the encrypted ESPHome API directly. We have not established long-term Home Assistant availability.

The public examples use the standard ESPHome partition layout. Both were compiled with dummy credentials. The hardware measurements came from local builds with the same radio and power settings, a board-specific partition layout and extra diagnostics. Those private builds are not distributed.

## Install on a dedicated C6

If you're using a coding agent, give it this prompt. Replace Thread with Wi-Fi if that's the network you want.

```text
Set up my 8 MB ESP32-C6 for Thread using https://github.com/cepheiden/esphome-xiaomi-lightbar on main.
Follow AGENTS.md and examples/README.md. Verify a full backup and ask before flashing.
Keep my network credentials private. Preserve existing Home Assistant entries and ask before changing them.
Check the encrypted ESPHome API and help me confirm the lamp responds after an idle period.
```

Use the `main` branch and run commands from the repository root. Start with the Python environment in [AGENTS.md, step 2](../AGENTS.md#2-prepare-a-clean-environment). The examples use ESPHome 2026.12.3, ESP-IDF 5.5.5 and the `esp32-c6-devkitc-1` profile with 8 MB flash.

### 1. Identify and back up the board

Use the actual serial port in place of the example. Close serial monitors first. Keep each board's backup in a fresh private directory. Stop on any failed command.

```sh
umask 077
PORT=/dev/ttyACM0
BACKUP=.local/c6-original
mkdir -p .local &&
mkdir "$BACKUP" &&
python -m esptool --port "$PORT" flash-id &&
python -m esptool --chip esp32c6 --port "$PORT" get-security-info &&
python -m esptool --chip esp32c6 --port "$PORT" read-mac > "$BACKUP/identity.txt"
```

Confirm an ESP32-C6 with 8 MB physical flash. Check the **BASE MAC** against the intended board. Stop on secure boot, flash encryption, restricted download mode or an uncertain identity. Keep the S3 and its backups separate.

```sh
python -m esptool --chip esp32c6 --port "$PORT" --baud 460800 --after no-reset read-flash 0 ALL "$BACKUP/original.bin" &&
python -m esptool --chip esp32c6 --port "$PORT" verify-flash 0 "$BACKUP/original.bin" &&
python - "$BACKUP/original.bin" <<'PY'
import hashlib, pathlib, sys
p = pathlib.Path(sys.argv[1])
if p.stat().st_size != 8388608:
    sys.exit("Expected an 8 MB backup")
p.with_suffix(".sha256").write_text(hashlib.sha256(p.read_bytes()).hexdigest())
PY
```

Require successful verification. Keep a second private copy outside the checkout. A USB installation can replace the bootloader, partitions, apps and data. For an existing installation, preserve its credentials and layout and use its authorized update procedure. Never install a generic factory image over a custom layout.

### 2. Prepare private settings

Use the six hexadecimal digits of your paired dial ID. If unknown, learn it using a **separate S3** and [the receiver instructions](../AGENTS.md#4-learn-an-unknown-dial-id). Never put the receiver on the C6. Use a fresh checkout for a second board so each has its own API key. Keep `secrets.yaml`, backups, build directories, compiled images and logs private.

**Wi-Fi** — Set `CONFIG=lightbar-c6-wifi.yaml` and run `python -m tools.configure`. The C6 uses the generated API key for encrypted OTA as well. The extra OTA password generated for the S3 is unused here.

**Thread** — Set `CONFIG=lightbar-c6-thread.yaml` and run `python -m tools.configure --thread`. Enter the complete active operational dataset as a hex TLV string from the intended [Home Assistant Thread network](https://www.home-assistant.io/integrations/thread/). Treat it like a password. The tool prompts privately and writes `thread_tlv`, `lightbar_remote_id` and a new `lightbar_api_key`. For unattended setup use protected inputs `LIGHTBAR_THREAD_TLV` and `LIGHTBAR_REMOTE_ID`. Existing files are never overwritten.

When switching networks on an existing C6, preserve its node name, API key and dial ID. Add the missing network settings privately. ESPHome can reuse a previously stored Thread dataset. Check the intended network before choosing to replace stored credentials.

### 3. Build, install and verify

For a fresh installation, build first and confirm the board and intended writes with the owner. Compare the base MAC with the saved identity immediately before uploading. Stop if it differs.

```sh
esphome compile "$CONFIG" &&
python -m esptool --chip esp32c6 --port "$PORT" read-mac
```

Only continue after a successful build, a matching identity and approval to flash.

```sh
esphome upload "$CONFIG" --device "$PORT" &&
python -m tools.check_device --ble --name xiaomi-lightbar-c6 --identity "$BACKUP/identity.txt"
```

The last command checks the encrypted API without sending lamp commands. Allow time for the network to attach. If needed, add `--host` with the board's routable address. For Thread, check IPv6 routing and TCP port 6053 from the client. A visible mDNS record alone does not establish reachability.

In Home Assistant, add **ESPHome** using `xiaomi-lightbar-c6.local` and the API key. If the chip already has an entry, check its hardware identity before reconfiguring it. Ask before changing an existing device. Follow the [visible lamp test](../AGENTS.md#7-connect-home-assistant-and-test-the-lamp), using the native light for all three settings on Thread. Repeat after an idle period on the intended power supply. Never retry a power toggle automatically.

## How sleep affects response time

The Thread example uses a [sleepy end device](https://esphome.io/components/openthread/). Its parent buffers incoming requests until the next poll. The idle interval is 500 ms. Once a lamp command arrives, the component polls every 100 ms for eight seconds after the last command, then restores the configured interval. Intervals of 100 ms or less are left alone. The first command can still wait for the idle poll. Radio transmission time is additional.

For a placement check, keep the same supply and compare API availability at different positions. For a sleep comparison, keep the position fixed. The default ESPHome API timeout can reboot an unattended device after 15 minutes without a connected client. Account for this when testing without Home Assistant.

The [XIAO Thread low-power project by LocalizedTech](https://github.com/LocalizedTech/xiao-thread-low-power) inspired this experiment. The measurements above are from our own C6 development board.

## Recovery

Use the original backup only with the owner's approval. Confirm the same C6, base MAC, flash size and security status again. Restoring replaces **all 8 MB**. Verify the saved digest before writing and verify the flash before resetting.

```sh
python -c 'import hashlib,sys,pathlib; p=pathlib.Path(sys.argv[1]); sys.exit(0 if p.stat().st_size==8388608 and hashlib.sha256(p.read_bytes()).hexdigest()==p.with_suffix(".sha256").read_text().strip() else 1)' "$BACKUP/original.bin" &&
python -m esptool --chip esp32c6 --port "$PORT" --after no-reset write-flash 0 "$BACKUP/original.bin" &&
python -m esptool --chip esp32c6 --port "$PORT" verify-flash 0 "$BACKUP/original.bin"
```
