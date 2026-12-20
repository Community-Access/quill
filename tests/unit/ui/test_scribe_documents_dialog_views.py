"""Documents in My Scribe Account: each request fills the view it was made for.

#4703 row 15: a load answered after the person switched between Documents and
Trash (or refreshed again) is dropped, never filling the other view; a
Recover, Move to Trash or Delete Forever that finishes after a view switch
refreshes the view on screen without pulling focus into the one left.
#4703 row 43: a later load that works but finds nothing replaces an earlier
"could not be loaded" with the empty sentence.

A fake Scribe client and a hand-run background pool: no account, no network.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

import pytest

from quill.core.scribe.errors import ScribeError
from quill.core.scribe.model import DocumentSummary

pytestmark = pytest.mark.usefixtures("wx_session_app")


class _Client:
    def __init__(self) -> None:
        self.live = [DocumentSummary(id="live1", title="Live one.pdf")]
        self.trash = [DocumentSummary(id="bin1", title="Binned.pdf")]
        self.calls: list[tuple[str, str]] = []

    def list_documents(self) -> tuple[list[DocumentSummary], Any]:
        return list(self.live), None

    def list_trash(self) -> list[DocumentSummary]:
        return list(self.trash)

    def account(self) -> Any:
        return SimpleNamespace(pages_phrase=lambda: "40 pages left")

    def recover(self, doc_id: str) -> None:
        self.calls.append(("recover", doc_id))

    def delete_forever(self, doc_id: str) -> None:
        self.calls.append(("delete", doc_id))


class _Controller:
    app_name = "QUILL"

    def __init__(self) -> None:
        self.server = _Client()
        self.said: list[str] = []
        self.host = SimpleNamespace(scribe_announce=self.said.append)
        self.held: list[Any] = []

    def client(self) -> _Client:
        return self.server

    def buy_pages(self) -> None:
        pass

    def _background(self, work: Any, done: Any, failed: Any = None) -> None:
        def run(error: BaseException | None = None) -> None:
            if error is not None:
                failed(error)
                return
            done(work())

        self.held.append(run)

    def finish(self, index: int = 0, error: BaseException | None = None) -> None:
        self.held.pop(index)(error)


@pytest.fixture
def made(monkeypatch: pytest.MonkeyPatch) -> Any:
    from quill.ui import scribe_documents_dialog as module

    monkeypatch.setattr(module.wx, "CallLater", lambda _ms, fn, *a: fn(*a))
    controller = _Controller()
    dialog = module.ScribeDocumentsDialog(None, controller)
    yield dialog, controller
    if dialog:
        dialog.Destroy()


def _titles(dialog: Any) -> list[str]:
    return [dialog.list.GetItemText(i) for i in range(dialog.list.GetItemCount())]


def _switch(dialog: Any, trash: bool) -> None:
    dialog.show.SetSelection(1 if trash else 0)
    dialog.load()


def test_a_documents_answer_arriving_after_switching_to_trash_is_dropped(made: Any) -> None:
    dialog, controller = made
    _switch(dialog, trash=True)  # the first (Documents) request is still out
    controller.finish(0)  # the stale Documents answer comes back first
    assert _titles(dialog) == [] and dialog._documents == []
    controller.finish(0)  # then the Trash answer
    assert _titles(dialog) == ["Binned.pdf"]
    assert dialog.selected().id == "bin1"


def test_an_older_refresh_never_overwrites_a_newer_one(made: Any) -> None:
    dialog, controller = made
    controller.finish(0)
    controller.server.live = [DocumentSummary(id="new", title="Newer.pdf")]
    dialog.load()
    controller.finish(0)
    assert _titles(dialog) == ["Newer.pdf"]


def test_a_stale_failure_does_not_mark_the_new_view_as_failed(made: Any) -> None:
    dialog, controller = made
    _switch(dialog, trash=True)
    controller.finish(0, ScribeError("offline"))  # the Documents request, now stale
    assert controller.said == []
    assert not dialog.empty.GetValue().startswith("Your documents could not")


def test_recover_finishing_after_a_view_switch_refreshes_the_view_on_screen(
    made: Any,
) -> None:
    dialog, controller = made
    controller.finish(0)
    _switch(dialog, trash=True)
    controller.finish(0)
    dialog.run("recover")  # acts on the selected trash row
    _switch(dialog, trash=False)  # the person goes back to Documents meanwhile
    controller.finish(1)  # the Documents load
    assert dialog.selected().id == "live1"
    controller.finish(0)  # the recover itself
    assert controller.server.calls == [("recover", "bin1")]
    assert controller.said == ["Binned.pdf recovered."]
    assert dialog.trash_view is False
    controller.finish(0)  # the refresh it asked for: Documents, still in view
    assert _titles(dialog) == ["Live one.pdf"]


def test_delete_forever_acts_on_the_document_confirmed(
    made: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import wx

    from quill.ui import scribe_documents_dialog as module

    dialog, controller = made
    controller.finish(0)
    _switch(dialog, trash=True)
    controller.server.trash.append(DocumentSummary(id="bin2", title="Second.pdf"))
    controller.finish(0)

    def confirm(*_a: Any) -> int:
        # A refresh lands while the question is open: a different row is now first.
        controller.server.trash.reverse()
        dialog.load()
        controller.finish(0)
        return wx.ID_OK

    monkeypatch.setattr(module, "show_modal_dialog", confirm)
    dialog.run("delete")
    controller.finish(0)
    assert controller.server.calls == [("delete", "bin1")]
    assert controller.said == ["Binned.pdf deleted forever."]


def test_delete_confirmed_while_the_list_reloads_still_deletes_that_document(
    made: Any, monkeypatch: pytest.MonkeyPatch
) -> None:
    import wx

    from quill.ui import scribe_documents_dialog as module

    dialog, controller = made
    controller.finish(0)
    _switch(dialog, trash=True)
    controller.finish(0)

    def confirm(*_a: Any) -> int:
        dialog.load()  # a reload is still out when the person confirms
        return wx.ID_OK

    monkeypatch.setattr(module, "show_modal_dialog", confirm)
    dialog.run("delete")
    controller.finish(1)
    assert controller.server.calls == [("delete", "bin1")]


def test_an_empty_successful_refresh_clears_the_earlier_error(made: Any) -> None:
    dialog, controller = made
    controller.finish(0, ScribeError("offline"))
    assert dialog.empty.GetValue() == "Your documents could not be loaded: offline"
    controller.server.live = []
    dialog.run("refresh")
    controller.finish(0)
    assert dialog.empty.GetValue() == "No documents in your Scribe account."
