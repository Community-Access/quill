"""Start the real Lite editor on a temporary profile for keyboard tests."""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch

from tests.uia.recording_host import isolated_recordings


@contextmanager
def synthetic_languages() -> Iterator[None]:
    """Offer French but refuse all attempts to install a real dictionary."""
    from quill.core import spellcheck

    with (
        patch.object(spellcheck, "installed_languages", return_value=["en_US"]),
        patch.object(spellcheck, "installable_languages", return_value=["fr_FR"]),
        patch.object(
            spellcheck,
            "install_language",
            side_effect=AssertionError("Unexpected dictionary install in UIA"),
        ),
    ):
        yield


def run() -> None:
    if os.environ.get("QUILL_UIA_TESTS") != "1" or os.environ.get("QUILL_DEV_BUILD") != "1":
        raise SystemExit("Only the isolated Lite UIA fixture may start this host.")
    folder = Path(os.environ["QUILL_DATA_DIR"]).resolve()
    if folder.parent.name != "QuillUiaTests" or not folder.is_dir():
        raise SystemExit("Expected an isolated UIA profile.")
    os.environ["QUILL_LITE_DATA_DIR"] = str(folder / "lite")

    from quill.core.lite.paths import data_dir
    from quill.core.paths import use_running_app_data_dir
    from quill.platform.windows.dpi_awareness import enable_dpi_awareness

    use_running_app_data_dir(data_dir)
    enable_dpi_awareness()
    with isolated_recordings(folder), synthetic_languages():
        from quill.apps.lite import QuillLiteApp

        # Exercise the actual editor, accelerators, Preferences and reader.
        # Skip optional startup work such as network updates and queue recovery.
        with patch.object(QuillLiteApp, "_finish_startup", lambda _self: None):
            app = QuillLiteApp([], "plain")
            app.MainLoop()


if __name__ == "__main__":
    run()
