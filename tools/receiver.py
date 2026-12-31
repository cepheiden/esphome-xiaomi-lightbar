# SPDX-License-Identifier: GPL-3.0-or-later
"""Read Xiaomi remote packets from ESPARGOS ESP-SDR v6 on an ESP32-S3."""

import binascii
import contextlib
import functools
import time

import numpy as np
import serial

WINDOWS = {2410: (2406, 2415), 2440: (2443,), 2465: (2468,)}
SYNC = bytes.fromhex("53 39 14 dd 1c 49 34 12")
SYNC_SIGNS = np.unpackbits(np.frombuffer(SYNC, np.uint8)).astype(np.float32) * 2 - 1
SPS = 8  # acht Messwerte pro Bit bei 2 Mbit/s
BITS = 17 * 8
TAPS = np.arange(-16, 17)
LOWPASS = (np.sinc(2 * 1.22 / 16 * TAPS) * np.hamming(len(TAPS))).astype(np.float32)
LOWPASS /= LOWPASS.sum()


def sync(port):
    for _ in range(4):
        token = f"SYNC {time.time_ns()}".encode()
        port.write(b"\n" + token + b"\n")
        end = time.monotonic() + 1.1
        while time.monotonic() < end:
            if port.read_until(b"\n", 1024).strip() == token:
                return
    raise RuntimeError(
        "ESP-SDR did not respond. Check the port and reconnect the board."
    )


def command(port, text):
    port.write((text + "\n").encode())
    line = port.read_until(b"\n", 1024).decode("ascii", "replace").strip()
    if not line or line.startswith("ERR"):
        raise RuntimeError(f"{text}: {line or 'No response'}")
    return line


@contextlib.contextmanager
def receiver(path):
    p = serial.Serial(None, 2000000, timeout=0.55, write_timeout=1, exclusive=True)
    p.port = path
    p.dtr = p.rts = False
    try:
        p.open()
    except serial.SerialException as exc:
        if exc.errno == 16:
            raise RuntimeError(
                "Port in use. Disconnect ESP-WebSDR and any serial monitors."
            ) from exc
        raise
    ready = False
    try:
        sync(p)
        head = command(p, "INFO").split()
        if (
            len(head) != 4
            or head[:3] != ["S3SDR", "6", "burst"]
            or "RX16" not in command(p, "CAPS").split()
        ):
            raise RuntimeError("Expected ESP-SDR v6 on an ESP32-S3 with RX16 support.")
        ready = True
        print(" ".join(head), command(p, "TRANSPORT?"), path, flush=True)
        for setting in ["GAIN HARDWARE", "BANDWIDTH 14"]:
            if command(p, setting) != "OK":
                raise RuntimeError(setting)
        yield p, min(int(head[3]), 16380)
    finally:
        if ready:
            with contextlib.suppress(Exception):
                command(p, "RELEASE")
        p.close()


def capture(port, n):
    header = command(port, f"CAP16 {n} 6").split()
    if len(header) != 4 or header[:2] != ["DATA", str(n)]:
        raise ValueError("Bad capture header")
    raw = port.read(2 * n)
    if len(raw) != 2 * n or binascii.crc32(raw) != int(header[2], 16):
        raise ValueError("Bad USB capture or CRC32")
    iq = np.frombuffer(raw, np.int8).astype(np.float32)
    return iq[::2] - 1j * iq[1::2]  # ESP-SDR liefert I, -Q


@functools.lru_cache(maxsize=12)
def oscillator(n, delta_mhz):
    return np.exp(-2j * np.pi * delta_mhz * np.arange(n) / 16).astype(np.complex64)


def decode(iq, delta_mhz):
    """GFSK diskriminieren, beide Polaritäten prüfen, nur gültige Prüfsummen zählen."""
    baseband = (iq - iq.mean()) * oscillator(len(iq), delta_mhz)
    y = np.convolve(baseband, LOWPASS, mode="same")
    # Phasenänderung im mittleren Teil jedes Symbols, alle 8 Startphasen.
    d = np.angle(y[5:] * y[:-5].conj())
    d = d[: len(d) // SPS * SPS].reshape(-1, SPS)
    found = set()
    for symbols in d.T:
        hard = np.sign(symbols)
        corr = np.correlate(hard, SYNC_SIGNS, mode="valid")
        for start in np.flatnonzero(np.abs(corr) >= 54):
            if start + BITS > len(symbols):
                continue
            values = symbols[start : start + BITS] * np.sign(corr[start])
            for threshold in (
                0.0,
                np.mean(values[:64]) - SYNC_SIGNS.mean() * np.mean(abs(values[:64])),
            ):
                data = np.packbits(values > threshold).tobytes()
                if data[:8] != SYNC or data[11] != 255:
                    continue
                if binascii.crc_hqx(data[:15], 0xFFFE) == int.from_bytes(
                    data[15:], "big"
                ):
                    found.add(data)
                    break
    return found
