"""Validate one ordered, gapless picture track in a shot-list CSV. SPDX-License-Identifier: LicenseRef-MITNC-1.0"""
import argparse
import csv
import json
import sys


def inspect_timeline(stream, frames=None, min_frames=0):
    reader = csv.DictReader(stream, strict=True)
    fields = reader.fieldnames or []
    required = {"id", "start_frame", "end_frame", "focus"}
    if not required.issubset(fields) or len(fields) != len(set(fields)) or "" in fields:
        raise ValueError("need unique column names including " + ", ".join(sorted(required)))
    errors, warnings, seen = [], [], set()
    cursor = count = 0
    for row in reader:
        count += 1
        line = f"line {reader.line_num}"
        if None in row or None in row.values():
            errors.append(f"{line}: column count does not match header")
            continue
        name = row["id"].strip()
        if not name or name in seen:
            errors.append(f"{line}: empty or duplicate id {name!r}")
        seen.add(name)
        if not row["focus"].strip():
            errors.append(f"{line}: missing focus")
        raw = (row["start_frame"].strip(), row["end_frame"].strip())
        if not all(v.isascii() and v.isdecimal() for v in raw):
            errors.append(f"{line}: expected two nonnegative integers")
            continue
        start, end = map(int, raw)
        if end <= start:
            errors.append(f"{line}: end must be greater than start")
            continue
        if start != cursor:
            kind = "gap" if start > cursor else "overlap or out of order"
            errors.append(f"{line}: {kind}, expected {cursor}, got {start}")
        if end - start < min_frames:
            warnings.append(f"{line}: {name} holds for only {end - start} frames")
        cursor = end
    if not count:
        errors.append("no shots")
    if frames is not None and cursor != frames:
        errors.append(f"expected end {frames}, got {cursor}")
    return dict(shots=count, end_frame=cursor, errors=errors, warnings=warnings)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv")
    p.add_argument("--frames", type=int, help="required exclusive end frame")
    p.add_argument("--min-frames", type=int, default=0, help="warn on shorter holds")
    a = p.parse_args()
    if (a.frames is not None and a.frames <= 0) or a.min_frames < 0:
        p.error("expected positive --frames and nonnegative --min-frames")
    try:
        with open(a.csv, encoding="utf-8-sig", newline="") as stream:
            report = inspect_timeline(stream, a.frames, a.min_frames)
    except (ValueError, OSError, csv.Error) as exc:
        p.error(str(exc))
    print(json.dumps(report, indent=2))
    return int(bool(report["errors"]))


if __name__ == "__main__":
    sys.exit(main())
