"""Verbosity Preferences uses current state and commits or cancels (#4702 C102).

Every launcher on the panel used to hand its dialog a fresh, empty object and
drop the answer: the token editor always opened on the built-in wording, the
history was a new empty one per press, Import threw the profile away, Safe
Mode's resets reset nothing, and a pack previewed and then cancelled was no
different from one installed, because neither was installed.

The dialogs are replaced by recorders here, patched in the modules the panel
imports them from, so each test states what the panel hands in and what it
does with the answer. The two dialogs whose own behaviour changed (Safe Mode,
Import / Export) are driven for real further down.
"""

from __future__ import annotations

import pytest

wx = pytest.importorskip("wx")

from quill.core.verbosity.channels import Channel  # noqa: E402
from quill.core.verbosity.controller import VerbosityController  # noqa: E402
from quill.core.verbosity.history import AnnouncementHistory  # noqa: E402
from quill.core.verbosity.profiles import BUILTIN_PROFILES, CustomProfile  # noqa: E402
from quill.core.verbosity.qvp import QVPInstallResult, QVPPack, QVPTemplate  # noqa: E402
from quill.core.verbosity.registry import default_registry  # noqa: E402
from quill.core.verbosity.storage import VerbosityCustomData  # noqa: E402
from quill.ui import (  # noqa: E402
    verbosity_data_order,
    verbosity_history,
    verbosity_import_export,
    verbosity_library,
    verbosity_qvp_install,
    verbosity_safe_mode,
    verbosity_token_editor,
)
from quill.ui.verbosity_prefs import VerbosityPrefsPanel  # noqa: E402


@pytest.fixture
def frame(wx_session_app):
    window = wx.Frame(None)
    yield window
    window.Destroy()


class _Recorder:
    """Stands in for one dialog class: records what it was built with."""

    def __init__(self, *, code: int = wx.ID_CANCEL, **answers: object) -> None:
        self.calls: list[tuple[tuple, dict]] = []
        self._code = code
        self._answers = answers

    def __call__(self, *args: object, **kwargs: object) -> _Recorder:
        self.calls.append((args, kwargs))
        return self

    def __getattr__(self, name: str) -> object:
        try:
            return self._answers[name]
        except KeyError:
            raise AttributeError(name) from None

    def show(self) -> int:
        return self._code


class _Harness:
    def __init__(self, frame: wx.Frame, custom: VerbosityCustomData | None = None, **kw) -> None:
        self.spoken: list[str] = []
        self.saved: list[dict] = []
        self.fail_with: OSError | None = None
        self.panel = VerbosityPrefsPanel(
            frame,
            announce_cb=self.spoken.append,
            custom=custom,
            save_cb=self._save,
            **kw,
        )
        self.spoken.clear()

    def _save(self, data: VerbosityCustomData) -> None:
        if self.fail_with is not None:
            raise self.fail_with
        self.saved.append(data.to_dict())

    def select(self, verb_id: str) -> None:
        ids = [verb.id for verb in self.panel._visible]
        self.panel._verb_list.SetSelection(ids.index(verb_id))
        self.panel._on_verb()


def _verb_with_order():
    return next(v for v in default_registry().all() if v.default_data_order is not None)


def _any_verb():
    return default_registry().all()[0]


# -- Token editor ----------------------------------------------------------- #


def test_token_editor_opens_on_the_saved_wording(frame, monkeypatch) -> None:
    verb = _any_verb()
    custom = VerbosityCustomData(per_verb_overrides={verb.id: "My wording"})
    harness = _Harness(frame, custom)
    harness.select(verb.id)
    editor = _Recorder(template=None)
    monkeypatch.setattr(verbosity_token_editor, "VerbosityTokenEditorDialog", editor)

    harness.panel._launch_token_editor()

    assert editor.calls[0][1]["template"] == "My wording"
    assert "yours: My wording" in harness.panel._detail.GetValue()


def test_token_editor_save_is_committed_saved_and_spoken(frame, monkeypatch) -> None:
    verb = _any_verb()
    harness = _Harness(frame)
    harness.select(verb.id)
    monkeypatch.setattr(
        verbosity_token_editor,
        "VerbosityTokenEditorDialog",
        _Recorder(code=wx.ID_SAVE, template="Reworded"),
    )

    harness.panel._launch_token_editor()

    assert harness.panel.custom.per_verb_overrides == {verb.id: "Reworded"}
    assert harness.saved[-1]["per_verb_overrides"] == {verb.id: "Reworded"}
    assert harness.spoken == [f"Saved the announcement for {verb.human_name}."]
    assert harness.panel._status.GetLabel() == harness.spoken[0]


