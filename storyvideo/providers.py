"""Pluggable generators for per-scene video clips and narration.

To add a real AI video service, implement `ClipProvider.render` (call the API,
download the result to `out`, return `out`) and pass it to `build_video`.
"""

from __future__ import annotations

import hashlib
import subprocess
from pathlib import Path
from typing import Protocol

from .ffmpeg import FPS, HEIGHT, WIDTH, run_ffmpeg
from .models import Scene


class ClipProvider(Protocol):
    def render(self, scene: Scene, out: Path) -> Path:
        """Produce a video clip for the scene. Its length may differ from scene.duration;
        the pipeline trims or loops it."""
        ...


class Narrator(Protocol):
    def speak(self, scene: Scene, out: Path) -> Path | None:
        """Produce a narration audio file, or return None for no narration."""
        ...


class PlaceholderClipProvider:
    """Offline stand-in: a solid color card per scene. Lets the whole pipeline run without API keys."""

    PALETTE = ["0x1f2a44", "0x44261f", "0x1f4430", "0x3d1f44", "0x44401f", "0x1f3d44"]

    def render(self, scene: Scene, out: Path) -> Path:
        digest = hashlib.sha1(scene.visual_prompt.encode("utf-8")).digest()
        color = self.PALETTE[digest[0] % len(self.PALETTE)]
        run_ffmpeg([
            "-f", "lavfi", "-i", f"color=c={color}:s={WIDTH}x{HEIGHT}:r={FPS}:d={scene.duration:.3f}",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", str(out),
        ])
        return out


class SilentNarrator:
    def speak(self, scene: Scene, out: Path) -> Path | None:
        return None


class ToneNarrator:
    """Test-only narrator: a short sine tone, to exercise the audio path without a TTS service."""

    def speak(self, scene: Scene, out: Path) -> Path | None:
        if not scene.narration:
            return None
        run_ffmpeg(["-f", "lavfi", "-i", "sine=frequency=440:duration=1", "-c:a", "pcm_s16le", str(out)])
        return out
