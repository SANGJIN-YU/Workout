"""Command line: python -m storyvideo run story.txt -o out/video.mp4"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .pipeline import build_video
from .planner import ClaudePlanner, SentencePlanner
from .providers import PlaceholderClipProvider, SilentNarrator


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="storyvideo", description="Turn a story into a video.")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="build a video from a story")
    run.add_argument("story", help="path to a text file, or '-' for stdin")
    run.add_argument("-o", "--out", type=Path, default=Path("out/video.mp4"))
    run.add_argument("--work-dir", type=Path, default=Path("out/work"),
                     help="cache for per-scene clips; reuse it to resume a failed run")
    run.add_argument("--planner", choices=["claude", "sentence"], default="claude",
                     help="'claude' needs ANTHROPIC_API_KEY; 'sentence' works offline")
    args = parser.parse_args(argv)

    story = sys.stdin.read() if args.story == "-" else Path(args.story).read_text(encoding="utf-8")
    if not story.strip():
        print("error: story is empty", file=sys.stderr)
        return 2

    try:
        planner = ClaudePlanner() if args.planner == "claude" else SentencePlanner()
    except RuntimeError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2

    build_video(
        story,
        args.out,
        planner=planner,
        clip_provider=PlaceholderClipProvider(),  # swap for a real AI video provider
        narrator=SilentNarrator(),
        work_dir=args.work_dir,
        progress=lambda msg: print(msg, file=sys.stderr),
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
