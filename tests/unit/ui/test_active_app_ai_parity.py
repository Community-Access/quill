"""Active app parity at the real menu-key and status-cell boundaries (#2528)."""

from types import SimpleNamespace

import pytest

from quill.core.app_keymaps import APP_KEYMAPS
from quill.core.keymap import DEFAULT_KEYMAP
from quill.ui.audio_studio.status_bar import StudioStatusBar
from quill.ui.podcasts.status_bar import CastStatusBar
from quill.ui.radio.status_bar import RadioStatusBar
from quill.ui.weather.status_bar import WeatherStatusBar


@pytest.mark.parametrize(
    "app",
    ["cast", "radio", "weather", "converter", "player", "inkwell", "transcribe", "studio", "scan"],
)
def test_active_app_ai_keys_preserve_window_menu_exceptions(app):
    keys = APP_KEYMAPS[app]
    commands = (
        "tools.hosted_ai_choose",
        "tools.hosted_ai_which",
        "radio.ask_quill_radio" if app == "radio" else "tools.hosted_ai_chat_key",
    )
    actual = tuple(keys.get(command, DEFAULT_KEYMAP.get(command)) for command in commands)
    assert actual == (
        ("Ctrl+4", "Ctrl+8", "Ctrl+6")
        if app in ("studio", "scan")
        else ("Ctrl+Shift+F8", "Ctrl+F8", "Ctrl+Shift+8")
    )


@pytest.mark.parametrize("bar_type", [CastStatusBar, RadioStatusBar, StudioStatusBar, WeatherStatusBar])
@pytest.mark.parametrize("value", ["ChatGPT plan", "Automatic: ChatGPT plan", "none", "off"])
def test_ai_status_last_spoken_once_and_enter_opens_choose(bar_type, value):
    opened = []
    host = SimpleNamespace(
        _wx=None, ai_status_text=lambda: f"AI: {value}",
        cmd_ai_choose=lambda: opened.append(True),
    )
    bar = bar_type(host)
    spec = bar._specs[-1]
    assert spec.key == "ai" and "Choose Your AI" in getattr(spec, "help", getattr(spec, "help_text", ""))
    if isinstance(bar, WeatherStatusBar):
        label, name = bar._face(spec)
    else:
        label, name = bar._button_label(spec), bar._button_name(spec)
    expected = f"AI: {value}"
    assert label == expected or (label.endswith("...") and expected.startswith(label[:-3].rstrip()))
    assert name in (f"AI, {value}", f"AI: {value}")
    spec.activate()
    assert opened == [True]
