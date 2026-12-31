# SPDX-License-Identifier: GPL-3.0-or-later
"""Test the decoder with simulated samples. No radio required."""

import unittest

import numpy as np

from tools.receiver import WINDOWS, decode

# Public example from the CRC checksum section of lamperez/xiaomi-lightbar-nrf24.
EXAMPLE = bytes.fromhex("533914DD1C49341201B960FF7901003870")


def iq_example(packet, delta, phase):
    symbols = np.unpackbits(np.frombuffer(packet, np.uint8)).astype(float) * 2 - 1
    samples = np.repeat(symbols, 8)
    f = delta + 0.045 + 0.50 * np.convolve(samples, [0.2, 0.6, 0.2], mode="same")
    signal = np.exp(2j * np.pi * np.cumsum(f) / 16)
    rng = np.random.default_rng(42)
    noise = rng.normal(0, 0.09, (2, 4096))
    window = noise[0] + 1j * noise[1]
    start = 1104 + phase
    window[start : start + len(signal)] += signal
    return window


class ReceiverTest(unittest.TestCase):
    def test_capture(self):
        for center, channels in WINDOWS.items():
            for channel in channels:
                for phase in range(8):
                    offset = channel - center
                    self.assertEqual(
                        decode(iq_example(EXAMPLE, offset, phase), offset), {EXAMPLE}
                    )

    def test_wrong_crc_and_noise(self):
        wrong = EXAMPLE[:-1] + bytes([EXAMPLE[-1] ^ 1])
        self.assertFalse(decode(iq_example(wrong, 3, 2), 3))
        self.assertFalse(decode(np.zeros(4096, complex), 3))
