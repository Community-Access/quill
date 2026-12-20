"""Every Settings field survives a save and a load (#3083, carried in #4718).

``Settings.from_dict`` is a hand-written loader over four hundred fields, and
seven of them -- start with Windows, start minimized, the Radio resume
announcement, the Markdown profile, the citation style, automatic HTML paste
cleaning and automatic list numbers -- were saved and never read back. Each one
reset on the next launch and on every Settings OK (``main_frame`` rebuilds the
settings through ``from_dict``). A test of those seven would not have caught the
eighth, so these tests walk every field of the dataclass.
"""

from __future__ import annotations

import json
from dataclasses import asdict, fields
from typing import Any

import pytest

from quill.core.settings import Settings
from quill.core.settings_migration import from_versioned, to_versioned

_ALL_FIELDS = [f.name for f in fields(Settings)]


class _RecordingDict(dict[str, Any]):
    """A settings mapping that remembers which keys the loader asked for."""

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, **kwargs)
        self.asked: set[str] = set()

    def get(self, key: str, default: Any = None) -> Any:
        self.asked.add(key)
        return super().get(key, default)

    def __getitem__(self, key: str) -> Any:
        self.asked.add(key)
        return super().__getitem__(key)

    def __contains__(self, key: object) -> bool:
        if isinstance(key, str):
            self.asked.add(key)
        return super().__contains__(key)


def test_the_loader_reads_every_settings_field() -> None:
    # The structural half: a field the loader never asks for is a field that
    # resets on every load, whatever value the file holds.
    # voice_wakeword_persist on: otherwise the loader rightly never reads
    # voice_wakeword_enabled (a live microphone needs the opt-in).
    data = _RecordingDict(asdict(Settings()) | {"voice_wakeword_persist": True})
    Settings.from_dict(data)
    never_read = sorted(set(_ALL_FIELDS) - data.asked)
    assert never_read == [], f"Settings.from_dict never reads: {never_read}"


def _changed_values(value: Any) -> tuple[Any, ...]:
    """Values either side of the default; a clamp may refuse one, never both."""
    if isinstance(value, bool):
        return (not value,)
    if isinstance(value, int):
        return (value - 1, value + 1)
    if isinstance(value, float):
        return (value * 0.9, value * 1.1) if value else (0.5,)
    return ()


_SCALAR_FIELDS = [name for name in _ALL_FIELDS if _changed_values(getattr(Settings(), name))]

#: Fields whose loader deliberately does not keep an arbitrary changed value,
#: each with the reason. Keep this short: an entry here is a field the
#: round trip below cannot vouch for.
_NOT_FREELY_SETTABLE = {
    # Restored only when voice_wakeword_persist is also on (wakeword_switch.py):
    # a live microphone is never switched on by a settings file alone.
    "voice_wakeword_enabled",
}


@pytest.mark.parametrize("name", sorted(set(_SCALAR_FIELDS) - _NOT_FREELY_SETTABLE))
def test_every_scalar_setting_survives_save_and_load(name: str) -> None:
    kept = []
    for changed in _changed_values(getattr(Settings(), name)):
        settings = Settings()
        setattr(settings, name, changed)
        document = json.loads(json.dumps(to_versioned(settings)))  # what lands on disk
        if getattr(from_versioned(document), name) == changed:
            kept.append(changed)
    assert kept, f"{name} did not survive a save and load"


def test_the_seven_named_settings_survive_save_load_and_settings_ok() -> None:
    settings = Settings()
    settings.launch_at_windows_startup = True
    settings.start_minimized_at_windows_startup = True
    settings.radio_resume_announcement = "brief"
    settings.markdown_profile_id = "github_style"
    settings.citation_style = "academic"
    settings.auto_clean_html_paste = True
    settings.list_auto_fill_numbers = True
    settings.ai_answer_delivery = "clipboard"
    expected = {
        "launch_at_windows_startup": True,
        "start_minimized_at_windows_startup": True,
        "radio_resume_announcement": "brief",
        "markdown_profile_id": "github_style",
        "citation_style": "academic",
        "auto_clean_html_paste": True,
        "list_auto_fill_numbers": True,
        "ai_answer_delivery": "clipboard",  # the eighth, found by the test above
    }
    reloaded = from_versioned(json.loads(json.dumps(to_versioned(settings))))
    # Settings OK merges the dialog's values into asdict() and reloads them.
    after_ok = Settings.from_dict({**asdict(reloaded)})
    for name, value in expected.items():
        assert getattr(reloaded, name) == value, name
        assert getattr(after_ok, name) == value, name


def test_an_old_settings_file_without_the_seven_keys_still_loads_defaults() -> None:
    # Backward compatibility: files written before the fix never held these
    # keys (or held junk), and must load to the defaults rather than fail.
    old_flat = {"theme": "dark", "soft_wrap": False}
    loaded = Settings.from_dict(old_flat)
    assert loaded.theme == "dark"
    assert loaded.launch_at_windows_startup is False
    assert loaded.radio_resume_announcement == "spoken"
    assert loaded.markdown_profile_id == "standard"
    assert loaded.citation_style == "footnotes"
    junk = Settings.from_dict({
        "radio_resume_announcement": "shouting",
        "markdown_profile_id": 7,
        "citation_style": None,
    })
    assert junk.radio_resume_announcement == "spoken"
    assert junk.markdown_profile_id == "standard"
    assert junk.citation_style == "footnotes"


def test_the_seven_survive_save_settings_and_load_settings_on_disk(
    tmp_path: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import quill.core.settings as settings_module

    monkeypatch.setattr(settings_module, "settings_path", lambda: tmp_path / "settings.json")
    settings = Settings()
    settings.start_minimized_at_windows_startup = True
    settings.citation_style = "academic"
    settings.list_auto_fill_numbers = True
    settings_module.save_settings(settings)
    loaded = settings_module.load_settings()
    assert loaded.start_minimized_at_windows_startup is True
    assert loaded.citation_style == "academic"
    assert loaded.list_auto_fill_numbers is True
