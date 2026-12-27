"""``scripts/quillville_offer.py`` and the "QuillVille: offer an app" workflow.

The script edits only the roster (``quill/core/quillville/offered.json``) and
says, from the signs the catalogue builder just wrote, whether the app will be
lit or which signs it still lacks. The workflow runs it, rebuilds the
catalogue and opens a pull request; it reads no signing key and touches no
app's update feed.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

import pytest
import yaml

from quill.core.quillville.roster import ROSTER_PATH, offerable_keys

ROOT = Path(__file__).resolve().parents[3]
WORKFLOW = ROOT / ".github" / "workflows" / "quillville-offer.yml"


def _load_offer():
    name = "quill_quillville_offer_script"
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / "quillville_offer.py")
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


qo = _load_offer()


@pytest.fixture
def roster_file(tmp_path: Path) -> Path:
    path = tmp_path / "offered.json"
    # The exercise starts with a known absent Radio and a known present Weather,
    # regardless of the owner's real (independently validated) current offers.
    about = json.loads(ROSTER_PATH.read_text(encoding="utf-8"))["_about"]
    path.write_text(
        json.dumps({"_about": about, "offered": ["perspectivemeetings", "weather"]}, indent=2)
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    return path


def _keys(path: Path) -> list[str]:
    return json.loads(path.read_text(encoding="utf-8"))["offered"]


# -- the edit ----------------------------------------------------------------------


def test_offer_adds_the_key_in_order(roster_file: Path) -> None:
    before = _keys(roster_file)
    message = qo.edit("radio", "offer", path=roster_file)
    after = _keys(roster_file)
    assert after == sorted({*before, "radio"})
    assert message.startswith("Wrote offered.json")
    assert b"\r\n" not in roster_file.read_bytes()
    raw = json.loads(roster_file.read_text(encoding="utf-8"))
    assert raw["_about"] == json.loads(ROSTER_PATH.read_text(encoding="utf-8"))["_about"]


def test_withdraw_removes_only_that_key(roster_file: Path) -> None:
    before = _keys(roster_file)
    qo.edit("weather", "withdraw", path=roster_file)
    assert _keys(roster_file) == [k for k in before if k != "weather"]


def test_dry_run_writes_nothing(roster_file: Path) -> None:
    original = roster_file.read_bytes()
    message = qo.edit("radio", "offer", path=roster_file, dry_run=True)
    assert message.startswith("Would write offered.json:")
    assert "radio" in message
    assert roster_file.read_bytes() == original


def test_offering_an_offered_app_changes_nothing(roster_file: Path) -> None:
    original = roster_file.read_bytes()
    assert "already offered" in qo.edit("weather", "offer", path=roster_file)
    assert "already not offered" in qo.edit("radio", "withdraw", path=roster_file)
    assert roster_file.read_bytes() == original


@pytest.mark.parametrize("app", ["no-such-app", "quillville", ""])
def test_an_unknown_app_is_refused(roster_file: Path, app: str) -> None:
    original = roster_file.read_bytes()
    with pytest.raises(qo.OfferError, match="not an app QuillVille lists"):
        qo.edit(app, "offer", path=roster_file)
    assert roster_file.read_bytes() == original


def test_a_bad_action_is_refused() -> None:
    with pytest.raises(qo.OfferError, match="offer or withdraw"):
        qo.apply(["weather"], "radio", "publish")


def test_the_cli_dry_run_and_refusal(roster_file: Path, capsys: pytest.CaptureFixture[str]) -> None:
    original = roster_file.read_bytes()
    assert qo.main(["edit", "radio", "--roster", str(roster_file), "--dry-run"]) == 0
    assert "Would write" in capsys.readouterr().out
    assert qo.main(["edit", "nope", "--roster", str(roster_file)]) == 2
    assert "not an app QuillVille lists" in capsys.readouterr().err
    assert roster_file.read_bytes() == original


# -- the pull request ------------------------------------------------------------


def test_the_title_names_the_app() -> None:
    assert qo.title("radio", "offer") == "QuillVille: offer Quill Radio"
    assert qo.title("weather", "withdraw") == "QuillVille: withdraw Quill Weather"


def test_a_lit_app_says_so() -> None:
    body = qo.report("weather", "offer", {"weather": {"lit": True, "missing_signs": []}})
    assert "Quill Weather will be lit" in body
    assert "release-feed-signing" in body


def test_a_dark_app_lists_each_missing_sign() -> None:
    signs: dict[str, dict[str, Any]] = {
        "cast": {"lit": False, "missing_signs": ["a screen-reader sign-off for 2.0.0"]}
    }
    body = qo.report("cast", "offer", signs, reason="Tested it", run_url="https://x/run/1")
    assert "will stay dark" in body
    assert "- a screen-reader sign-off for 2.0.0" in body
    assert "Reason: Tested it" in body
    assert "https://x/run/1" in body


def test_a_held_wave_is_explained() -> None:
    signs = {"quillpress": {"lit": False, "missing_signs": ["held by its owner"]}}
    assert 'wave in quill/core/release_catalog.py is still "held"' in qo.report(
        "quillpress", "offer", signs
    )


def test_withdraw_says_the_feed_is_untouched() -> None:
    body = qo.report("weather", "withdraw", {"weather": {"lit": False}})
    assert 'say "held by its owner"' in body
    assert "update feed" in body and "untouched" in body


def test_the_cli_report_writes_title_and_body(tmp_path: Path) -> None:
    signs = tmp_path / "signs.json"
    signs.write_text(json.dumps({"apps": {"radio": {"lit": True}}}), encoding="utf-8")
    title, body = tmp_path / "title.txt", tmp_path / "body.md"
    code = qo.main([
        "report",
        "radio",
        "--signs",
        str(signs),
        "--title-file",
        str(title),
        "--body-file",
        str(body),
    ])
    assert code == 0
    assert title.read_text(encoding="utf-8").strip() == "QuillVille: offer Quill Radio"
    assert "Quill Radio will be lit" in body.read_text(encoding="utf-8")


# -- the workflow ----------------------------------------------------------------


def _workflow() -> dict[Any, Any]:
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))


def _inputs() -> dict[str, Any]:
    workflow = _workflow()
    return workflow.get("on", workflow.get(True))["workflow_dispatch"]["inputs"]


def test_the_app_choices_are_the_offerable_keys() -> None:
    assert _inputs()["app"]["options"] == sorted(offerable_keys())


def test_the_inputs() -> None:
    inputs = _inputs()
    assert inputs["action"]["options"] == ["offer", "withdraw"]
    assert inputs["reason"]["type"] == "string"


def test_permissions_are_contents_and_pull_requests_write_only() -> None:
    workflow = _workflow()
    assert workflow["permissions"] == {"contents": "write", "pull-requests": "write"}
    assert all("permissions" not in job for job in workflow["jobs"].values())


def test_it_reads_no_signing_key_and_touches_no_feed() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "QUILL_FEED_SIGNING_KEY" not in text
    assert "environment:" not in text
    assert "updates/v2" not in text
    assert "publish_release" not in text and "feed_tool" not in text


def test_inputs_reach_the_shell_only_through_the_environment() -> None:
    for job in _workflow()["jobs"].values():
        for step in job["steps"]:
            assert "inputs." not in step.get("run", ""), step.get("name")


def test_it_opens_a_pull_request_and_does_not_merge_it() -> None:
    text = WORKFLOW.read_text(encoding="utf-8")
    assert "gh pr create" in text
    assert "gh pr merge" not in text


def test_actions_are_pinned_like_the_other_workflows() -> None:
    for job in _workflow()["jobs"].values():
        uses = [step["uses"] for step in job["steps"] if "uses" in step]
        assert uses == ["actions/checkout@v7", "actions/setup-python@v7"]
