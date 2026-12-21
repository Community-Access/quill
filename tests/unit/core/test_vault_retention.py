"""Vault version history and embed expansion are bounded (#4713 Row 30)."""

from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from quill.core import restore_points as rp
from quill.core.retention_limits import (
    MAX_EMBED_DEPTH,
    MAX_EMBED_EXPANSIONS,
    MAX_VAULT_NOTE_VERSIONS,
    VERSION_TRIM_NOTICE,
)
from quill.core.vault.render import expand_embeds
from quill.core.vault.resolve import build_resolver
from quill.core.vault.vault import scan_vault
from quill.ui.main_frame_restore_points import RestorePointsMixin


@pytest.fixture(autouse=True)
def _isolated_store(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path / "data"))


class _Host(RestorePointsMixin):
    def __init__(self, vault_root: Path | None) -> None:
        self.settings = SimpleNamespace(restore_points_enabled=True, restore_points_max_mb=200)
        self._root = vault_root

    def _vault_root_path(self) -> Path | None:
        return self._root


def _save(host: Any, note: Path, text: str) -> None:
    note.write_text(text, encoding="utf-8")
    host._record_save_restore_point(SimpleNamespace(path=note, text=text))


def test_limits_are_the_decided_numbers() -> None:
    assert MAX_VAULT_NOTE_VERSIONS == 50


def test_sixty_saves_of_a_vault_note_keep_fifty(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    vault.mkdir()
    note = vault / "n.md"
    host = _Host(vault)
    for n in range(60):
        _save(host, note, f"version {n}")
    points = rp.list_restore_points(note)
    assert len(points) == MAX_VAULT_NOTE_VERSIONS
    texts = [rp.read_restore_point(note, p.content_hash) for p in points]
    assert texts[0] == "version 59"  # current content kept, newest first
    assert texts[-1] == "version 10"  # oldest dropped first
    assert "version 9" not in texts


def test_a_document_outside_the_vault_is_not_count_capped(tmp_path: Path) -> None:
    vault = tmp_path / "vault"
    vault.mkdir()
    elsewhere = tmp_path / "elsewhere.md"
    host = _Host(vault)
    for n in range(60):
        _save(host, elsewhere, f"version {n}")
    assert len(rp.list_restore_points(elsewhere)) == 60


def test_prune_cap_keeps_current_content_even_when_it_repeats_an_old_hash(tmp_path: Path) -> None:
    note = tmp_path / "n.md"
    note.write_text("x", encoding="utf-8")
    rp.record_restore_point(note, "A")
    for n in range(5):
        rp.record_restore_point(note, f"mid {n}")
    rp.record_restore_point(note, "A")  # back to the oldest text: same blob
    rp.prune_restore_points(note, max_versions=3)
    points = rp.list_restore_points(note)
    assert len(points) == 3
    assert rp.read_restore_point(note, points[0].content_hash) == "A"


def test_trim_notice_names_the_limit() -> None:
    assert "50" in VERSION_TRIM_NOTICE and "current text is always kept" in VERSION_TRIM_NOTICE


def _chain_vault(root: Path, length: int) -> Any:
    for n in range(length):
        body = f"# N{n}\n\n![[N{n + 1}]]\n" if n < length - 1 else f"# N{n}\n\nleaf\n"
        (root / f"n{n}.md").write_text(body, encoding="utf-8")
    return scan_vault(root)


def test_deep_embed_chains_stop_at_the_depth_limit(tmp_path: Path) -> None:
    vault = _chain_vault(tmp_path, MAX_EMBED_DEPTH + 5)
    out = expand_embeds(vault.texts["n0.md"], vault, build_resolver(vault), "n0.md")
    assert "embed not expanded" in out
    assert f"nested more than {MAX_EMBED_DEPTH} notes deep" in out
    assert "leaf" not in out


def test_a_short_chain_still_expands_fully(tmp_path: Path) -> None:
    vault = _chain_vault(tmp_path, 4)
    out = expand_embeds(vault.texts["n0.md"], vault, build_resolver(vault), "n0.md")
    assert "leaf" in out and "embed not expanded" not in out


def test_exponential_fan_out_is_cut_off_with_a_message(tmp_path: Path) -> None:
    # Every note embeds the next twice: 2**7 leaves without a bound.
    for n in range(7):
        (tmp_path / f"f{n}.md").write_text(f"# F{n}\n\n![[F{n + 1}]]\n\n![[F{n + 1}]]\n")
    (tmp_path / "f7.md").write_text("# F7\n\nleaf\n")
    (tmp_path / "wide.md").write_text(
        "# Wide\n\n" + "\n".join("![[F7]]" for _ in range(MAX_EMBED_EXPANSIONS + 50))
    )
    vault = scan_vault(tmp_path)
    out = expand_embeds(vault.texts["wide.md"], vault, build_resolver(vault), "wide.md")
    assert out.count("<!-- embedded from") <= MAX_EMBED_EXPANSIONS
    assert f"may expand at most {MAX_EMBED_EXPANSIONS} embeds" in out
