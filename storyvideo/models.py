from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Scene:
    """One shot of the final video."""

    index: int
    narration: str  # spoken line (in the story's language); may be empty
    visual_prompt: str  # description used by the video/image generator (English recommended)
    duration: float = 4.0  # seconds

    def __post_init__(self) -> None:
        if not self.visual_prompt.strip():
            raise ValueError(f"scene {self.index}: visual_prompt is empty")
        if not 0.5 <= self.duration <= 30:
            raise ValueError(f"scene {self.index}: duration {self.duration} out of range")
