from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]


def test_quillpress_sources_shared_wordpress_and_forms() -> None:
    source = (ROOT / "quill/apps/quillpress.py").read_text(encoding="utf-8")
    assert "open_workbench" in source
    assert "WordPressCommands" in source
    assert "FormsCommands" in source
    assert "HostedAiMixin" in source
    assert "CommandPaletteDialog" in source


def test_quillpress_profile_is_declared() -> None:
    import json

    profile = json.loads(
        (ROOT / "standalone/runtime/app-profiles.json").read_text(encoding="utf-8")
    )
    app = profile["apps"]["quillpress"]
    assert app["entry"] == "quill/apps/quillpress.py"
    assert app["standalone"] == "standalone/quillpress"
