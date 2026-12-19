"""Use My Own OpenAI Key: the model list, its estimates, and what OK saves."""

from __future__ import annotations

import pytest

from tests.wx_session import patch_call_after, shared_wx_app

wx = pytest.importorskip("wx")


@pytest.fixture(scope="module")
def wx_app():
    app = shared_wx_app()
    yield app


class _Settings:
    ai_own_key_model = ""


@pytest.fixture
def dialog_module(monkeypatch):
    import quill.ui.hosted_ai_own_key as module
    import quill.ui.update_download as download

    def run_now(name, work, *, on_success, on_failure):
        on_success(name, work())

    monkeypatch.setattr(download, "thread_submit", run_now)
    patch_call_after(monkeypatch, lambda fn, *args: fn(*args))
    return module


def test_without_a_key_the_list_holds_one_model_with_its_estimate(
    wx_app, dialog_module, monkeypatch
):
    monkeypatch.setattr(dialog_module, "has_own_key", lambda *_a: False)
    dialog = dialog_module.OwnKeyDialog(None, _Settings())
    try:
        assert dialog.model.GetCount() == 1
        assert "(estimate)" in dialog.model.GetString(0)
        assert "not OpenAI's prices" in dialog.cost.GetValue()
    finally:
        dialog.Destroy()


def test_opening_with_a_saved_key_does_not_contact_the_provider(wx_app, dialog_module, monkeypatch):
    """Network discovery happens only after the person explicitly tests the key."""
    monkeypatch.setattr(dialog_module, "has_own_key", lambda *_a: True)
    listed = []
    monkeypatch.setattr(
        dialog_module,
        "list_models",
        lambda _key, *_a: (listed.append(True), (["luna-6", "gpt-6", "gpt-4o"], ""))[1],
    )
    from quill.core.ai.own_key import default_model

    dialog = dialog_module.OwnKeyDialog(None, _Settings())
    try:
        assert listed == []
        assert dialog.model.GetCount() == 1
        assert dialog._selected_model() == default_model("openai")
    finally:
        dialog.Destroy()


def test_a_saved_model_stays_selected_without_contacting_the_provider(
    wx_app, dialog_module, monkeypatch
):
    monkeypatch.setattr(dialog_module, "has_own_key", lambda *_a: True)
    listed = []
    monkeypatch.setattr(
        dialog_module,
        "list_models",
        lambda *_a, **_kw: (listed.append(True), (["luna-6", "gpt-6", "gpt-4o"], ""))[1],
    )
    settings = _Settings()
    settings.ai_own_key_model = "gpt-6"
    dialog = dialog_module.OwnKeyDialog(None, settings)
    try:
        assert dialog._selected_model() == "gpt-6"
        assert listed == []
    finally:
        dialog.Destroy()


def test_testing_the_key_lists_the_models_then_asks_the_chosen_one(
    wx_app, dialog_module, monkeypatch
):
    import quill.core.assistant_ai as assistant_ai

    monkeypatch.setattr(dialog_module, "has_own_key", lambda *_a: False)
    monkeypatch.setattr(dialog_module, "list_models", lambda _key, *_a: (["gpt-6", "gpt-4o"], ""))
    asked = []
    monkeypatch.setattr(
        assistant_ai,
        "test_chat",
        lambda connection, _key: (asked.append(connection.model), (True, ""))[1],
    )
    said = []
    dialog = dialog_module.OwnKeyDialog(None, _Settings(), said.append)
    try:
        dialog.key.SetValue("sk-typed")
        dialog._on_test(None)
        assert asked == ["gpt-6"]
        assert dialog.model.GetCount() == 2
        assert said[-1] == (
            "The key you typed works with OpenAI. 2 models are listed, and gpt-6 answered."
        )
    finally:
        dialog.Destroy()


@pytest.mark.parametrize(
    ("stored", "environment", "subject"),
    [
        ("sk-saved", "", "The saved key"),
        ("sk-saved", "sk-env", "The saved key"),  # the saved key outranks the environment
        ("", "sk-env", "The key set in the environment"),
    ],
)
def test_testing_the_key_names_the_key_it_tested(
    wx_app, dialog_module, monkeypatch, stored, environment, subject
):
    """#2525: Test the Key says whether it tested the saved key or the environment's."""
    import quill.core.assistant_ai as assistant_ai

    monkeypatch.setattr(assistant_ai, "_cs_load", lambda _target: stored or None)
    monkeypatch.setenv("OPENAI_API_KEY", environment)
    monkeypatch.setattr(dialog_module, "has_own_key", lambda *_a: True)
    tested: list[str] = []
    monkeypatch.setattr(
        dialog_module,
        "list_models",
        lambda key, *_a, **_k: (tested.append(key), (["gpt-6", "gpt-4o"], ""))[1],
    )
    monkeypatch.setattr(assistant_ai, "test_chat", lambda _connection, _key: (True, ""))
    said: list[str] = []
    dialog = dialog_module.OwnKeyDialog(None, _Settings(), said.append)
    try:
        dialog.key.SetValue("")
        dialog._on_test(None)
        assert tested == [stored or environment]
        assert said[-1] == f"{subject} works with OpenAI. 2 models are listed, and gpt-6 answered."
    finally:
        dialog.Destroy()


