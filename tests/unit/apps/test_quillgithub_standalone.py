from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def test_quillgithub_sources_shared_github_and_ai() -> None:
    source = (ROOT / "quill/apps/quillgithub.py").read_text(encoding="utf-8")
    assert "open_github_workbench" in source
    assert "GitHubAccountsFlow" in source
    assert "GitHubConsentDialog" in source
    assert "HostedAiMixin" in source
    assert "CommandPaletteDialog" in source


def test_quillgithub_profile_is_declared() -> None:
    import json

    profile = json.loads(
        (ROOT / "standalone/runtime/app-profiles.json").read_text(encoding="utf-8")
    )
    app = profile["apps"]["quillgithub"]
    assert app["entry"] == "quill/apps/quillgithub.py"
    assert app["standalone"] == "standalone/quillgithub"
