"""Probe an SDR picture master and optionally check frame timestamps and decoding.
SPDX-License-Identifier: LicenseRef-MITNC-1.0
"""
import argparse
from fractions import Fraction
import json
from pathlib import Path
import subprocess
import sys


def number(value):
    try:
        return Fraction(str(value))
    except (ValueError, ZeroDivisionError):
        return None


def probe(path, *flags):
    command = ["ffprobe", "-v", "error", "-protocol_whitelist", "file,pipe",
               *flags, "-of", "json", str(path)]
    return json.loads(subprocess.check_output(command))


def inspect_master(data, a):
    streams = data.get("streams", [])
    videos = [s for s in streams if s.get("codec_type") == "video"
              and not s.get("disposition", {}).get("attached_pic")]
    sounds = [s for s in streams if s.get("codec_type") == "audio"]
    report = dict(errors=[], warnings=[], video_tracks=len(videos), audio_tracks=len(sounds),
                  decode="not run", cadence="not run")
    errors = report["errors"]
    if len(videos) != 1:
        errors.append("expected one picture track")
        return report
    v = videos[0]
    rate = number(v.get("avg_frame_rate"))
    if not rate or rate <= 0:
        errors.append("unknown frame rate")
    elif a.fps and rate != a.fps:
        errors.append(f"average fps {rate} differs from {a.fps}")
    size = f"{v.get('width')}x{v.get('height')}"
    report.update(size=size, fps=str(rate), pix_fmt=v.get("pix_fmt"),
                  video_codec=v.get("codec_name"), color_space=v.get("color_space"),
                  transfer=v.get("color_transfer"), sar=v.get("sample_aspect_ratio"))
    for field in ("size", "pix_fmt", "video_codec"):
        target = getattr(a, field)
        if target and report[field] != target:
            errors.append(f"{field}: expected {target}, got {report[field]}")
    length = number(v.get("duration"))
    if length is None or length <= 0:
        errors.append("missing or invalid video stream duration")
    else:
        report["video_s"] = float(length)
        if a.frames and abs(length - a.frames / a.fps) > Fraction(a.tolerance_ms, 1000):
            errors.append("picture length differs from plan")
    if a.silent:
        if sounds:
            errors.append("expected silent output")
        return report
    if len(sounds) != 1:
        errors.append("expected one audio track")
        return report
    s = sounds[0]
    report.update(audio_codec=s.get("codec_name"), channels=s.get("channels"),
                  sample_rate=s.get("sample_rate"))
    if a.sample_rate and number(s.get("sample_rate")) != a.sample_rate:
        errors.append("unexpected sample rate")
    if a.audio_codec and report["audio_codec"] != a.audio_codec:
        errors.append("unexpected audio codec")
    v0, s0, audio = map(number, (v.get("start_time"), s.get("start_time"), s.get("duration")))
    if None in (v0, s0, length, audio) or audio <= 0:
        errors.append("cannot measure A/V bounds from stream metadata")
    else:
        report["audio_s"] = float(audio)
        for key, delta in (("start", s0 - v0), ("end", s0 + audio - v0 - length)):
            report[f"audio_minus_video_{key}_ms"] = round(float(delta * 1000), 4)
            if abs(delta * 1000) > a.tolerance_ms:
                errors.append(f"A/V {key} difference exceeds {a.tolerance_ms} ms")
    return report


def cadence(path, report, a):
    result = probe(path, "-select_streams", "V:0", "-show_frames",
                   "-show_entries", "frame=best_effort_timestamp_time")
    frames = result.get("frames", [])
    report.update(cadence="checked", decoded_frames=len(frames))
    if len(frames) != a.frames:
        report["errors"].append(f"expected {a.frames} frames, got {len(frames)}")
    for i, frame in enumerate(frames):
        t = number(frame.get("best_effort_timestamp_time"))
        if i == 0:
            first = t
        if t is None or first is None or abs(t - first - i / a.fps) > Fraction(1, 1000):
            report["errors"].append(f"missing timestamp or drift over 1 ms at frame {i}")
            break


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("master", type=Path)
    p.add_argument("--size", help="coded width x height, e.g. 1920x1080")
    p.add_argument("--fps", help="exact average rate such as 30000/1001")
    p.add_argument("--frames", type=int, help="count frames and check CFR timestamps with --fps")
    p.add_argument("--video-codec")
    p.add_argument("--pix-fmt")
    p.add_argument("--audio-codec")
    p.add_argument("--sample-rate", type=int)
    p.add_argument("--tolerance-ms", type=int, default=50, help="stream boundary tolerance")
    p.add_argument("--silent", action="store_true", help="require no audio track")
    p.add_argument("--decode", action="store_true", help="decode entire A/V via FFmpeg")
    a = p.parse_args()
    path = a.master.resolve()
    if not path.is_file():
        p.error("local file required")
    if a.fps is not None:
        a.fps = number(a.fps)
        if not a.fps or a.fps <= 0:
            p.error("expected a positive frame rate")
    if a.frames is not None and (a.frames <= 0 or not a.fps):
        p.error("positive --frames requires --fps")
    if a.tolerance_ms < 0 or (a.sample_rate is not None and a.sample_rate <= 0):
        p.error("check tolerance and sample rate")
    if a.silent and (a.audio_codec or a.sample_rate):
        p.error("cannot request audio parameters with --silent")
    try:
        report = inspect_master(probe(path, "-show_streams"), a)
        if a.frames and report["video_tracks"] == 1:
            cadence(path, report, a)
        if a.decode:
            result = subprocess.run(
                ["ffmpeg", "-nostdin", "-v", "error", "-xerror", "-protocol_whitelist",
                 "file,pipe", "-i", str(path), "-map", "0:V:0", "-map", "0:a?",
                 "-f", "null", "-"], check=False)
            report["decode"] = "failed" if result.returncode else "passed"
            if result.returncode:
                report["errors"].append("decode failed")
    except (ValueError, OSError) as exc:
        p.error(str(exc))
    except subprocess.CalledProcessError as exc:
        sys.exit(f"{exc.cmd[0]} failed ({exc.returncode})")
    print(json.dumps(report, indent=2))
    return int(bool(report["errors"]))


if __name__ == "__main__":
    sys.exit(main())
