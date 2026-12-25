"""Quillin Hub submission reports two facts accurately (#4705 row 21).

Whether the local checks passed, and whether anything was submitted. The
headline used to come from validation alone, so an unsigned artifact -- which
the Hub rejects at the door -- was reported as "Passed" and "ready", under a
window titled "Submit to Quillin Hub" that never submits anything.

Validation, the signature check and the browser are all mocked: no file is
validated, no key is read and nothing is opened.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

wx = pytest.importorskip("wx")

from quill.ui import quillin_hub_submit as hub  # noqa: E402

_VERIFIED = SimpleNamespace(signed=True, verified=True, signer_key_id="KEY1", error=None)
_UNSIGNED = SimpleNamespace(signed=False, verified=False, signer_key_id=None, error=None)
_INVALID = SimpleNamespace(signed=True, verified=False, signer_key_id=None, error="bad key")


class _Picker:
    def __init__(self, *_a: object, **_k: object) -> None:
        pass

    def __enter__(self) -> _Picker:
        return self

    def __exit__(self, *_exc: object) -> None:
        return None

    def GetPath(self) -> str:
        return "C:/somewhere/pack.qsp"


@pytest.fixture
def run(wx_session_app, monkeypatch):
    """Drive ``open_hub_submission`` with mocked outcomes; return what was shown."""
    frame = wx.Frame(None)

    def _run(status: str, signature: SimpleNamespace, *, live: bool = False) -> SimpleNamespace:
        from quill.tools import artifact_validate, signing

        monkeypatch.setattr(artifact_validate, "validate_artifact", lambda _t: {"status": status})
        monkeypatch.setattr(artifact_validate, "render_report", lambda _r: "REPORT BODY")
        monkeypatch.setattr(signing, "signature_status", lambda _t: signature)
        monkeypatch.setattr(hub, "HUB_IS_LIVE", live)
        monkeypatch.setattr(wx, "FileDialog", _Picker)
        seen = SimpleNamespace(spoken=[], text="", buttons=[], focus_is_results=False)

        def show_modal(dialog: object, _title: str) -> int:
            if isinstance(dialog, _Picker):
                return wx.ID_OK
            for child in dialog.GetChildren():
                if isinstance(child, wx.TextCtrl):
                    seen.text = child.GetValue()
                elif isinstance(child, wx.Button):
                    seen.buttons.append(child.GetLabel())
            return wx.ID_OK

        hub.open_hub_submission(
            frame, wx, announce=seen.spoken.append, show_modal_dialog=show_modal
        )
        return seen

    yield _run
    frame.Destroy()


def test_passed_and_verified_says_both_and_that_nothing_was_sent(run) -> None:
    seen = run("pass", _VERIFIED)
    first = seen.text.splitlines()[0]
    assert first == (
        "Local checks passed and the signature is verified. Nothing has been submitted."
    )
    assert "not open yet" in seen.text
    assert "REPORT BODY" in seen.text


def test_unsigned_is_not_reported_as_passed_and_ready(run) -> None:
    seen = run("pass", _UNSIGNED)
    first = seen.text.splitlines()[0]
    assert first.startswith("Local checks passed, but this artifact is not signed")
    assert "not ready to submit" in first
    assert "Nothing has been submitted." in first
    assert "it is ready for the day" not in seen.text
    assert "Nothing is wrong with your artifact" not in seen.text


def test_invalid_signature_is_not_ready_either(run) -> None:
    seen = run("pass", _INVALID)
    first = seen.text.splitlines()[0]
    assert "the signature is invalid" in first and "not ready to submit" in first
    assert "it is ready for the day" not in seen.text


def test_failed_checks_say_failed_whatever_the_signature(run) -> None:
    seen = run("fail", _VERIFIED)
    first = seen.text.splitlines()[0]
    assert first.startswith("Local checks failed.")
    assert first.endswith("Nothing has been submitted.")
    assert "Next step" not in seen.text and "ready for the day" not in seen.text


def test_the_headline_is_read_from_the_results_not_announced_twice(run) -> None:
    seen = run("pass", _UNSIGNED)
    assert seen.spoken == []


def test_close_has_no_access_key_and_no_open_button_for_an_unsigned_artifact(run) -> None:
    seen = run("pass", _UNSIGNED, live=True)
    assert seen.buttons == ["Close"]
    assert "Not ready to submit" in seen.text


def test_a_live_hub_offers_the_browser_only_when_ready(run) -> None:
    seen = run("pass", _VERIFIED, live=True)
    assert seen.buttons == ["&Open the Quillin Hub", "Close"]
    assert "QUILL does not send the file" in seen.text


def test_opening_the_hub_reports_success_as_a_handoff_not_a_submission(monkeypatch) -> None:
    import webbrowser

    spoken: list[str] = []
    monkeypatch.setattr(webbrowser, "open", lambda _url: True)
    assert hub._open_hub(spoken.append) is True
    assert spoken == [
        "Opened the Quillin Hub in your browser. Your submission is made there; "
        "nothing has been sent from QUILL."
    ]


@pytest.mark.parametrize("outcome", [False, OSError("no browser")])
def test_a_browser_that_did_not_open_is_reported_as_that(monkeypatch, outcome) -> None:
    import webbrowser

    def fake_open(_url: str) -> bool:
        if isinstance(outcome, Exception):
            raise outcome
        return outcome

    spoken: list[str] = []
    monkeypatch.setattr(webbrowser, "open", fake_open)
    assert hub._open_hub(spoken.append) is False
    assert len(spoken) == 1
    assert spoken[0].startswith("Could not open your browser. Nothing has been submitted.")
    assert hub.QUILLIN_HUB_SUBMIT_URL in spoken[0]
