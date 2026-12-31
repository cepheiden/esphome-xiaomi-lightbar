# SPDX-License-Identifier: GPL-3.0-or-later
"""Check the C waveform generator against the decoder without transmitting."""

import ctypes as ct
import subprocess
import tempfile
import unittest
from pathlib import Path

import numpy as np

from tests.test_receiver import EXAMPLE
from tools.receiver import decode


class SendTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        tmp = tempfile.TemporaryDirectory()
        cls.addClassCleanup(tmp.cleanup)
        lib = Path(tmp.name) / "lamp.dylib"
        subprocess.run(
            [
                "cc",
                "-std=c11",
                "-Wall",
                "-Wextra",
                "-Werror",
                "-fPIC",
                "-shared",
                "components/xiaomi_lightbar/lamp.c",
                "-o",
                str(lib),
                "-lm",
            ],
            check=True,
        )
        cls.api = ct.CDLL(str(lib))
        cls.api.lamp_frame.argtypes = [
            ct.c_void_p,
            ct.c_char_p,
            ct.c_ubyte,
            ct.c_char,
            ct.c_int,
        ]
        cls.api.lamp_frame.restype = ct.c_bool
        cls.api.lamp_iq.argtypes = [ct.c_void_p, ct.c_void_p]
        cls.api.lamp_iq.restype = None

    def make(self, mode, amount):
        pkt = ct.create_string_buffer(17)
        if self.api.lamp_frame(pkt, EXAMPLE[8:11], EXAMPLE[12], mode, amount):
            return pkt.raw

    def test_examples(self):
        self.assertEqual(self.make(b"P", 0), EXAMPLE)
        for mode, value in [(b"P", 1), (b"T", 0), (b"L", 5), (b"L", -5), (b"R", 0)]:
            self.assertIsNone(self.make(mode, value))

    def test_iq(self):
        for mode in (b"L", b"T", b"P"):
            for steps in range(-4, 5) if mode != b"P" else [0]:
                if steps == 0 and mode != b"P":
                    continue
                pkt = self.make(mode, steps)
                expected = {b"L": (5, 4), b"T": (3, 2), b"P": (1, 1)}
                self.assertEqual(pkt[13], expected[mode][int(steps > 0)])
                self.assertEqual(pkt[14], steps & 0xFF)
                self.check_iq(pkt)

    def check_iq(self, pkt):
        packed = np.zeros(3 * 4608, np.uint32)
        self.api.lamp_iq(packed.ctypes.data, pkt)
        self.assertLess(int(packed.max()), 1 << 20)
        signed = lambda a: ((a.astype(int) + 512) & 1023) - 512
        y = signed(packed) + 1j * signed(packed >> 10)
        self.assertTrue(np.all(y.reshape(3, -1)[:, 4000:] == 0))
        self.assertLess(np.abs(y).max(), 65)
        # DAC 40 MS/s, simulated receiver 16 MS/s.
        for block, delta in zip(y.reshape(3, -1), [-6, 3, 6], strict=True):
            t = np.arange(0, len(block), 2.5)
            iq = np.interp(t, np.arange(len(block)), block)
            self.assertEqual(decode(iq, delta), {pkt})

    def test_positions(self):
        for axis, low, high in ((b"L", 0, 100), (b"T", 2700, 6500)):
            values = [self.api.lamp_display(ord(axis), level) for level in range(16)]
            self.assertEqual((values[0], values[-1]), (low, high))
            self.assertEqual(values, sorted(set(values)))
            for level, v in enumerate(values):
                self.assertEqual(self.api.lamp_level(ord(axis), v), level)
            for outside in (low - 1, high + 1):
                self.assertEqual(self.api.lamp_level(ord(axis), outside), -1)
        self.assertEqual(self.api.lamp_level(ord(b"P"), 7), -1)

    def test_slider_batches(self):
        class Batch(ct.Structure):
            _fields_ = [("frames", (ct.c_ubyte * 17) * 5), ("count", ct.c_ubyte)]

        add = self.api.lamp_add_target
        add.argtypes = [ct.POINTER(Batch), ct.c_char_p, ct.c_ubyte, ct.c_char, ct.c_int]
        add.restype = ct.c_bool
        for level in range(16):
            b = Batch()
            for axis, op in [(b"L", 4), (b"T", 2)]:
                self.assertTrue(add(ct.byref(b), EXAMPLE[8:11], 254, axis, level))
                for idx, step in [(b.count - 2, 240), (b.count - 1, level)]:
                    pkt = bytes(b.frames[idx])
                    self.assertEqual(pkt[:12], EXAMPLE[:12])
                    self.assertEqual(pkt[12:15], bytes([(255 + idx) % 256, op, step]))
                    # On-air round trip including CRC, all three digital offsets.
                    self.check_iq(pkt)
            self.assertEqual(b.count, 4)
            self.assertFalse(add(ct.byref(b), EXAMPLE[8:11], 254, b"L", 4))
            self.assertEqual(b.count, 4)
        b = Batch()
        for axis, level in [(b"T", 16), (b"L", -1), (b"P", 0)]:
            self.assertFalse(add(ct.byref(b), EXAMPLE[8:11], 1, axis, level))
        self.assertEqual(b.count, 0)