def test_token_editor_cancel_changes_nothing_and_says_nothing(frame, monkeypatch) -> None:
    verb = _any_verb()
    harness = _Harness(frame, VerbosityCustomData(per_verb_overrides={verb.id: "Kept"}))
    harness.select(verb.id)
    monkeypatch.setattr(
        verbosity_token_editor, "VerbosityTokenEditorDialog", _Recorder(template=None)
    )

    harness.panel._launch_token_editor()

    assert harness.panel.custom.per_verb_overrides == {verb.id: "Kept"}
    assert harness.saved == []
    assert harness.spoken == []


def test_a_save_that_fails_is_spoken_as_a_failure(frame, monkeypatch) -> None:
    verb = _any_verb()
    harness = _Harness(frame)
    harness.fail_with = OSError("disk full")
    harness.select(verb.id)
    monkeypatch.setattr(
        verbosity_token_editor,
        "VerbosityTokenEditorDialog",
        _Recorder(code=wx.ID_SAVE, template="Reworded"),
    )

    harness.panel._launch_token_editor()

    assert len(harness.spoken) == 1
    assert "Could not save it: disk full" in harness.spoken[0]


# -- Data order -------------------------------------------------------------- #


def test_data_order_opens_on_the_saved_order_and_commits_the_new_one(frame, monkeypatch) -> None:
    verb = _verb_with_order()
    default = verb.default_data_order
    flipped = list(reversed(default.fields))
    harness = _Harness(frame, VerbosityCustomData(data_order={verb.id: flipped}))
    harness.select(verb.id)
    back = default  # the user puts it back the built-in way round
    dialog = _Recorder(code=wx.ID_SAVE, order=back)
    monkeypatch.setattr(verbosity_data_order, "VerbosityDataOrderDialog", dialog)

    harness.panel._launch_data_order()

    assert list(dialog.calls[0][0][1].fields) == flipped
    assert harness.panel.custom.data_order == {}
    assert harness.spoken == [f"{verb.human_name} is back to its built-in field order."]
    assert harness.saved


def test_data_order_cancel_keeps_the_saved_order(frame, monkeypatch) -> None:
    verb = _verb_with_order()
    flipped = list(reversed(verb.default_data_order.fields))
    harness = _Harness(frame, VerbosityCustomData(data_order={verb.id: flipped}))
    harness.select(verb.id)
    monkeypatch.setattr(verbosity_data_order, "VerbosityDataOrderDialog", _Recorder(order=None))

    harness.panel._launch_data_order()

    assert harness.panel.custom.data_order == {verb.id: flipped}
    assert harness.saved == [] and harness.spoken == []


# -- History ----------------------------------------------------------------- #


def test_history_is_the_live_one_every_time(frame, monkeypatch) -> None:
    live = AnnouncementHistory()
    harness = _Harness(frame, history=live)
    dialog = _Recorder()
    monkeypatch.setattr(verbosity_history, "VerbosityHistoryDialog", dialog)

    harness.panel._launch_history()
    harness.panel._launch_history()

    assert [call[0][1] for call in dialog.calls] == [live, live]


# -- Import / Export --------------------------------------------------------- #


def test_export_is_handed_the_customizations_as_they_stand(frame, monkeypatch) -> None:
    verb = _any_verb()
    harness = _Harness(
        frame,
        VerbosityCustomData(per_verb_overrides={verb.id: "Mine"}),
        profile=BUILTIN_PROFILES["Expert"],
    )
    harness.panel._channels["Sound"].SetValue(False)
    dialog = _Recorder(imported=None)
    monkeypatch.setattr(verbosity_import_export, "VerbosityImportExportDialog", dialog)

    harness.panel._launch_import_export()

    current = dialog.calls[0][0][1]
    assert current.name == "Expert"
    assert current.per_verb_overrides == {verb.id: "Mine"}
    assert Channel.SOUND not in current.channels
    # Closed without importing: nothing changed, nothing saved, nothing said.
    assert harness.saved == [] and harness.spoken == []


