# SPDX-License-Identifier: GPL-3.0-or-later
"""Fetch the tested ESP-SDR receiver for the S3. Never open a serial port."""

import hashlib
from pathlib import Path
from urllib.request import Request, urlopen

# ESPARGOS/esp-sdr 1e8715f04a7776cadf5767db8613c9cd23200b75, profile esp32s3.
# The upstream web installer serves a rolling build. Fail if any part changes.
BASE = "https://espargos.net/espsdr/app/firmware/esp32s3/"
PARTS = {
    "0-bootloader.bin": (
        20896,
        "53d9b5d53ac6272723deb250056dda2d42c2d6183429109d67c5341759e9e622",
    ),
    "1-partition-table.bin": (
        3072,
        "7f00b6c042a89b15b0cac534f82ed988caf29278ff5700b0c511eb1b5bb7c820",
    ),
    "2-esp_sdr.bin": (
        676144,
        "3a5de9eed03a1c20647a1aaabd54d65d89509c6a65ac061bd9da181e03ad2e50",
    ),
}


def fetch(directory):
    images = {}
    for name, (size, digest) in PARTS.items():
        path = directory / name
        if path.exists():
            data = path.read_bytes()
        else:
            request = Request(
                BASE + name,
                headers={
                    "User-Agent": "esphome-xiaomi-lightbar (+https://github.com/cepheiden/esphome-xiaomi-lightbar)"
                },
            )
            with urlopen(request, timeout=30) as response:
                data = response.read(size + 1)
        if len(data) != size or hashlib.sha256(data).hexdigest() != digest:
            raise RuntimeError(
                f"Unexpected {name}. Stop and use the pinned source build in AGENTS.md."
            )
        images[path] = data
    directory.mkdir(mode=0o700, parents=True, exist_ok=True)
    for path, data in images.items():
        if not path.exists():
            with path.open("xb") as file:
                file.write(data)
        if path.read_bytes() != data:
            raise RuntimeError(
                f"Local file changed: {path.name}. Stop before flashing."
            )


if __name__ == "__main__":
    try:
        fetch(Path(".local/esp-sdr"))
    except (OSError, RuntimeError) as err:
        raise SystemExit(f"Receiver unavailable. {err}") from None
    print(
        "All three ESP32-S3 receiver images verified in .local/esp-sdr. No device writes."
    )
