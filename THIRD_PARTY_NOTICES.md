[Upstream notices in Chinese](https://github.com/whstudio123/esp32-iq-tx/blob/cf88cb6ab367c9db44d5af81d85923cfc883751e/THIRD_PARTY_NOTICES.zh-CN.md) · **English**

# Attribution and licensing

Source in this repository is provided under GPL-3.0-or-later; see `LICENSE`.
Local extraction, integration and new API maintenance: mlinux.

## ESPARGOS / esp-sdr

- Project: [ESPARGOS/esp-sdr](https://github.com/ESPARGOS/esp-sdr).
- Reference commit: `e74f2a470972ec163c247f1fe88d32e08579242a`.
- Files: `main/targets/esp32s31/burst/receiver.c` and `s31_spectrum.h`.
- License: GPL-3.0-or-later.
- Used for S31 RF SRAM initialization, bank access and clock setup, subsequently verified in local TX experiments.
- Original RX, USB and spectrum applications were not imported.

Original authors and contributors retain their rights. The referenced files have no separate author
copyright line; this notice preserves the project and commit attribution without inventing names.

## ESP32SDR and local experiments

The historical project is [lozaning/ESP32SDR](https://github.com/lozaning/ESP32SDR).
Extraction was based on local development commit `eaf41f3c`; this does not imply that the local commit
was published to that remote. File mappings are in `docs/PROVENANCE.md`.

The E310 diagnostic receiver reuses the local `analyze.py` and `qam16_diagnose.py` approach: CP CFO,
fixed-root PSS correlation, FFT and pilot LS with linear interpolation.

## Algorithmic references

[srsRAN 4G](https://github.com/srsran/srsRAN_4G) provided substantial guidance for PSS
acquisition/tracking, CP-based CFO estimation, synchronization validation and receiver organization.
[OpenOFDM](https://github.com/jhshi/openofdm) and [openwifi](https://github.com/open-sdr/openwifi)
were references for the broader OFDM synchronization, training and equalization architecture.
These acknowledgements describe ideas and study references; this extraction does not import their
decoder implementations or RTL. They do not replace the direct-source attribution above.

## ESP-IDF

ESP-IDF is supplied by Espressif and its contributors. This component links RF test libraries,
ROM symbols and peripheral drivers provided by the selected SDK. No SDK source or vendor library
binary is copied into this repository. Those dependencies retain their own licensing terms.

## ESPHome Xiaomi Lightbar

The S3 driver in `components/xiaomi_lightbar` is adapted from
[whstudio123/esp32-iq-tx at cf88cb6](https://github.com/whstudio123/esp32-iq-tx/tree/cf88cb6ab367c9db44d5af81d85923cfc883751e/firmware).
The notices above are retained from upstream. Local changes on 2026-12-31
flatten the S3 code into the ESPHome component, release the existing Wi-Fi
driver at shutdown and select the three required oscillator settings between
bursts. The S31 backend, its measurement tools and ESP-IDF binaries are
not included.

The packet encoder and decoder implement the protocol documented by
[lamperez](https://github.com/lamperez/xiaomi-lightbar-nrf24). The checksum
test uses the public example from that documentation. The optional dial
reader implements the [ESP-SDR v6 serial protocol](https://github.com/ESPARGOS/esp-sdr/blob/1e8715f04a7776cadf5767db8613c9cd23200b75/docs/protocol.md).

## BLE advertising and native light

[mb26-dev/esphome-xiaomi-lightbar-ble at 018f531](https://github.com/mb26-dev/esphome-xiaomi-lightbar-ble/tree/018f531eb8e02c62b9cc99ef2806d63acf254514)
by mb26-dev, GPL-3.0-or-later, supplied the BLE 5 transport, whitening,
native light output and protocol tests. The upstream project credits
WazaBee research for the cross-protocol transmission idea and
[lamperez](https://github.com/lamperez/xiaomi-lightbar-nrf24) for the lamp protocol.

Files imported on 2027-01-01 are in `components/xiaomi_lightbar_ble/` and
`tests/test_ble.py` (upstream `tests/test_proto.py`). Local changes include
Wi-Fi and duration validation, bounded advertising, a lower requested
transmit power, completion logging, controls compatible with older
configurations, and synchronization with the native light. See [LICENSE](LICENSE).
