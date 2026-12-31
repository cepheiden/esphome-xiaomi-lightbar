# SPDX-License-Identifier: GPL-3.0-or-later
"""Validate the public YAML in isolation, using temporary dummy credentials."""

import base64
import secrets
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


@unittest.skipUnless(shutil.which("esphome"), "Install ESPHome for configuration tests")
class ConfigurationTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        repo = Path(__file__).resolve().parents[1]
        shutil.copytree(repo / "components", self.root / "components")
        self.yaml = (repo / "lightbar.yaml").read_text()
        api_key = base64.b64encode(secrets.token_bytes(32)).decode()
        (self.root / "secrets.yaml").write_text(
            'wifi_ssid: "test-compile-only"\n'
            f'wifi_password: "{secrets.token_hex(12)}"\n'
            f'lightbar_api_key: "{api_key}"\n'
            f'lightbar_ota_password: "{secrets.token_hex(16)}"\n'
            'lightbar_remote_id: "000012"\n'
        )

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
