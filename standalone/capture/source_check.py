"""Report source-launch dependencies without opening the recorder."""

from __future__ import annotations

import sys


def main() -> int:
    from quill.core.speech.ffmpeg import find_ffmpeg, find_ffprobe

    tools = [("FFmpeg", find_ffmpeg()), ("ffprobe", find_ffprobe())]
    for name, location in tools:
        print(f"{name}: {location or 'not found'}")
    if any(location is None for _, location in tools):
        print(
            "Provide both tools on PATH or under QUILL_APP_ROOT\\tools\\ffmpeg, then retry.",
            file=sys.stderr,
        )
        return 1
    print("Source tools found. No recording or GUI was started.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
