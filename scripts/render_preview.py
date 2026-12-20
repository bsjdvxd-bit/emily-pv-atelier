"""Make an MP4 review proxy from a local rendered video with FFmpeg. SPDX-License-Identifier: LicenseRef-MITNC-1.0"""
import argparse
from decimal import Decimal, InvalidOperation
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory


def seconds(raw):
    try:
        value = Decimal(raw)
    except InvalidOperation as exc:
        raise argparse.ArgumentTypeError("expected decimal seconds") from exc
    if not value.is_finite() or value < 0 or value > 1_000_000:
        raise argparse.ArgumentTypeError("expected seconds in [0, 1000000]")
    return value


def render(source, output, start, duration, width, silent):
    if not source.is_file() or output.suffix.lower() != ".mp4" or not output.parent.is_dir():
        raise ValueError("need a local video and an .mp4 path in an existing directory")
    if output.exists() or output.is_symlink():
        raise ValueError("output already exists")
    if not 2 <= width <= 8192 or width % 2:
        raise ValueError("width must be even, 2 to 8192")
    if duration is not None and duration <= 0:
        raise ValueError("duration must be positive")
    with TemporaryDirectory(prefix=".pv-test-", dir=output.parent) as folder:
        draft = Path(folder) / "review.mp4"
        args = ["ffmpeg", "-nostdin", "-hide_banner", "-v", "error", "-xerror", "-n",
                "-protocol_whitelist", "file,pipe", "-i", str(source.resolve()),
                "-ss", format(start, "f"), "-map", "0:V:0"]
        if duration is not None:
            args += ["-t", format(duration, "f")]
        args += ["-an"] if silent else ["-map", "0:a:0", "-c:a", "aac", "-b:a", "160k"]
        # Some inputs lack a sample aspect ratio. Treat those as square pixels.
        aspect = "if(gt(sar,0),sar,1)"
        scale = (f"scale=w='max(2,trunc(min({width},iw*{aspect})/2)*2)':"
                 f"h='max(2,round(ow*ih/(iw*{aspect})/2)*2)',setsar=1")
        args += ["-vf", scale, "-c:v", "libx264", "-crf", "20", "-preset", "fast",
                 "-pix_fmt", "yuv420p", "-map_metadata", "-1", "-map_chapters", "-1",
                 "-movflags", "+faststart", str(draft.resolve())]
        subprocess.run(args, check=True)
        # FFmpeg may return success after a seek beyond EOF.
        probe = subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "stream=codec_type",
             "-of", "json", str(draft.resolve())])
        kinds = {s["codec_type"] for s in json.loads(probe).get("streams", [])}
        if "video" not in kinds or (not silent and "audio" not in kinds):
            raise ValueError("empty range or missing track; check --start and --duration")
        with draft.open("rb") as src, output.open("xb") as dst:
            try:
                shutil.copyfileobj(src, dst)
            except OSError:
                dst.close()
                output.unlink(missing_ok=True)
                raise


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("source", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--start", type=seconds, default=Decimal(0), help="seconds from file start")
    p.add_argument("--duration", type=seconds, help="seconds to include, capped by EOF")
    p.add_argument("--width", type=int, default=960, help="maximum display width (even)")
    p.add_argument("--silent", action="store_true", help="discard sound for a visual-only pass")
    a = p.parse_args()
    try:
        render(a.source, a.output, a.start, a.duration, a.width, a.silent)
    except (ValueError, OSError) as exc:
        p.error(str(exc))
    except subprocess.CalledProcessError as exc:
        sys.exit(f"{exc.cmd[0]} failed ({exc.returncode})")
    print("Preview ready")


if __name__ == "__main__":
    main()
