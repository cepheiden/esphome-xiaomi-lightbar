# SPDX-License-Identifier: GPL-3.0-or-later
"""Create private ESPHome settings once, using a known dial ID or the S3 receiver."""

import argparse
import base64
import getpass
import json
import os
import re
import secrets
import sys
import warnings
from pathlib import Path

from .learn import learn


def private_value(name, prompt):
    value = os.environ.get(name)
    if value is None:
        if not sys.stdin.isatty():
            raise ValueError(
                f"Supply {name} via a secret input or use a local terminal."
            )
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            value = getpass.getpass(prompt)
    if not value or "\n" in value or "\r" in value:
        raise ValueError(f"Expected a non-empty, single-line value for {name}.")
    return value


def configure(path, port=None):
    if path.exists() or path.is_symlink():
        raise FileExistsError("Keep the existing secrets.yaml. No changes made.")
    ssid = private_value("LIGHTBAR_WIFI_SSID", "2.4 GHz Wi-Fi name (hidden): ")
    password = private_value("LIGHTBAR_WIFI_PASSWORD", "Wi-Fi password (hidden): ")
    if port:
        remote = learn(port, 90)
    else:
        remote = private_value("LIGHTBAR_REMOTE_ID", "Six-digit hex dial ID (hidden): ")
    if not re.fullmatch(r"[a-fA-F0-9]{6}", remote):
        raise ValueError("Expected exactly six hexadecimal digits for the dial ID.")

    values = {
        "wifi_ssid": ssid,
        "wifi_password": password,
        "lightbar_api_key": base64.b64encode(secrets.token_bytes(32)).decode("ascii"),
        "lightbar_ota_password": secrets.token_hex(24),
        "lightbar_remote_id": remote.upper(),
    }
    # Preserve leading zeros, quotes and punctuation. Never truncate an existing file.
    content = "".join(
        f"{key}: {json.dumps(value, ensure_ascii=False)}\n"
        for key, value in values.items()
    )
    with open(
        path,
        "x",
        encoding="utf-8",
        opener=lambda name, flags: os.open(name, flags, 0o600),
    ) as file:
        file.write(content)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--learn",
        metavar="PORT",
        help="Listen to your dial via ESP-SDR for up to 90 seconds.",
    )
    args = parser.parse_args()
    try:
        configure(Path("secrets.yaml"), args.learn)
    except (OSError, EOFError, RuntimeError, ValueError, getpass.GetPassWarning) as err:
        raise SystemExit(str(err)) from None
    print(
        "Created private secrets.yaml. Keep this file for Home Assistant and future upgrades."
    )
