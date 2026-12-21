"""Load the selected engine without retaining another engine's choices."""

from typing import Any

from quill.ui import off_thread
from quill.ui.surface_lifetime import window_is_going


def load_voices(view: Any, engine: str) -> None:
    token = view._voice_request = object()
    view._all_voices = []
    view._displayed_voices = []
    view._filter_ctrl.ChangeValue("")
    view._voice_lb.Set([])
    view._update_settings_panel(engine)
    view._on_voice_selected()
    view._detail_lbl.SetLabel("Loading voices…")
    view._set_default_btn.Enable(False)
    view._download_btn.Enable(False)
    view._export_btn.Enable(False)

    def loaded(voices: list) -> None:
        view._voice_request = None
        view._all_voices = voices
        view._download_btn.Enable(True)
        view._export_btn.Enable(True)
        view._set_default_btn.Enable(True)
        view._apply_filter(view._filter_ctrl.GetValue())
        selected = view._current_voice_id_for(engine)
        for index, voice in enumerate(view._displayed_voices):
            if voice.id == selected:
                view._voice_lb.SetSelection(index)
                break
        view._on_voice_selected()

    def failed(_error: BaseException) -> None:
        from quill.platform.sr_announce import announce

        message = "Could not load voices, select the engine again to retry."
        view._detail_lbl.SetLabel(message)
        announce(message)

    off_thread.run_off_thread(
        lambda: view._voices_for_engine(engine),
        loaded,
        name="voice-browser",
        failed=failed,
        alive=lambda: not window_is_going(view._root),
        current=lambda: view._voice_request is token and engine == view._current_engine_id(),
    )
