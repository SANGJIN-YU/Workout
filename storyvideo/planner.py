"""Turn a story into an ordered list of scenes."""

from __future__ import annotations

import json
import os
import re
import urllib.request
from typing import Protocol

from .models import Scene


class Planner(Protocol):
    def plan(self, story: str) -> list[Scene]: ...


class SentencePlanner:
    """Offline fallback: one scene per sentence, duration from word count."""

    def __init__(self, min_sec: float = 2.0, max_sec: float = 8.0, sec_per_word: float = 0.4):
        self.min_sec = min_sec
        self.max_sec = max_sec
        self.sec_per_word = sec_per_word

    def plan(self, story: str) -> list[Scene]:
        parts = re.split(r"(?<=[.!?。！？])\s+|\n+", story)
        sentences = [p.strip() for p in parts if p.strip()]
        scenes = []
        for i, sentence in enumerate(sentences):
            words = len(sentence.split())
            duration = min(self.max_sec, max(self.min_sec, words * self.sec_per_word + 1.0))
            scenes.append(
                Scene(index=i, narration=sentence, visual_prompt=sentence, duration=round(duration, 2))
            )
        if not scenes:
            raise ValueError("story is empty")
        return scenes


PLANNER_PROMPT = """You are a storyboard writer for short AI-generated videos.
Split the story below into consecutive scenes. Return ONLY a JSON array, no commentary.
Each element must be an object with these keys:
- "narration": the line spoken in this scene, in the same language as the story (may be "")
- "visual_prompt": a concrete English description of the shot for a video generator
  (subject, setting, camera, lighting, mood). No text or captions inside the image.
- "duration": seconds for this scene, a number between 2 and 10.

Story:
<<<
{story}
>>>"""


def parse_scenes(text: str) -> list[Scene]:
    """Parse the model's JSON array into Scene objects. Tolerates surrounding prose or code fences."""
    match = re.search(r"\[.*\]", text, re.DOTALL)
    if not match:
        raise ValueError("planner response contains no JSON array")
    raw = json.loads(match.group(0))
    if not isinstance(raw, list) or not raw:
        raise ValueError("planner returned an empty scene list")

    scenes = []
    for i, item in enumerate(raw):
        if not isinstance(item, dict):
            raise ValueError(f"scene {i} is not an object")
        scenes.append(
            Scene(
                index=i,
                narration=str(item.get("narration", "")).strip(),
                visual_prompt=str(item.get("visual_prompt", "")).strip(),
                duration=float(min(10.0, max(2.0, float(item.get("duration", 4.0))))),
            )
        )
    return scenes


class ClaudePlanner:
    """Uses the Anthropic Messages API to write the storyboard."""

    API_URL = "https://api.anthropic.com/v1/messages"

    def __init__(self, api_key: str | None = None, model: str | None = None, timeout: float = 120.0):
        self.api_key = api_key or os.environ.get("ANTHROPIC_API_KEY", "")
        self.model = model or os.environ.get("STORYVIDEO_PLANNER_MODEL", "claude-sonnet-5-5")
        self.timeout = timeout
        if not self.api_key:
            raise RuntimeError("ANTHROPIC_API_KEY is not set (or use --planner sentence)")

    def plan(self, story: str) -> list[Scene]:
        body = {
            "model": self.model,
            "max_tokens": 4096,
            "messages": [{"role": "user", "content": PLANNER_PROMPT.format(story=story)}],
        }
        req = urllib.request.Request(
            self.API_URL,
            data=json.dumps(body).encode("utf-8"),
            headers={
                "content-type": "application/json",
                "x-api-key": self.api_key,
                "anthropic-version": "2023-06-01",
            },
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        text = "".join(block.get("text", "") for block in data.get("content", []) if block.get("type") == "text")
        return parse_scenes(text)
