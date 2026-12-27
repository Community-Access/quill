"""Actual owner transition leases and stale replay/copy/focus callbacks."""

from __future__ import annotations

from types import SimpleNamespace

from quill.core.ai.agent_presenting import Presenting
from quill.core.announce import AnnouncementService
from quill.core.announce.presentation_transition import ReplayLease
from quill.core.verbosity.engine import VerbosityEngine
from quill.core.verbosity.history import AnnouncementHistory
from quill.ui.announce_commands import AnnounceCommandsMixin
from quill.ui.verbosity_history import VerbosityHistoryDialog


def test_owner_transition_invalidates_old_lease_without_affecting_foreign_owner():
    service, other = AnnouncementService(), AnnouncementService()
    cleared = []
    first = ReplayLease(service, service.presentation_epoch, lambda: cleared.append("one"))
    foreign = ReplayLease(other, other.presentation_epoch, lambda: cleared.append("other"))
    service.set_presentation_protection(Presenting(True))
    assert not first.valid and foreign.valid and cleared == ["one"]
    protected = ReplayLease(service, service.presentation_epoch, lambda: cleared.append("two"))
    service.set_presentation_protection(None)
    assert not protected.valid and not first.valid and foreign.valid
    assert cleared == ["one", "two"]
    foreign.close()
    assert not foreign.valid


class Control:
    def __init__(self):
        self.value = "raw private dialog cache"
        self.disabled = False

    def ChangeValue(self, text):
        self.value = text

    def Clear(self):
        self.value = ""

    def Disable(self):
        self.disabled = True

    def GetSelection(self):
        return 0


def test_actual_history_dialog_stale_actions_and_protected_recording():
    engine = VerbosityEngine()
    history = AnnouncementHistory(redact_text=False)
    before = engine.speak("doc.save", {"name": "private-before.md"})
    history.record_announcement(before, token_values={"name": "private-before.md"})
    sent, copied, closed = [], [], []
    dialog = VerbosityHistoryDialog.__new__(VerbosityHistoryDialog)
    dialog._history = history
    dialog._announce = sent.append
    dialog._copy = copied.append
    dialog._entries = list(history.all())
    dialog._visible = list(dialog._entries)
    dialog._filter, dialog._list, dialog._detail = Control(), Control(), Control()
    dialog._replay_btn, dialog._copy_btn = Control(), Control()
    dialog._explain_btn, dialog._clear_btn = Control(), Control()
    dialog.dialog = SimpleNamespace(IsModal=lambda: True, EndModal=closed.append)
    dialog._lease = ReplayLease(history, history.presentation_epoch, dialog._invalidate)
    dialog._on_replay()
    assert "private-before.md" in sent[-1]
    sent.clear()
    history.set_presenting(True)
    assert dialog._entries == dialog._visible == []
    assert dialog._detail.value == dialog._list.value == dialog._filter.value == ""
    assert dialog._copy_btn.disabled and closed
    dialog._on_replay()
    dialog._on_copy()
    dialog._on_explain()
    dialog._on_clear()
    assert sent == copied == []
    during = engine.speak("doc.save", {"name": "private-during.md"})
    history.record_announcement(during, token_values={"name": "private-during.md"})
    history.set_presenting(False)
    dialog._on_replay()
    dialog._on_copy()
    dialog._on_explain()
    assert sent == copied == []
    # A fresh ordinary post-exit review may read earlier ordinary history.
    assert "private-before.md" in repr(history.all()[0])
    assert "private-during.md" not in repr(history.all()[1])
    assert not history.all()[1].token_values


def test_repeat_last_announcement_does_not_deliver_raw_cache_across_transition():
    service = AnnouncementService()
    said = []

    class Shell(AnnounceCommandsMixin):
        def _announce_service(self):
            return service

        def _last_announcement_text(self):
            service.set_presentation_protection(Presenting(True))
            service.set_presentation_protection(None)
            return "private stale cached string"

        def _announce(self, text, **_kw):
            said.append(text)

    shell = Shell()
    shell.repeat_last_announcement()
    assert not said