def test_an_imported_profile_is_adopted_saved_and_reported(frame, monkeypatch) -> None:
    verb = _any_verb()
    applied: list[str] = []
    harness = _Harness(
        frame,
        VerbosityCustomData(per_verb_overrides={"gone.verb": "old"}),
        profile_cb=lambda profile: applied.append(profile.name),
    )
    imported = CustomProfile(
        name="Travel",
        base="Quiet",
        channels=Channel.VISUAL | Channel.BRAILLE,
        per_verb_overrides={verb.id: "Short"},
        per_chord_overrides={"Ctrl+Right": "w"},
    )
    monkeypatch.setattr(
        verbosity_import_export,
        "VerbosityImportExportDialog",
        _Recorder(code=wx.ID_OK, imported=imported),
    )

    harness.panel._launch_import_export()

    assert harness.panel.custom.per_verb_overrides == {verb.id: "Short"}
    assert harness.panel.chord_overrides == {"Ctrl+Right": "w"}
    assert harness.panel.selected_profile.name == "Quiet"
    assert applied == ["Quiet"]
    assert harness.panel.channel_mix() == Channel.VISUAL | Channel.BRAILLE
    assert harness.saved[-1]["per_verb_overrides"] == {verb.id: "Short"}
    assert harness.spoken == [
        "Now using 1 custom announcement and 1 per-chord override from Travel."
    ]


# -- Safe Mode ---------------------------------------------------------------- #


def _safe_mode(monkeypatch, action: str | None) -> _Recorder:
    dialog = _Recorder(code=wx.ID_OK if action else wx.ID_CLOSE, action=action)
    monkeypatch.setattr(verbosity_safe_mode, "VerbositySafeModeDialog", dialog)
    return dialog


def test_reset_selected_verb_resets_that_verb(frame, monkeypatch) -> None:
    verb, other = default_registry().all()[:2]
    harness = _Harness(
        frame, VerbosityCustomData(per_verb_overrides={verb.id: "Mine", other.id: "Also mine"})
    )
    harness.select(verb.id)
    _safe_mode(monkeypatch, verbosity_safe_mode.ACTION_RESET_VERB)

    harness.panel._launch_safe_mode()

    assert harness.panel.custom.per_verb_overrides == {other.id: "Also mine"}
    assert harness.spoken == [f"Reset {verb.human_name} to its built-in announcement."]
    assert harness.saved


def test_reset_with_nothing_to_reset_says_so(frame, monkeypatch) -> None:
    verb = _any_verb()
    harness = _Harness(frame)
    harness.select(verb.id)
    _safe_mode(monkeypatch, verbosity_safe_mode.ACTION_RESET_VERB)

    harness.panel._launch_safe_mode()

    assert harness.spoken[0].startswith("Nothing to reset")


def test_restore_built_in_removes_every_customization(frame, monkeypatch) -> None:
    verb = _any_verb()
    harness = _Harness(
        frame,
        VerbosityCustomData(
            per_verb_overrides={verb.id: "Mine"},
            per_chord_overrides={"Ctrl+Right": "w"},
            templates={"Keep": "x"},
        ),
    )
    _safe_mode(monkeypatch, verbosity_safe_mode.ACTION_RESTORE_BUILTIN)

    harness.panel._launch_safe_mode()

    data = harness.panel.custom
    assert (data.per_verb_overrides, data.per_chord_overrides, data.templates) == ({}, {}, {})
    assert harness.spoken == ["Restored built-in defaults. Removed 3 customizations."]


def test_closing_safe_mode_changes_nothing(frame, monkeypatch) -> None:
    verb = _any_verb()
    harness = _Harness(frame, VerbosityCustomData(per_verb_overrides={verb.id: "Mine"}))
    _safe_mode(monkeypatch, None)

    harness.panel._launch_safe_mode()

    assert harness.panel.custom.per_verb_overrides == {verb.id: "Mine"}
    assert harness.saved == [] and harness.spoken == []


def test_disable_reaches_the_host_and_the_next_visit_offers_the_way_back(
    frame, monkeypatch
) -> None:
    switched: list[bool] = []
    harness = _Harness(frame, custom_disabled_cb=switched.append)
    dialog = _safe_mode(monkeypatch, verbosity_safe_mode.ACTION_DISABLE_CUSTOM)

    harness.panel._launch_safe_mode()

    assert switched == [True]
    assert dialog.calls[0][1]["custom_disabled"] is False
    assert "Custom verbosity is off" in harness.spoken[0]

    dialog = _safe_mode(monkeypatch, verbosity_safe_mode.ACTION_ENABLE_CUSTOM)
    harness.panel._launch_safe_mode()

    assert dialog.calls[0][1]["custom_disabled"] is True
    assert switched == [True, False]
    assert harness.spoken[-1] == "Custom verbosity is back on."


