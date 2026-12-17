"""Launch QUILL for recording UIA tests without user credentials or model discovery."""

from __future__ import annotations

import os
from collections.abc import Iterator
from contextlib import ExitStack, contextmanager
from pathlib import Path
from typing import NoReturn
from unittest.mock import patch


def _unexpected(*args: object, **kwargs: object) -> NoReturn:
    raise AssertionError("A recording UIA test tried to use a provider or change credentials.")


@contextmanager
def isolated_recordings(folder: Path) -> Iterator[None]:
    """Use the real chooser and service logic with an empty test-only key store."""
    from quill.core.windows_dictation import cloud_files, cloud_files_run, openai_models
    from quill.platform.windows import credential_manager

    store = cloud_files.KeyStore(
        ai_key=lambda _provider: "",
        azure_key=lambda: "",
        save_ai_key=_unexpected,
        save_azure_key=_unexpected,
        delete_azure_key=_unexpected,
        folder=lambda: folder,
    )
    with ExitStack() as context:
        context.enter_context(patch.object(cloud_files, "store", store))
        context.enter_context(patch.object(openai_models, "load_key", return_value=""))
        context.enter_context(patch.object(openai_models, "list_transcription_models", _unexpected))
        context.enter_context(patch.object(cloud_files_run, "check_service", _unexpected))
        context.enter_context(
            patch.object(credential_manager, "load_generic_credential", return_value=None)
        )
        for method in ("save_generic_credential", "delete_generic_credential"):
            context.enter_context(patch.object(credential_manager, method, _unexpected))
        yield


if __name__ == "__main__":
    if os.environ.get("QUILL_UIA_TESTS") != "1" or os.environ.get("QUILL_DEV_BUILD") != "1":
        raise SystemExit("Only the isolated recording UIA fixture may start this host.")
    with isolated_recordings(Path(os.environ["QUILL_DATA_DIR"])):
        from quill.__main__ import main

        raise SystemExit(main())