def test_testing_the_key_reads_no_control_on_the_worker(wx_app, monkeypatch):
    """#3817: work() runs on a worker thread and must not touch a wx control."""
    import quill.core.assistant_ai as assistant_ai
    import quill.ui.hosted_ai_own_key as module
    import quill.ui.update_download as download

    pending = []
    monkeypatch.setattr(
        download,
        "thread_submit",
        lambda name, work, *, on_success, on_failure: pending.append((name, work, on_success)),
    )
    patch_call_after(monkeypatch, lambda fn, *args: fn(*args))
    monkeypatch.setattr(module, "has_own_key", lambda *_a: False)
    monkeypatch.setattr(module, "list_models", lambda _key, *_a, **_k: (["gpt-6"], ""))
    monkeypatch.setattr(assistant_ai, "test_chat", lambda _connection, _key: (True, ""))
    dialog = module.OwnKeyDialog(None, _Settings(), lambda _text: None)
    try:
        dialog.key.SetValue("sk-typed")
        dialog._on_test(None)
        assert len(pending) == 1

        def no_controls_here(*_a: object) -> str:
            raise AssertionError("a wx control was read on the worker thread")

        monkeypatch.setattr(dialog, "_host", no_controls_here)
        monkeypatch.setattr(dialog, "_key_to_use", no_controls_here)
        name, work, on_success = pending[0]
        on_success(name, work())
    finally:
        dialog.Destroy()


# -- the AI Hub's providers, folded in (decision 20) --------------------------------


def test_ollama_on_this_computer_needs_no_key_and_has_an_address(
    wx_app, dialog_module, monkeypatch
):
    import quill.core.assistant_ai as assistant_ai

    monkeypatch.setattr(
        dialog_module, "has_own_key", lambda provider="openai": provider == "ollama"
    )
    listed = []
    monkeypatch.setattr(
        dialog_module,
        "list_models",
        lambda key, provider, **kw: (listed.append((key, provider, kw)), (["llava:7b"], ""))[1],
    )
    monkeypatch.setattr(assistant_ai, "test_chat", lambda connection, _key: (True, ""))
    settings = _Settings()
    settings.ai_own_key_provider = "ollama"
    said = []
    dialog = dialog_module.OwnKeyDialog(None, settings, said.append)
    try:
        assert dialog.provider.GetStringSelection() == "Ollama on this computer"
        assert dialog.about.GetValue().startswith("Runs on this computer. Nothing is sent.")
        assert not dialog.key.IsEnabled() and dialog.host.IsEnabled()
        assert not dialog.remove.IsEnabled()
        assert dialog.test.GetLabel() == "Test the Connectio&n"
        assert listed == []
        dialog.host.SetValue("http://127.0.0.1:11500")
        dialog._on_test(None)
        assert said[-1] == (
            "Ollama on this computer is running. 1 models are listed, and llava:7b answered."
        )
        assert listed[-1][2] == {"host": "http://127.0.0.1:11500"}
        hosts, advanced = [], []
        monkeypatch.setattr(dialog_module, "save_host", lambda p, h: hosts.append((p, h)))
        monkeypatch.setattr(
            dialog_module, "use_for_advanced_features", lambda p, m: advanced.append((p, m))
        )
        outcome = dialog.apply(settings)
        assert (
            outcome
            == "AI help uses Ollama on this computer. Runs on this computer. Nothing is sent."
        )
        assert hosts == [("ollama", "http://127.0.0.1:11500")]
        assert advanced == [("ollama", "llava:7b")]
        assert settings.ai_own_key_provider == "ollama"
    finally:
        dialog.Destroy()


def test_switching_to_a_keyed_hub_provider_turns_the_key_back_on(
    wx_app, dialog_module, monkeypatch
):
    monkeypatch.setattr(dialog_module, "has_own_key", lambda *_a: False)
    listed = []
    monkeypatch.setattr(dialog_module, "list_models", lambda *_a, **_kw: listed.append(True))
    dialog = dialog_module.OwnKeyDialog(None, _Settings())
    try:
        dialog.provider.SetStringSelection("Anthropic Claude")
        dialog._on_provider(None)
        assert dialog.key.IsEnabled() and not dialog.host.IsEnabled()
        assert dialog.key_label.GetLabel() == "Anthropic Claude API &key:"
        words = [w.strip(".,;:()") for w in dialog.about.GetValue().split()]
        assert words.count("console.anthropic.com") == 1  # a whole word, not a substring
        assert dialog.test.GetLabel() == "Test the Ke&y"
        assert listed == []
    finally:
        dialog.Destroy()


def test_a_key_the_store_refuses_is_reported_not_saved(wx_app, dialog_module, monkeypatch):
    """OK with a key the store could not keep says why, never "uses your own key" (#2427)."""
    import quill.core.assistant_ai as aai
    from quill.platform.windows.credential_store import CredentialStoreError

    def refuse(_name, _secret):
        raise CredentialStoreError("the key file could not be read right now (locked)")

    monkeypatch.setattr(aai, "_cs_save", refuse)
    monkeypatch.setattr(dialog_module, "has_own_key", lambda *_a: False)
    settings = _Settings()
    dialog = dialog_module.OwnKeyDialog(None, settings)
    try:
        dialog.key.SetValue("sk-typed")
        outcome = dialog.apply(settings)
    finally:
        dialog.Destroy()
    assert outcome == ("Your key was not saved: the key file could not be read right now (locked).")
    assert "sk-typed" not in outcome
