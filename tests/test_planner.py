import pytest

from storyvideo.models import Scene
from storyvideo.planner import SentencePlanner, parse_scenes


def test_sentence_planner_splits_korean_and_english():
    story = "아침에 소년이 집을 나선다. The boy walks to the river! 강가에 도착했다\n\n그는 돌을 던진다."
    scenes = SentencePlanner().plan(story)
    assert [s.narration for s in scenes] == [
        "아침에 소년이 집을 나선다.",
        "The boy walks to the river!",
        "강가에 도착했다",
        "그는 돌을 던진다.",
    ]
    assert [s.index for s in scenes] == [0, 1, 2, 3]
    assert all(2.0 <= s.duration <= 8.0 for s in scenes)


def test_sentence_planner_rejects_empty_story():
    with pytest.raises(ValueError):
        SentencePlanner().plan("   \n ")


def test_parse_scenes_accepts_code_fence_and_clamps_duration():
    text = """Here you go:
```json
[
  {"narration": "Hello.", "visual_prompt": "a sunrise over a lake", "duration": 3},
  {"narration": "", "visual_prompt": "close-up of a clock", "duration": 99}
]
```"""
    scenes = parse_scenes(text)
    assert scenes[0] == Scene(index=0, narration="Hello.", visual_prompt="a sunrise over a lake", duration=3.0)
    assert scenes[1].duration == 10.0  # clamped
    assert scenes[1].narration == ""


def test_parse_scenes_rejects_missing_prompt():
    with pytest.raises(ValueError):
        parse_scenes('[{"narration": "x", "visual_prompt": "  ", "duration": 4}]')


def test_parse_scenes_rejects_non_json():
    with pytest.raises(ValueError):
        parse_scenes("no scenes here")
