"""Start QUILL Capture, isolating packaged storage before importing wx."""

from __future__ import annotations

import sys


def main() -> int:
    from quill.core.capture_paths import prepare_packaged_storage

    try:
        prepare_packaged_storage()
    except OSError as error:
        message = f"QUILL Capture cannot open its data folder.\n\n{error}"
        if sys.platform == "win32":
            import ctypes

            ctypes.windll.user32.MessageBoxW(None, message, "QUILL Capture", 0x10)
        else:
            print(message, file=sys.stderr)
        return 1

    from quill.apps.capture import main as launch_capture

    return launch_capture()


if __name__ == "__main__":
    raise SystemExit(main())
