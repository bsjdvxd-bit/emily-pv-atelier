"""Print a constant-tempo cue grid as CSV. SPDX-License-Identifier: LicenseRef-MITNC-1.0"""
import argparse
import csv
from fractions import Fraction
from math import ceil
import sys


def grid(bpm, fps, duration, offset=0, per_bar=4, divide=1):
    """Time zero is the source start. Bar 1 starts at offset, even before zero."""
    bpm, fps, duration, offset = map(Fraction, (bpm, fps, duration, offset))
    if min(bpm, fps, duration, per_bar, divide) <= 0:
        raise ValueError("tempo, rate, length, meter and subdivision must be positive")
    step = 60 / bpm / divide
    if step * fps < 1:
        raise ValueError("more than one division per frame; reduce --divide or tempo")
    first = max(0, ceil(-offset / step))
    stop = ceil((duration - offset) / step)
    if stop - first > 1_000_000:
        raise ValueError("too many cues; split the range")
    count = ceil(duration * fps)
    for i in range(first, stop):
        t = offset + i * step
        frame = (t * fps + Fraction(1, 2)) // 1
        if frame >= count:
            break
        beat, sub = divmod(i, divide)
        bar, within = divmod(beat, per_bar)
        yield (bar + 1, within + 1, sub + 1, f"{float(t):.9f}", frame,
               f"{float(1000 * (frame / fps - t)):.4f}")


def rational(text):
    try:
        return Fraction(text)
    except (ValueError, ZeroDivisionError) as exc:
        raise argparse.ArgumentTypeError("expected a decimal or fraction") from exc


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--bpm", required=True, type=rational, help="pulses per minute")
    p.add_argument("--fps", required=True, type=rational, help="e.g. 25 or 24000/1001")
    p.add_argument("--duration", required=True, type=rational, help="total seconds from zero")
    p.add_argument("--offset", type=rational, default=0, help="bar 1 downbeat in seconds")
    p.add_argument("--per-bar", type=int, default=4, help="pulses in a bar")
    p.add_argument("--divide", type=int, default=1, help="equal parts of one pulse")
    p.add_argument("--out", help="new CSV file; default stdout")
    args = p.parse_args()
    try:
        rows = grid(args.bpm, args.fps, args.duration, args.offset, args.per_bar, args.divide)
        first = next(rows, None)
        if first is None:
            raise ValueError("no cue in frame range")
        stream = open(args.out, "x", newline="", encoding="utf-8") if args.out else sys.stdout
        try:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(("bar", "beat", "part", "time_s", "frame", "error_ms"))
            writer.writerow(first)
            writer.writerows(rows)
        finally:
            if args.out:
                stream.close()
    except (ValueError, OSError, OverflowError) as exc:
        p.error(str(exc))


if __name__ == "__main__":
    main()
