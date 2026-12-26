from quill.core.ai.agent_terminal_commands import (
    PromptHistory,
    SlashCommand,
    complete_slash,
    parse_slash,
)


def test_known_intent_and_literal_unknown():
    steer = parse_slash("/steer Preserve my draft  exactly")
    assert steer is not None
    assert steer.command == SlashCommand.STEER
    assert steer.arguments == "Preserve my draft  exactly"
    for text in (" /stop", "//stop", "```\n/stop\n```", "/shell echo hello", "echo hello"):
        assert parse_slash(text) is None


def test_completion_only_known_commands():
    assert complete_slash("/st") == ("/stop", "/steer", "/status")
    assert complete_slash("/stop now") == ()
    assert complete_slash("/nope") == ()
    assert complete_slash("/st", {SlashCommand.STOP, SlashCommand.STATUS}) == ("/stop", "/status")


def test_malformed_known_remains_local_refusal():
    for text in ("/stop extra", "/status\nextra", "/steer", "/undo 0", "/undo -1"):
        intent = parse_slash(text)
        assert intent is not None and intent.error
    assert parse_slash("/unknown\nmore") is None
    assert parse_slash("/steer\tContinue").arguments == "Continue"
    assert parse_slash("/undo 7").arguments == "7"


def test_history_preserves_unsent_draft_and_literal_search():
    history = PromptHistory(limit=2)
    history.remember("old")
    history.remember("literal  spaces")
    history.remember("/unknown")
    assert history.previous("unsent\n draft") == "/unknown"
    assert history.previous("/unknown") == "literal  spaces"
    assert history.previous("literal  spaces") == "literal  spaces"
    assert history.next("literal  spaces") == "/unknown"
    assert history.next("/unknown") == "unsent\n draft"
    assert history.search("  ") == ("literal  spaces",)
    assert history.search("old") == ()


def test_navigation_empty_and_user_edit_reset():
    history = PromptHistory()
    assert history.previous("draft") == "draft"
    history.remember("one")
    history.remember("one")
    assert history.search("one") == ("one",)
    assert history.previous("draft") == "one"
    history.reset_navigation()
    assert history.next("edited") == "edited"
    assert history.previous("edited") == "one"
    assert history.next("one") == "edited"
