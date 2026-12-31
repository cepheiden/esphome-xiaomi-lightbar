# SPDX-License-Identifier: GPL-3.0-or-later
"""Verify the encrypted ESPHome API and controls without sending lamp commands."""

import argparse
import asyncio
import logging
import re
from pathlib import Path

import yaml
from aioesphomeapi import (
    APIClient,
    APIConnectionError,
    ButtonInfo,
    NumberInfo,
    NumberMode,
)


class VerificationError(ValueError):
    """A diagnostic safe to show to the installer."""


def read_mac(identity):
    addresses = set(re.findall(r"\b(?:[0-9a-f]{2}:){5}[0-9a-f]{2}\b", identity.lower()))
    if len(addresses) != 1:
        raise VerificationError(
            "Expected one ESP32-S3 MAC in the saved read-mac output."
        )
    return addresses.pop()


def validate_controls(entities):
    buttons = [e for e in entities if isinstance(e, ButtonInfo)]
    numbers = [e for e in entities if isinstance(e, NumberInfo)]
    ranges = {
        (e.min_value, e.max_value, e.step, e.unit_of_measurement)
        for e in numbers
        if e.mode == NumberMode.SLIDER
    }
    if (
        len(buttons) != 5
        or len(numbers) != 2
        or ranges != {(0, 100, 1, "%"), (2700, 6500, 100, "K")}
    ):
        raise VerificationError(
            "Expected the two sliders and five buttons from lightbar.yaml."
        )


async def check(host, name, mac, key):
    client = APIClient(host, 6053, noise_psk=key, expected_name=name)
    try:
        async with asyncio.timeout(15):
            await client.connect(login=True, log_errors=False)
            device = await client.device_info()
            if device.mac_address.lower() != mac:
                raise VerificationError(
                    "ESPHome device and USB board identities differ."
                )
            entities, _ = await client.list_entities_services()
            validate_controls(entities)
    finally:
        await client.disconnect()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--identity", type=Path, required=True, help="Local output of esptool read-mac"
    )
    parser.add_argument("--name", default="xiaomi-lightbar")
    parser.add_argument("--host", help="Host or IP address, defaults to NAME.local")
    args = parser.parse_args()
    logging.disable(logging.CRITICAL)
    try:
        expected = read_mac(args.identity.read_text(encoding="utf-8"))
        key = yaml.safe_load(Path("secrets.yaml").read_text(encoding="utf-8"))[
            "lightbar_api_key"
        ]
        asyncio.run(check(args.host or args.name + ".local", args.name, expected, key))
    except VerificationError as err:
        raise SystemExit(str(err)) from None
    except (
        APIConnectionError,
        OSError,
        yaml.YAMLError,
        KeyError,
        TypeError,
        ValueError,
    ) as err:
        # Even parsing/transport exceptions can contain secrets or network details.
        raise SystemExit(
            f"Verification failed ({type(err).__name__}). Check the identity file, network, API key and controls."
        ) from None
    print(
        "Encrypted API verified. USB identity matches. Found five buttons and both sliders."
    )
