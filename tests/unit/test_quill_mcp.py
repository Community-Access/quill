"""Round-trip the actual MCP wire and check file and approval boundaries."""

import json
import os
import sys
from pathlib import Path

import pytest

pytest.importorskip("mcp")
import anyio
from mcp import ClientSession, StdioServerParameters, types
from mcp.client.stdio import stdio_client
from PIL import Image

from quill.core.ai.agent_tools import tool_names
from quill.core.ai.project import ProjectError
from quill.core.command_catalogue import agent_ok_ids
from quill.mcp_server.server import Session


@pytest.fixture
def session(tmp_path, quill_data_dir):
    root = tmp_path / "files"
    root.mkdir()
    return Session(root, tmp_path)


def isolated_env(tmp_path):
    """A child server writes its activity log to the test's data folder."""
    return {
        **{k: v for k, v in os.environ.items() if k.startswith(("SYSTEMROOT", "PYTHON"))},
        "QUILL_DEV_BUILD": "1",
        "QUILL_DATA_DIR": str(tmp_path / "data"),
    }


def test_registry(session):
    assert {"doc_" + name for name in tool_names()} <= session.catalog.keys()
    assert {
        "project_edit",
        "project_review",
        "project_delete",
        "project_point_to",
    } <= session.catalog.keys()
    assert "scan_import" in session.catalog
    assert "desktop_run" not in session.catalog
    assert "write_summarize" in session.prompts.items


def test_desktop_catalogue_without_opening_windows(tmp_path):
    pytest.importorskip("wx")
    s = Session(tmp_path, tmp_path, desktop_post=lambda fn: fn())
    assert {
        "player_go_to",
        "studio_contact_sheet",
        "studio_preview_still",
        "beacon_move",
        "transcribe_read_transcript",
        "podcasts_find_shows",
        "radio_list_favorites",
        "inkwell_choose_document",
        "converter_list_formats",
    } <= s.catalog.keys()
    assert set(s.desktop.desktop_commands()) == set(agent_ok_ids()) | set(agent_ok_ids("lite"))
    assert all(a.instance is None for a in s.desktop.apps.values())
    with pytest.raises(Exception, match="listed|desktop_commands"):
        s.desktop.desktop_run("unsafe.unknown")


@pytest.mark.parametrize("name", ["../outside.png", ".env", "/tmp/foreign.png"])
def test_workspace_boundary(session, name):
    with pytest.raises(ProjectError):
        session.scan.scan_import([name])
    with pytest.raises(ProjectError):
        session.editor.doc_save_as(name)


def test_symlink_escape(session, tmp_path):
    target = tmp_path / "outside.txt"
    target.write_text("private")
    try:
        (session.project.root / "link.txt").symlink_to(target)
    except OSError:
        pytest.skip("symlinks unavailable")
    with pytest.raises(ProjectError):
        session.editor.doc_open("link.txt")


def test_scan_round_trip(session):
    scan = session.scan
    root = session.project.root
    for name in ("one.png", "two.png"):
        Image.new("RGB", (64, 48), "white").save(root / name)
    scan.scan_import(["one.png", "two.png"], ocr=False)
    scan.scan_correct(1, "One", "")
    scan.scan_correct(2, "Two", "")
    with pytest.raises(ValueError):
        scan.scan_correct(1, "Oops", "wrong")
    scan.scan_arrange([2, 1])
    scan.scan_rotate(1, "right")
    scan.scan_export("saved.qscan")
    scan.scan_export("text.txt")
    assert (root / "text.txt").read_text() == "Two\n\f\nOne"
    with pytest.raises(FileExistsError):
        scan.scan_export("text.txt")
    scan.scan_clear()
    scan.scan_open_session("saved.qscan")
    assert scan.scan_text(1)["text"] == "Two"
    assert scan.scan_text(2, original=True)["text"] == ""
    scan.scan_to_editor()
    assert session.editor.get_document() == "Two\n\nOne"
    assert scan.scan_inspect(1)["quality"]["blank"]


