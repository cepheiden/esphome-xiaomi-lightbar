# SPDX-License-Identifier: GPL-3.0-or-later
"""Exercise the local installer without connecting to a board, network or dial."""

import base64
import hashlib
import io
import os
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import AsyncMock, patch

import yaml
from aioesphomeapi import ButtonInfo, ColorMode, LightInfo, NumberInfo, NumberMode

from tools import check_device, configure, fetch_receiver


class SetupTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.path = self.root / "secrets.yaml"
        self.env = {
            "LIGHTBAR_WIFI_SSID": "desk #1",
            "LIGHTBAR_WIFI_PASSWORD": 'test: "private" #1',
            "LIGHTBAR_REMOTE_ID": "000123",
        }
        self.enterContext(patch.dict(os.environ, self.env))

    def test_create_once(self):
        with redirect_stdout(io.StringIO()) as output:
            configure.configure(self.path)
        self.assertEqual(output.getvalue(), "")
        data = yaml.safe_load(self.path.read_text())
        self.assertEqual(data["wifi_ssid"], self.env["LIGHTBAR_WIFI_SSID"])
        self.assertEqual(data["wifi_password"], self.env["LIGHTBAR_WIFI_PASSWORD"])
        self.assertEqual(data["lightbar_remote_id"], "000123")
        self.assertEqual(
            len(base64.b64decode(data["lightbar_api_key"], validate=True)), 32
        )
        self.assertEqual(len(bytes.fromhex(data["lightbar_ota_password"])), 24)
        if os.name == "posix":
            self.assertEqual(self.path.stat().st_mode & 0o077, 0)
        with patch.object(configure, "learn") as learn:
            with self.assertRaises(FileExistsError):
                configure.configure(self.path, "port")
            learn.assert_not_called()
        self.assertEqual(yaml.safe_load(self.path.read_text()), data)

    def test_learn_uses_receiver_and_preserves_leading_zero(self):
        with patch.object(configure, "learn", return_value="0abcde") as learn:
            configure.configure(self.path, "port")
        learn.assert_called_once_with("port", 90)
        self.assertEqual(
            yaml.safe_load(self.path.read_text())["lightbar_remote_id"], "0ABCDE"
        )

    def test_no_partial_file_on_bad_id_or_failed_capture(self):
        os.environ["LIGHTBAR_REMOTE_ID"] = "12345"
        with self.assertRaises(ValueError):
            configure.configure(self.path)
        with (
            patch.object(configure, "learn", side_effect=RuntimeError),
            self.assertRaises(RuntimeError),
        ):
            configure.configure(self.path, "port")
        self.assertFalse(self.path.exists())

    def test_thread_settings(self):
        dataset = "000300000f"
        os.environ["LIGHTBAR_THREAD_TLV"] = dataset
        configure.configure(self.path, thread=True)
        data = yaml.safe_load(self.path.read_text())
        self.assertEqual(set(data), {"thread_tlv", "lightbar_remote_id", "lightbar_api_key"})
        self.assertEqual(data["thread_tlv"], dataset)
        self.assertEqual(len(base64.b64decode(data["lightbar_api_key"], validate=True)), 32)
        with self.assertRaises(FileExistsError):
            configure.configure(self.path)

    def test_bad_thread_hex_leaves_no_file(self):
        for value in ("abc", "not-hex", "ff" * 255):
            os.environ["LIGHTBAR_THREAD_TLV"] = value
            with self.assertRaises(ValueError) as error:
                configure.configure(self.path, thread=True)
            self.assertNotIn(value, str(error.exception))
            self.assertFalse(self.path.exists())

    def test_receiver_integrity(self):
        data = b"example"
        part = (len(data), hashlib.sha256(data).hexdigest())
        target = self.root / "receiver"
        with (
            patch.object(fetch_receiver, "PARTS", {"a.bin": part, "b.bin": part}),
            patch.object(fetch_receiver, "urlopen") as download,
        ):
            download.side_effect = [io.BytesIO(data), io.BytesIO(b"changed")]
            with self.assertRaises(RuntimeError):
                fetch_receiver.fetch(target)
            self.assertFalse(target.exists())
            download.side_effect = [io.BytesIO(data), io.BytesIO(data)]
            fetch_receiver.fetch(target)
            self.assertEqual((target / "a.bin").read_bytes(), data)
            (target / "b.bin").write_bytes(b"changed")
            with self.assertRaises(RuntimeError):
                fetch_receiver.fetch(target)
            self.assertEqual(download.call_count, 4)


class DeviceTest(unittest.IsolatedAsyncioTestCase):
    def test_c6_base_mac_and_eui64(self):
        eui = "00:11:22:ff:fe:33:44:55"
        base = "00:11:22:33:44:55"
        output = f"MAC: {eui}\nBASE MAC: {base}\nMAC_EXT: ff:fe\n"
        self.assertEqual(check_device.read_mac(output * 2), base)
        with self.assertRaises(ValueError):
            check_device.read_mac(f"MAC: {eui}")

    def test_usb_identity(self):
        mac = bytes(range(10, 16)).hex(":")
        self.assertEqual(check_device.read_mac(f"MAC: {mac.upper()}\nMAC: {mac}"), mac)
        for text in ("", mac + "\n" + bytes(range(6)).hex(":")):
            with self.assertRaises(ValueError):
                check_device.read_mac(text)

    async def test_check_is_read_only_and_rejects_another_board(self):
        api = AsyncMock()
        api.device_info.return_value.mac_address = "board"
        entities = [ButtonInfo() for _ in range(5)] + [
            NumberInfo(
                min_value=0,
                max_value=100,
                step=1,
                mode=NumberMode.SLIDER,
                unit_of_measurement="%",
            ),
            NumberInfo(
                min_value=2700,
                max_value=6500,
                step=100,
                mode=NumberMode.SLIDER,
                unit_of_measurement="K",
            ),
        ]
        api.list_entities_services.return_value = (entities, [])
        with patch.object(check_device, "APIClient", return_value=api):
            with self.assertRaisesRegex(ValueError, "identities"):
                await check_device.check("host", "name", "other", "key")
            api.list_entities_services.assert_not_called()
            await check_device.check("host", "name", "board", "key")
            with self.assertRaisesRegex(ValueError, "buttons"):
                check_device.validate_controls(entities, ble=True)
            extra = [ButtonInfo(), ButtonInfo()]
            with self.assertRaisesRegex(ValueError, "tunable"):
                check_device.validate_controls(entities + extra, ble=True)
            bar = LightInfo(
                supported_color_modes=[ColorMode.COLOR_TEMPERATURE],
                min_mireds=1e6 / 6500,
                max_mireds=1e6 / 2700,
            )
            check_device.validate_controls(entities + extra + [bar], ble=True)
            with self.assertRaisesRegex(ValueError, "tunable"):
                check_device.validate_controls(
                    entities + extra + [LightInfo()], ble=True
                )
            entities.pop()
            with self.assertRaisesRegex(ValueError, "sliders"):
                await check_device.check("host", "name", "board", "key")
        api.number_command.assert_not_called()
        api.button_command.assert_not_called()
        api.light_command.assert_not_called()
        self.assertEqual(api.disconnect.await_count, 3)
