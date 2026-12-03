"""Thin wrappers around the ffmpeg CLI."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

WIDTH, HEIGHT, FPS = 1280, 720, 30
AUDIO_RATE = 44100


class FFmpegError(RuntimeError):
    pass


def require_ffmpeg() -> None:
    for tool in ("ffmpeg", "ffprobe"):
        if shutil.which(tool) is None:
            raise FFmpegError(f"{tool} not found on PATH; install ffmpeg first")


def run_ffmpeg(args: list[str]) -> None:
    proc = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args],
                          capture_output=True, text=True)
    if proc.returncode != 0:
        raise FFmpegError(f"ffmpeg failed ({proc.returncode}): {proc.stderr.strip()[-800:]}")


def normalize_clip(src: Path, out: Path, duration: float, audio: Path | None = None) -> Path:
    """Re-encode a clip to the common format, forcing exact duration and an audio track.

    Every scene passes through here so that concatenation with `-c copy` is safe,
    whatever codec/size the clip provider returned.
    """
    args = ["-stream_loop", "-1", "-i", str(src)]
    if audio is not None:
        args += ["-i", str(audio)]
        audio_map = ["-map", "1:a:0", "-af", "apad"]
    else:
        args += ["-f", "lavfi", "-i", f"anullsrc=channel_layout=stereo:sample_rate={AUDIO_RATE}"]
        audio_map = ["-map", "1:a:0"]
    vf = (f"scale={WIDTH}:{HEIGHT}:force_original_aspect_ratio=decrease,"
          f"pad={WIDTH}:{HEIGHT}:(ow-iw)/2:(oh-ih)/2,setsar=1,fps={FPS}")
    args += [
        "-map", "0:v:0", *audio_map,
        "-vf", vf,
        "-t", f"{duration:.3f}",
        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-ar", str(AUDIO_RATE), "-ac", "2",
        str(out),
    ]
    run_ffmpeg(args)
    return out


def concat_clips(clips: list[Path], out: Path, work_dir: Path) -> Path:
    list_file = work_dir / "concat.txt"
    list_file.write_text("".join(f"file '{c.resolve()}'\n" for c in clips), encoding="utf-8")
    run_ffmpeg(["-f", "concat", "-safe", "0", "-i", str(list_file), "-c", "copy", str(out)])
    return out


def probe_duration(path: Path) -> float:
    proc = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration",
         "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
        capture_output=True, text=True, check=True,
    )
    return float(proc.stdout.strip())