def test_staged_changes_and_decline(session):
    session.review.confirm = lambda message: False
    session.execute("project_create", {"path": "new.md", "text": "example"})
    assert session.runner.changes.pending
    session.execute("project_review", {})
    assert not (session.project.root / "new.md").exists()
    with pytest.raises(ValueError, match="allow-commands"):
        session.execute("project_run", {"command": "whoami", "reason": "test"})


def test_stdio(tmp_path):
    params = StdioServerParameters(
        command=sys.executable,
        args=[
            str(Path(__file__).resolve().parents[2] / "scripts" / "quill_mcp.py"),
            "--root",
            str(tmp_path),
        ],
        env=isolated_env(tmp_path),
    )
    decisions = []

    async def approve(ctx, params):
        decisions.append(params.message)
        return types.ElicitResult(action="accept", content={"approve": True})

    async def run():
        async with (
            stdio_client(params) as io,
            ClientSession(*io, elicitation_callback=approve) as client,
        ):
            await client.initialize()
            assert any(t.name == "scan_status" for t in (await client.list_tools()).tools)
            prompt = await client.get_prompt("write_summarize", {"context": "a short example"})
            assert "a short example" in prompt.messages[0].content.text
            assert (await client.call_tool("scan_text", {"page": "bad"})).isError
            assert (await client.call_tool("doc_open", {"path": "../outside.txt"})).isError
            await client.call_tool("doc_new", {"text": "original"})
            change = await client.call_tool(
                "doc_apply_patch", {"original": "original", "proposed": "new"}
            )
            assert not change.isError and decisions
            assert (await client.call_tool("doc_read_document", {})).content[0].text == "new"
            saved = await client.call_tool("doc_save_as", {"path": "draft.md"})
            assert not saved.isError and (tmp_path / "draft.md").read_text() == "new"
            assert (await client.call_tool("doc_save_as", {"path": "draft.md"})).isError
            state = await client.call_tool("doc_statistics", {})
            assert json.loads(state.content[0].text)["words"] == 1

    anyio.run(run)
    # The activity log outlives the session, under the data folder's logs.
    log = tmp_path / "data" / "logs" / "mcp-activity.json"
    assert log.is_file() and json.loads(log.read_text(encoding="utf-8"))


def test_relay_offline_then_online(tmp_path):
    scripts = Path(__file__).resolve().parents[2] / "scripts"
    marker = tmp_path / "attempted"
    remote = tmp_path / "remote.py"
    remote.write_text(
        "import runpy, sys\nfrom pathlib import Path\n"
        f"marker = Path({str(marker)!r})\n"
        "if not marker.exists():\n    marker.touch()\n    sys.exit(1)\n"
        "sys.argv = sys.argv[1:]\nrunpy.run_path(sys.argv[0], run_name='__main__')\n",
        encoding="utf-8",
    )
    cache = tmp_path / "catalog.json"
    cache.write_text(
        json.dumps({
            "tools": {"tools": [{"name": "doc_new", "inputSchema": {"type": "object"}}]},
            "prompts": {"prompts": [{"name": "write_summarize"}]},
        }),
        encoding="utf-8",
    )
    params = StdioServerParameters(
        command=sys.executable,
        args=[
            str(scripts / "quill_ssh_mcp.py"),
            "--cache",
            str(cache),
            "--",
            sys.executable,
            str(remote),
            str(scripts / "quill_mcp.py"),
            "--root",
            str(tmp_path),
        ],
        env=isolated_env(tmp_path),
    )

    async def run():
        async with stdio_client(params) as streams, ClientSession(*streams) as client:
            await client.initialize()
            assert (await client.list_tools()).tools[0].name == "doc_new"
            assert (await client.list_prompts()).prompts[0].name == "write_summarize"
            assert not marker.exists()
            failed = await client.call_tool("doc_new", {})
            assert failed.isError and "Cannot reach Windows" in failed.content[0].text
            assert marker.exists() and (await client.list_tools()).tools
            assert not (await client.call_tool("doc_new", {"text": "online"})).isError

    anyio.run(run)


