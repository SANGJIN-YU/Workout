"""End-to-end: story -> scenes -> per-scene clips + narration -> final video."""

from __future__ import annotations

from pathlib import Path
from typing import Callable

from .ffmpeg import concat_clips, normalize_clip, require_ffmpeg
from .planner import Planner
from .providers import ClipProvider, Narrator

ProgressFn = Callable[[str], None]


def build_video(
    story: str,
    out_path: Path,
    *,
    planner: Planner,
    clip_provider: ClipProvider,
    narrator: Narrator,
    work_dir: Path,
    progress: ProgressFn = lambda msg: None,
) -> Path:
    """Generate the video. Per-scene artifacts are cached in `work_dir`, so a rerun after a
    failure only regenerates the scenes that are missing."""
    require_ffmpeg()
    work_dir.mkdir(parents=True, exist_ok=True)
    out_path.parent.mkdir(parents=True, exist_ok=True)

    progress("planning scenes")
    scenes = planner.plan(story)
    progress(f"{len(scenes)} scenes planned")

    normalized: list[Path] = []
    for scene in scenes:
        stem = f"scene_{scene.index:03d}"
        final_scene = work_dir / f"{stem}.mp4"
        if not final_scene.exists():
            progress(f"scene {scene.index + 1}/{len(scenes)}: generating clip")
            raw_clip = clip_provider.render(scene, work_dir / f"{stem}_raw.mp4")
            audio = narrator.speak(scene, work_dir / f"{stem}_voice.wav")
            normalize_clip(raw_clip, final_scene, scene.duration, audio)
        else:
            progress(f"scene {scene.index + 1}/{len(scenes)}: cached")
        normalized.append(final_scene)

    progress("assembling final video")
    concat_clips(normalized, out_path, work_dir)
    progress(f"done: {out_path}")
    return out_path
