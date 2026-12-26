"""Real fan-out sink, old history/cache and diagnostic protection boundaries."""

from types import SimpleNamespace

from quill.core.ai.agent_presenting import Presenting
from quill.core.announce import Announcement, AnnouncementService, Channel, Severity, SinkStatus
from quill.core.spoken_echo import spoken_echo_text
from quill.core.verbosity.engine import VerbosityEngine
from quill.core.verbosity.history import AnnouncementHistory
from quill.ui.announce_commands import AnnounceCommandsMixin


class Sink:
    def __init__(self, channel, *, fail=False):
        self.channel = channel
        self.fail = fail
        self.received = []

    def deliver(self, value):
        if self.fail:
            raise RuntimeError("unrecognized old secret fragment")
        self.received.append(value)

    def probe(self):
        return SinkStatus(self.channel, True, backend="private raw", detail="old fragment")

    def last_message(self):
        return "unrecognized old secret fragment"


def test_real_fanout_masks_every_sink_and_context_and_cached_diagnostics():
    sinks = [Sink(channel) for channel in Channel]
    service = AnnouncementService(sinks + [Sink(Channel.BRAILLE, fail=True)])
    raw = Announcement(
        text="password='short secret remainder'",
        braille_text="secret remainder",
        severity=Severity.ERROR,
        sound_event="task_failed",
        context={"token": "raw private context"},
    )
    service.set_presentation_protection(Presenting(True))
    report = service.announce(raw)
    assert report.spoke and report.brailled
    for sink in sinks:
        assert sink.received
        value = sink.received[0]
        assert "short secret" not in repr(value) and "remainder" not in repr(value)
        assert value.text == "a key, hidden" and value.context == {}
    assert "old secret fragment" not in repr(report.failed)
    assert "old fragment" not in repr(service.diagnostics()) and "private raw" not in repr(
        service.diagnostics()
    )
    assert raw.context == {"token": "raw private context"}
    service.set_presentation_protection(None)
    assert "old fragment" in repr(service.diagnostics())


def test_faulty_projection_does_not_reach_any_raw_sink():
    speech = Sink(Channel.SPEECH)
    service = AnnouncementService([speech])

    def failed(_value):
        raise RuntimeError("bad projection")

    service.set_presentation_protection(SimpleNamespace(announcement=failed))
    report = service.announce(Announcement("raw secret"))
    assert not report.spoke and not speech.received
    critical = service.announce(Announcement("raw secret", severity=Severity.ERROR))
    assert critical.spoke and "raw secret" not in speech.received[0].text
    assert "protection failed" in speech.received[0].text


def test_older_history_and_echo_reads_hide_unrecognizable_fragments_and_restore():
    history = AnnouncementHistory(redact_text=False)
    entry = history.record_announcement(
        VerbosityEngine().speak("doc.save", {"name": "private-fragment.md"}),
        token_values={"name": "private-fragment.md"},
    )
    history.set_presenting(True)
    assert "private-fragment" not in repr(history.last())
    assert "private-fragment" not in history.all()[0].trace.to_text()
    assert not history.last().token_values
    assert not history.filter(verb_id=entry.verb_id)
    history.set_presenting(False)
    assert history.last() == entry
    settings = SimpleNamespace(announcement_history_enabled=True)
    text = spoken_echo_text(["private-fragment"], settings, presenting=True)
    assert "private-fragment" not in text
    assert "private-fragment" in spoken_echo_text(["private-fragment"], settings)
    service = AnnouncementService([Sink(Channel.VISUAL)])
    shell = SimpleNamespace(
        _announce_service=lambda: service, _spoken_echo_history=["private-fragment"]
    )
    service.set_presentation_protection(Presenting(True))
    assert "private-fragment" not in AnnounceCommandsMixin._last_announcement_text(shell)
    assert "old secret fragment" not in AnnounceCommandsMixin.last_announcement(shell)
    service.set_presentation_protection(None)
    assert AnnounceCommandsMixin._last_announcement_text(shell) == "private-fragment"