def test_fresh_shell_cache_projection_fails_closed_and_does_not_change_unprotected_output():
    service = AnnouncementService()
    raw = "password='short secret phrase'"
    assert service.safe_output_text(raw) == raw
    service.set_presentation_protection(Presenting(True))
    assert "short secret phrase" not in service.safe_output_text(raw)
    service.set_presentation_protection(
        SimpleNamespace(text=lambda _: (_ for _ in ()).throw(ValueError()))
    )
    assert service.safe_output_text(raw) == "Announcement details hidden while presenting"
    service.set_presentation_protection(None)
    assert service.safe_output_text(raw) == raw


def test_actual_main_frame_protects_status_echo_and_pre_fanout(monkeypatch):
    from quill.ui import main_frame

    service = AnnouncementService()
    owner = SimpleNamespace(
        _announcement_service=service,
        _announce_service=lambda: service,
        _announcement_error_reported="",
        _verbosity_controller=None,
        settings=SimpleNamespace(announcement_echo_history=True),
        frame=None,
    )
    displayed, logged = [], []
    owner._refresh_statusbar = lambda: displayed.append(owner._status_message)
    owner._record_spoken = lambda text: main_frame.MainFrame._record_spoken(owner, text)
    monkeypatch.setattr(
        main_frame, "log_unspoken", lambda _frame, text, _reason: logged.append(text)
    )
    raw = "password='short secret phrase'"
    service.set_presentation_protection(Presenting(True))
    main_frame.MainFrame._announce_locked(owner, raw)
    assert all("short secret phrase" not in text for text in displayed)
    assert "short secret phrase" not in repr(owner._spoken_echo_history)
    assert "short secret phrase" not in repr(logged)
    service.set_presentation_protection(None)
    main_frame.MainFrame._announce_locked(owner, raw)
    assert displayed[-1] == raw and owner._spoken_echo_history[-1] == raw


def test_actual_spoken_echo_invalidates_old_control_and_delayed_focus(monkeypatch):
    from quill.ui import main_frame

    service = AnnouncementService()
    focus, queued, closed, controls = [], [], [], []

    class Widget:
        def __init__(self, *_args, **kw):
            self.value = kw.get("value", "")

        def SetName(self, _name):
            pass

        def SetFocus(self):
            focus.append(self)

        def ChangeValue(self, value):
            self.value = value

        def SetDefault(self):
            pass

    class Dialog(Widget):
        def SetSizer(self, _sizer):
            pass

        def IsModal(self):
            return True

        def EndModal(self, code):
            closed.append(code)

        def Destroy(self):
            pass

    class Sizer:
        def __init__(self, *_a):
            pass

        def Add(self, *_a):
            pass

        def AddButton(self, *_a):
            pass

        def Realize(self):
            pass

    def text(*args, **kwargs):
        control = Widget(*args, **kwargs)
        controls.append(control)
        return control

    wx = SimpleNamespace(
        Dialog=Dialog,
        TextCtrl=text,
        Button=Widget,
        StaticText=Widget,
        BoxSizer=Sizer,
        StdDialogButtonSizer=Sizer,
        CallAfter=queued.append,
        DEFAULT_DIALOG_STYLE=1,
        RESIZE_BORDER=2,
        VERTICAL=4,
        ALL=8,
        EXPAND=16,
        TE_MULTILINE=32,
        TE_READONLY=64,
        TE_DONTWRAP=128,
        ID_OK=1,
        ID_CANCEL=2,
    )
    editor = Widget()
    owner = SimpleNamespace(
        _wx=wx,
        _announce_service=lambda: service,
        _spoken_echo_history=["raw private prior text"],
        frame=None,
        editor=editor,
        settings=None,
    )
    monkeypatch.setattr(main_frame, "apply_modal_ids", lambda *_a, **_kw: None)
    monkeypatch.setattr(main_frame, "dip_size", lambda _owner, w, h: (w, h))

    def modal(_dialog, _title):
        assert "raw private prior text" in controls[0].value
        service.set_presentation_protection(Presenting(True))
        service.set_presentation_protection(None)
        assert controls[0].value == ""
        assert closed == [wx.ID_CANCEL]

    owner._show_modal_dialog = modal
    main_frame.MainFrame.show_spoken_echo(owner)
    assert queued
    queued.pop()()
    assert focus == [editor]  # no stale focus on the cleared/destroyed control
