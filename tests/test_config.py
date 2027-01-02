# SPDX-License-Identifier: GPL-3.0-or-later
"""Validate the public YAML in isolation, using temporary dummy credentials."""

import os
import secrets
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tools.configure import configure


@unittest.skipUnless(shutil.which("esphome"), "Install ESPHome for configuration tests")
class ConfigurationTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        repo = Path(__file__).resolve().parents[1]
        shutil.copytree(repo / "components", self.root / "components")
        (self.root / "examples").mkdir()
        shutil.copy(repo / "examples/c6-common.yaml", self.root / "examples")
        self.yaml = (repo / "lightbar.yaml").read_text()
        self.ble = (repo / "lightbar-ble.yaml").read_text()
        self.c6_wifi = (repo / "lightbar-c6-wifi.yaml").read_text()
        self.c6_thread = (repo / "lightbar-c6-thread.yaml").read_text()
        with patch.dict(
            os.environ,
            {
                "LIGHTBAR_WIFI_SSID": "test-compile-only",
                "LIGHTBAR_WIFI_PASSWORD": secrets.token_hex(12),
                "LIGHTBAR_REMOTE_ID": "000012",
            },
        ):
            configure(self.root / "secrets.yaml")

    def validate(self, config, error=None):
        (self.root / "test.yaml").write_text(config)
        result = subprocess.run(
            ["esphome", "config", "test.yaml"],
            cwd=self.root,
            check=False,
            capture_output=True,
            text=True,
            timeout=60,
        )
        output = result.stdout + result.stderr
        if error is None:
            self.assertEqual(result.returncode, 0, output)
        else:
            self.assertNotEqual(result.returncode, 0)
            self.assertIn(error, output)

    def test_complete_config(self):
        self.validate(self.yaml)

    def test_ble_config(self):
        self.validate(self.ble)
        self.validate(self.ble.split("    brightness:", 1)[0])

    def test_c6_wifi(self):
        self.validate(self.c6_wifi)
        self.validate(self.c6_wifi.replace("mode: light", "mode: none"), "power_save_mode")

    def test_c6_thread_without_wifi_credentials(self):
        path = self.root / "secrets.yaml"
        path.unlink()
        with patch.dict(
            os.environ,
            {"LIGHTBAR_THREAD_TLV": "000300000f", "LIGHTBAR_REMOTE_ID": "000012"},
            clear=True,
        ):
            configure(path, thread=True)
        self.validate(self.c6_thread)
        self.validate(self.c6_thread + "\nesp32_ble:\n", "esp32_ble")
        self.validate(
            self.c6_thread.replace("MTD", "FTD").replace("  poll_period: 500ms\n", ""),
            "as an MTD",
        )

    def test_c6_only_supports_the_ble_sender(self):
        self.validate(self.yaml.replace("esp32-s3-devkitc-1", "esp32-c6-devkitc-1"), "ESP32S3")

    def test_ble_needs_light_platform(self):
        self.validate(self.ble.split("\nlight:", 1)[0], "exactly one")

    def test_ble_coexistence(self):
        self.validate(self.ble.replace("mode: light", "mode: none"), "power_save_mode")
        self.validate(self.ble + "\nesp32_ble:\n", "esp32_ble")
        self.validate(self.ble.replace("esp32-s3-devkitc-1", "esp32dev"), "ESP32S3")

    def test_ble_input_bounds(self):
        self.validate(self.ble.replace("steps: 2", "steps: 5"), "at most 4")
        self.validate(
            self.ble.replace("!secret lightbar_remote_id", '"00000g"'), "six hex digits"
        )
        for duration in ["39ms", "1001ms"]:
            self.validate(
                self.ble.replace(
                    "  remote_id:", f"  send_time: {duration}\n  remote_id:"
                ),
                "send_time",
            )

    def test_github_examples_match_local(self):
        repo = Path(__file__).resolve().parents[1]
        for stem, local in [("lightbar", self.yaml), ("lightbar-ble", self.ble)]:
            github = (repo / f"{stem}-github.yaml").read_text()
            self.assertEqual(
                github,
                local.replace(
                    "source:\n      type: local\n      path: components",
                    "source: github://cepheiden/esphome-xiaomi-lightbar@v0.3.0",
                ),
            )

    def test_bad_id(self):
        self.validate(
            self.yaml.replace("!secret lightbar_remote_id", '"12345"'), "six-digit hex"
        )

    def test_step_limit(self):
        self.validate(self.yaml.replace("steps: 2", "steps: 5"), "at most 4")

    def test_wrong_chip(self):
        self.validate(self.yaml.replace("esp32-s3-devkitc-1", "esp32dev"), "ESP32S3")

    def test_incompatible_idf(self):
        self.validate(self.yaml.replace("5.5.5", "6.1.1"), "requires ESP-IDF 5.5.5")

    def test_v1_buttons_still_work(self):
        before, tail = self.yaml.split("  brightness:", 1)
        self.validate(before + "  toggle:" + tail.split("  toggle:", 1)[1])

    def test_slider_only(self):
        self.validate(self.yaml.split("  toggle:", 1)[0])
