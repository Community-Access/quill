"""The setup wizard stores a keyboard pack's id, not its translated label (#4712 row 3).

It stored ``GetStringSelection()``, so the saved value followed the interface
language. Checking that found the rest: the four packs it listed do not exist,
the stored name matched nothing in ``KEYBOARD_PACKS``, and Finish never put a
pack's keys in force. The page now offers the real packs by id and Finish
applies a pack that actually changed.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

wx = pytest.importorskip("wx")

from quill.core.keymap_packs import (  # noqa: E402
    KEYBOARD_PACK_CUSTOM,
    KEYBOARD_PACK_DEFAULT,
    KEYBOARD_PACKS,
)
from quill.core.settings import Settings  # noqa: E402
from quill.ui import setup_wizard, setup_wizard_apply, setup_wizard_pages  # noqa: E402
from quill.ui.setup_wizard_apply import (  # noqa: E402
    canonical_pack_id,
    pack_label,
    pack_to_apply,
    wizard_pack_ids,
)


@pytest.fixture
def frame(wx_session_app):
    window = wx.Frame(None)
    yield window
    window.Destroy()


def _page(frame, settings: Settings):
    return setup_wizard_pages._KeyboardSoundPage(frame, settings)


def _translate_everything(monkeypatch) -> None:
    """Stand in for a non-English catalogue: every label comes back changed."""
    monkeypatch.setattr(
        setup_wizard_apply,
        "_PACK_LABELS",
        {pack_id: f"¿{pack_id}?" for pack_id in (*KEYBOARD_PACKS, KEYBOARD_PACK_CUSTOM)},
    )


def test_the_page_offers_the_packs_that_exist(frame) -> None:
    page = _page(frame, Settings())
    assert page._pack_ids == list(KEYBOARD_PACKS)
    assert page._pack.GetCount() == len(KEYBOARD_PACKS)
    assert page._pack.GetString(0) == "QUILL Default"


def test_the_stored_value_is_the_id_whatever_the_label_says(frame, monkeypatch) -> None:
    _translate_everything(monkeypatch)
    settings = Settings()
    page = _page(frame, settings)
    target = page._pack_ids.index("Windows Notepad")
    assert page._pack.GetString(target) == "¿Windows Notepad?"

    page._pack.SetSelection(target)
    page.collect(settings, {})

    assert settings.keyboard_pack == "Windows Notepad"
    assert settings.keyboard_pack in KEYBOARD_PACKS


def test_a_stored_id_is_found_again_under_a_translated_label(frame, monkeypatch) -> None:
    _translate_everything(monkeypatch)
    settings = Settings()
    settings.keyboard_pack = "Microsoft Word"

    page = _page(frame, settings)

    assert page._pack_ids[page._pack.GetSelection()] == "Microsoft Word"


def test_custom_keys_survive_a_walk_through_the_wizard(frame) -> None:
    settings = Settings()
    settings.keyboard_pack = KEYBOARD_PACK_CUSTOM

    page = _page(frame, settings)
    assert page._pack_ids[page._pack.GetSelection()] == KEYBOARD_PACK_CUSTOM
    page.collect(settings, {})

    assert settings.keyboard_pack == KEYBOARD_PACK_CUSTOM
    # ...and it is only offered to somebody who already has it.
    assert KEYBOARD_PACK_CUSTOM not in wizard_pack_ids(KEYBOARD_PACK_DEFAULT)


@pytest.mark.parametrize(
    ("stored", "meaning"),
    [
        ("Quill Default", KEYBOARD_PACK_DEFAULT),
        ("QUILL Default", KEYBOARD_PACK_DEFAULT),  # the label an older build stored
        ("JAWS Compatible", KEYBOARD_PACK_DEFAULT),  # a pack that never existed
        ("", KEYBOARD_PACK_DEFAULT),
        ("vs code", "VS Code"),
        ("Custom", KEYBOARD_PACK_CUSTOM),
    ],
)
def test_older_stored_values_resolve_to_a_real_id(stored: str, meaning: str) -> None:
    assert canonical_pack_id(stored) == meaning


def test_every_pack_has_a_label_of_its_own() -> None:
    labels = [pack_label(pack_id) for pack_id in (*KEYBOARD_PACKS, KEYBOARD_PACK_CUSTOM)]
    assert len(set(labels)) == len(labels)
    assert all(labels)


@pytest.mark.parametrize(
    ("before", "after", "applied"),
    [
        ("Quill Default", "Windows Notepad", "Windows Notepad"),
        ("Windows Notepad", "Quill Default", "Quill Default"),
        # Only the spelling of the stored value changed: the keymap is left alone.
        ("QUILL Default", "Quill Default", None),
        ("JAWS Compatible", "Quill Default", None),
        ("Custom", "Custom", None),
        ("Microsoft Word", "Microsoft Word", None),
    ],
)
def test_only_a_real_change_of_pack_is_applied(before, after, applied) -> None:
    assert pack_to_apply(before, after) == applied


class _FakeWizard:
    """Stands in for the dialog: 'the user' picks a pack and presses Finish."""

    choose = "VS Code"
    result = wx.ID_OK

    def __init__(self, _parent, settings, _features, **_kwargs) -> None:
        self._settings = settings

    def ShowModal(self) -> int:
        if self.result == wx.ID_OK:
            self._settings.keyboard_pack = self.choose
        return self.result

    def Destroy(self) -> None:
        return None


def _run(monkeypatch, *, before: str, choose: str, result: int = wx.ID_OK) -> list[str]:
    monkeypatch.setattr(setup_wizard_pages, "SetupWizardDialog", _FakeWizard)
    monkeypatch.setattr(_FakeWizard, "choose", choose)
    monkeypatch.setattr(_FakeWizard, "result", result)
    settings = SimpleNamespace(keyboard_pack=before, setup_wizard_completed=False)
    applied: list[str] = []
    setup_wizard.run_setup_wizard(None, settings, object(), apply_keyboard_pack=applied.append)
    return applied


def test_finish_puts_the_chosen_pack_in_force(monkeypatch) -> None:
    assert _run(monkeypatch, before="Quill Default", choose="VS Code") == ["VS Code"]


def test_finish_without_a_change_leaves_the_keymap_alone(monkeypatch) -> None:
    assert _run(monkeypatch, before="Custom", choose="Custom") == []
    assert _run(monkeypatch, before="QUILL Default", choose="Quill Default") == []


def test_cancel_applies_nothing(monkeypatch) -> None:
    assert _run(monkeypatch, before="Quill Default", choose="VS Code", result=wx.ID_CANCEL) == []