def test_safe_mode_export_says_only_what_happened(frame) -> None:
    """The real dialog: a cancelled export is not an export."""
    spoken: list[str] = []
    answers: list[str | None] = [None, "Exported profile to mine.json."]
    dlg = verbosity_safe_mode.VerbositySafeModeDialog(
        frame, announce_cb=spoken.append, export_cb=lambda: answers.pop(0)
    )
    try:
        dlg._on_export()
        assert spoken == [] and dlg.action is None
        dlg._on_export()
        assert spoken == ["Exported profile to mine.json."]
        assert dlg.action == verbosity_safe_mode.ACTION_EXPORT
    finally:
        dlg.dialog.Destroy()


def test_safe_mode_without_an_exporter_does_not_offer_one(frame) -> None:
    dlg = verbosity_safe_mode.VerbositySafeModeDialog(frame, custom_disabled=True)
    try:
        assert not dlg._export_btn.IsEnabled()
        assert dlg._disable_btn.GetLabel() == "Turn custom verbosity back &on"
    finally:
        dlg.dialog.Destroy()


# -- Install Pack ------------------------------------------------------------- #


def _pack_result() -> QVPInstallResult:
    template = QVPTemplate(
        id="pack.one", name="Terse line", applies_to=_any_verb().id, template="L {line}"
    )
    pack = QVPPack(
        schema_version="1",
        kind="verbosity-pack",
        min_quill_version="0.0.1",
        name="Terse Pack",
        author="A",
        description="",
        version="1.0.0",
        license="MIT",
        templates=(template,),
    )
    return QVPInstallResult(pack=pack, ok=True, accepted=(template,))


def test_a_pack_previewed_then_cancelled_is_not_installed(frame, monkeypatch) -> None:
    harness = _Harness(frame)
    monkeypatch.setattr(
        verbosity_qvp_install,
        "VerbosityQvpInstallDialog",
        _Recorder(code=wx.ID_CANCEL, result=_pack_result()),
    )

    harness.panel._launch_qvp_install()

    assert harness.panel.custom.templates == {}
    assert harness.saved == [] and harness.spoken == []


def test_an_installed_pack_joins_the_templates_the_library_opens_on(frame, monkeypatch) -> None:
    harness = _Harness(frame)
    installer = _Recorder(code=wx.ID_OK, result=_pack_result())
    monkeypatch.setattr(verbosity_qvp_install, "VerbosityQvpInstallDialog", installer)

    harness.panel._launch_qvp_install()

    assert harness.panel.custom.templates == {"Terse line": "L {line}"}
    assert harness.spoken == ["Installed 1 template from Terse Pack. Find them under Templates."]
    assert harness.saved

    library = _Recorder(code=wx.ID_CLOSE)
    monkeypatch.setattr(verbosity_library, "VerbosityLibraryDialog", library)
    harness.panel._launch_library()
    opened_on = library.calls[0][0][1]
    assert opened_on.get("Terse line") is not None

    # A second visit is told what is already installed, so a repeat collides.
    harness.panel._launch_qvp_install()
    assert installer.calls[-1][1]["installed_template_ids"] == ("pack.one",)


def test_templates_saved_in_the_library_are_kept(frame, monkeypatch) -> None:
    harness = _Harness(frame)

    class _SavingLibrary(_Recorder):
        def show(self) -> int:
            self.calls[-1][0][1].save("Mine", "Line {line}")
            return wx.ID_CLOSE

    monkeypatch.setattr(verbosity_library, "VerbosityLibraryDialog", _SavingLibrary())

    harness.panel._launch_library()

    assert harness.saved[-1]["templates"] == {"Mine": "Line {line}"}
    # The library spoke the save itself; the panel does not say it twice.
    assert harness.spoken == []


# -- The saved wording is the wording in force -------------------------------- #


def test_saved_wording_is_spoken_and_safe_mode_takes_it_out_without_losing_it() -> None:
    verb = _any_verb()
    controller = VerbosityController()
    builtin = controller.process("x", verb_id=verb.id, ctx={}, record=False).visual

    controller.apply_custom(per_verb={verb.id: "Custom wording"})
    assert controller.process("x", verb_id=verb.id, ctx={}, record=False).visual == (
        "Custom wording"
    )

    controller.set_custom_disabled(True)
    assert controller.process("x", verb_id=verb.id, ctx={}, record=False).visual == builtin

    controller.set_custom_disabled(False)
    assert controller.process("x", verb_id=verb.id, ctx={}, record=False).visual == (
        "Custom wording"
    )


def test_the_panel_opens_on_the_profile_in_force(frame) -> None:
    harness = _Harness(frame, profile=BUILTIN_PROFILES["Expert"])
    assert harness.panel.selected_profile.name == "Expert"