def test_large_pdf_selection(session):
    pdfium = pytest.importorskip("pypdfium2")
    source = session.project.root / "long.pdf"
    with pdfium.PdfDocument.new() as book:
        for i in range(501):
            book.new_page(120 if i == 500 else 72, 72).close()
        book.save(str(source))
    original = source.read_bytes()
    scan = session.scan
    for pages in ([], [0], [-1], [502], [1] * 501):
        with pytest.raises(ValueError):
            scan.scan_import(["long.pdf"], pages=pages)
    with pytest.raises(ValueError):
        scan.scan_import(["long.pdf", "long.pdf"], pages=[1])
    assert not scan.pages
    assert scan.scan_import(["long.pdf"], ocr=False, pages=[501, 1]) == {
        "pages": [1, 2],
        "source_pages": [501, 1],
    }
    with Image.open(scan.pages[0].image) as last, Image.open(scan.pages[1].image) as first:
        assert last.width > first.width
    assert source.read_bytes() == original
    with pytest.raises(ValueError):
        scan.scan_import(["long.pdf"], pages=[1] * 499)


def test_activity_log_is_kept_under_data_logs_and_redacted(session, quill_data_dir):
    from quill.mcp_server.server import activity_path

    assert activity_path() == quill_data_dir / "logs" / "mcp-activity.json"
    session.review.confirm = lambda message: True
    secret = "sk-" + "A" * 40
    session.execute("doc_new", {"text": "original"})
    session.execute("doc_apply_patch", {"original": "original", "proposed": "new", "label": secret})
    text = activity_path().read_text(encoding="utf-8")
    assert json.loads(text) and secret not in text


@pytest.mark.parametrize(
    ("environment", "argv"),
    [({"QUILL_SAFE_MODE": "1"}, []), ({}, ["--safe-mode"])],
)
def test_safe_mode_refuses_to_start(tmp_path, monkeypatch, capsys, environment, argv):
    from quill.mcp_server import __main__ as entry

    monkeypatch.delenv("QUILL_SAFE_MODE", raising=False)
    for key, value in environment.items():
        monkeypatch.setenv(key, value)
    started = []
    monkeypatch.setattr(entry, "Session", lambda *a, **k: started.append(a))
    root = tmp_path / "root"
    with pytest.raises(SystemExit) as stopped:
        entry.main([*argv, "--root", str(root)])
    assert stopped.value.code != 0 and not started and not root.exists()
    assert "Safe Mode" in capsys.readouterr().err


class Feeder:
    name, device, source = "Office feeder", "dev", "adf"


@pytest.mark.parametrize("kind", ["feeder", "flatbed"])
def test_scanner_capture_needs_approval(session, monkeypatch, kind):
    from quill.mcp_server import scan as scan_module

    asked, captured = [], []
    feeders = [Feeder()] if kind == "feeder" else []
    flatbeds = [] if kind == "feeder" else [("Desk flatbed", "dev", "adf")]
    monkeypatch.setattr(scan_module, "discover_feeders", lambda: feeders)
    monkeypatch.setattr(scan_module, "discover_flatbeds", lambda: flatbeds)
    monkeypatch.setattr(scan_module, "spool_feeder", lambda *a: captured.append(a))
    monkeypatch.setattr(scan_module, "start_flatbed", lambda *a: captured.append(a))

    def decline(message):
        asked.append(message)
        return False

    session.scan.confirm = decline
    with pytest.raises(ValueError, match="declined"):
        session.scan.scan_capture("dev", "adf")
    assert not captured and len(asked) == 1
    assert ("Office feeder" if kind == "feeder" else "Desk flatbed") in asked[0]
