import shutil
from pathlib import Path

import pytest

from storyvideo.ffmpeg import probe_duration
from storyvideo.models import Scene
from storyvideo.pipeline import build_video
from storyvideo.planner import SentencePlanner
from storyvideo.providers import PlaceholderClipProvider, SilentNarrator, ToneNarrator

requires_ffmpeg = pytest.mark.skipif(
    not (shutil.which("ffmpeg") and shutil.which("ffprobe")), reason="ffmpeg not installed"
)


class FixedPlanner:
    def __init__(self, scenes):
        self._scenes = scenes

    def plan(self, story):
        return self._scenes


class CountingClipProvider(PlaceholderClipProvider):
    def __init__(self):
        self.calls = 0

    def render(self, scene, out):
        self.calls += 1
        return super().render(scene, out)


@requires_ffmpeg
def test_build_video_produces_expected_duration(tmp_path: Path):
    story = "First scene here. Second scene is longer than the first one. Third."
    out = tmp_path / "out" / "video.mp4"
    build_video(
        story, out,
        planner=SentencePlanner(min_sec=1.0, max_sec=3.0),
        clip_provider=PlaceholderClipProvider(),
        narrator=SilentNarrator(),
        work_dir=tmp_path / "work",
    )
    scenes = SentencePlanner(min_sec=1.0, max_sec=3.0).plan(story)
    expected = sum(s.duration for s in scenes)
    assert out.exists()
    assert probe_duration(out) == pytest.approx(expected, abs=0.3)


@requires_ffmpeg
def test_build_video_with_narration_and_resume_uses_cache(tmp_path: Path):
    scenes = [
        Scene(0, "Hello there.", "a red door in the rain", 2.0),
        Scene(1, "", "an empty street at night", 2.0),
    ]
    work = tmp_path / "work"
    clips = CountingClipProvider()

    build_video(
        "ignored", tmp_path / "a.mp4",
        planner=FixedPlanner(scenes), clip_provider=clips,
        narrator=ToneNarrator(), work_dir=work,
    )
    assert clips.calls == 2
    assert probe_duration(tmp_path / "a.mp4") == pytest.approx(4.0, abs=0.3)

    # Second run with the same work dir must reuse per-scene results.
    build_video(
        "ignored", tmp_path / "b.mp4",
        planner=FixedPlanner(scenes), clip_provider=clips,
        narrator=ToneNarrator(), work_dir=work,
    )
    assert clips.calls == 2
    assert (tmp_path / "b.mp4").exists()
