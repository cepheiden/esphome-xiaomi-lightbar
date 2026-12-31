# SPDX-License-Identifier: GPL-3.0-or-later
"""Learn the ID of your own paired dial with ESP-SDR v6 before installing ESPHome."""

import argparse
import time

if __package__:
    from .receiver import capture, command, decode, receiver, sync
else:  # Keep the standalone command used by earlier releases.
    from receiver import capture, command, decode, receiver, sync


def learn(port, seconds):
    counters = set()
    remote = None
    with receiver(port) as (p, n):
        if command(p, "FREQ 2410") != "OK":
            raise RuntimeError("Cannot tune the receiver.")
        print("Turn your dial back and forth near the receiver.")
        end = time.monotonic() + seconds
        while time.monotonic() < end:
            try:
                iq = capture(p, n)
            except ValueError:
                sync(p)
                n = max(4096, n // 2)
                continue
            for offset in (-4, 5):
                for pkt in decode(iq, offset):
                    if pkt[13] not in (4, 5):
                        continue
                    if remote is not None and remote != pkt[8:11]:
                        raise RuntimeError(
                            "Multiple dials detected. Try again with just yours."
                        )
                    remote = pkt[8:11]
                    counters.add(pkt[12])
            if len(counters) >= 3:
                return remote.hex().upper()
    raise RuntimeError("Fewer than three distinct dial commands received.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", required=True)
    parser.add_argument("--seconds", type=int, default=90)
    args = parser.parse_args()
    try:
        ident = learn(args.port, args.seconds)
    except (OSError, RuntimeError, ValueError) as err:
        raise SystemExit(str(err))
    print("Keep this entry private. Add it to secrets.yaml")
    print(f'lightbar_remote_id: "{ident}"')
