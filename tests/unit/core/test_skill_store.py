"""Tests for the persistent skill store (AI Library, Phase 2)."""

from __future__ import annotations

from pathlib import Path

import pytest

from quill.core.skill_pack import SQP_SCHEMA, SkillValidationError
from quill.core.skill_store import (
    InstalledSkill,
    SkillConflictError,
    SkillStore,
    slugify_skill_name,
)


def _skill_source(name: str = "My Skill", description: str = "A test skill.") -> str:
    return (
        "---\n"
        f"schema: {SQP_SCHEMA}\n"
        f"name: {name}\n"
        f"description: {description}\n"
        "author: Tester\n"
        "version: 2.1.0\n"
        "---\n"
        "\n"
        "# Step 1: Do something\n"
        "\n"
        "Write one sentence about {selection}.\n"
    )


def _store(tmp_path: Path) -> SkillStore:
    return SkillStore(tmp_path / "skills")


def test_slugify_is_stable_and_safe() -> None:
    assert slugify_skill_name("My Skill!") == "my-skill"
    assert slugify_skill_name("  Hello   World  ") == "hello-world"
    assert slugify_skill_name("***") == "skill"


def test_empty_store_lists_nothing(tmp_path: Path) -> None:
    assert _store(tmp_path).all() == []


def test_add_source_installs_and_lists(tmp_path: Path) -> None:
    store = _store(tmp_path)
    skill = store.add_source(_skill_source())

    assert isinstance(skill, InstalledSkill)
    assert skill.id == "my-skill"
    assert skill.name == "My Skill"
    assert skill.description == "A test skill."
    assert skill.author == "Tester"
    assert skill.version == "2.1.0"
    assert skill.enabled is True

    listed = store.all()
    assert [s.id for s in listed] == ["my-skill"]


def test_reimporting_same_name_replaces_not_duplicates(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add_source(_skill_source(description="v1"))
    store.add_source(_skill_source(description="v2"), replace=True)

    listed = store.all()
    assert len(listed) == 1
    assert listed[0].description == "v2"


def test_invalid_source_raises_and_installs_nothing(tmp_path: Path) -> None:
    store = _store(tmp_path)
    with pytest.raises(SkillValidationError):
        store.add_source("---\nschema: quill.skill/99\nname: Bad\n---\n\nNo steps.\n")
    assert store.all() == []


def test_source_is_preserved_verbatim(tmp_path: Path) -> None:
    store = _store(tmp_path)
    source = _skill_source()
    store.add_source(source)
    assert store.get_source("my-skill") == source


def test_enable_disable_persists(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add_source(_skill_source())
    store.disable("my-skill")

    # A fresh store instance reads the persisted enabled-state.
    reopened = _store(tmp_path)
    skill = reopened.find_by_id("my-skill")
    assert skill is not None
    assert skill.enabled is False

    reopened.enable("my-skill")
    assert _store(tmp_path).find_by_id("my-skill").enabled is True


def test_remove_deletes_skill_and_state(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add_source(_skill_source())
    store.disable("my-skill")
    store.remove("my-skill")

    assert store.all() == []
    assert store.find_by_id("my-skill") is None
    with pytest.raises(KeyError):
        store.remove("my-skill")


def test_import_and_export_round_trip(tmp_path: Path) -> None:
    store = _store(tmp_path)
    src_path = tmp_path / "incoming.sqp"
    src_path.write_text(_skill_source(name="Round Trip"), encoding="utf-8")
    store.import_sqp(src_path)

    out_path = tmp_path / "out.sqp"
    store.export_sqp("round-trip", out_path)
    assert out_path.read_text(encoding="utf-8") == _skill_source(name="Round Trip")


def test_find_by_name(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add_source(_skill_source(name="Find Me"))
    found = store.find_by_name("Find Me")
    assert found is not None
    assert found.id == "find-me"


def test_unparseable_file_is_skipped_not_fatal(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add_source(_skill_source())
    # Drop a junk .sqp next to the good one; all() must not raise.
    (tmp_path / "skills" / "junk.sqp").write_text("not a skill", encoding="utf-8")
    listed = store.all()
    assert [s.id for s in listed] == ["my-skill"]


# -- #4699 D108: atomic save, explicit same-name conflict, invalid files named -- #


def test_a_different_skill_under_the_same_name_is_a_conflict_not_a_replace(
    tmp_path: Path,
) -> None:
    store = _store(tmp_path)
    store.add_source(_skill_source(name="My Skill", description="original"))
    with pytest.raises(SkillConflictError) as caught:
        store.add_source(_skill_source(name="my skill!", description="intruder"))
    assert caught.value.existing.description == "original"
    assert store.all()[0].description == "original"


def test_installing_the_same_source_again_is_harmless(tmp_path: Path) -> None:
    store = _store(tmp_path)
    first = store.add_source(_skill_source())
    assert store.add_source(_skill_source()) == first


def test_an_unreadable_existing_file_is_not_silently_overwritten(tmp_path: Path) -> None:
    store = _store(tmp_path)
    folder = tmp_path / "skills"
    folder.mkdir()
    (folder / "my-skill.sqp").write_bytes(b"not a skill at all")
    with pytest.raises(SkillConflictError):
        store.add_source(_skill_source())
    assert (folder / "my-skill.sqp").read_bytes() == b"not a skill at all"


def test_a_failed_save_leaves_the_previous_skill_intact(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    store = _store(tmp_path)
    store.add_source(_skill_source(description="v1"))
    real_replace = __import__("os").replace

    def failing_replace(src: object, dst: object) -> None:
        raise OSError("disk full")

    monkeypatch.setattr("os.replace", failing_replace)
    with pytest.raises(OSError):
        store.add_source(_skill_source(description="v2"), replace=True)
    monkeypatch.setattr("os.replace", real_replace)
    assert store.all()[0].description == "v1"
    assert sorted(p.name for p in (tmp_path / "skills").iterdir()) == ["my-skill.sqp"]


def test_invalid_files_are_named_while_valid_ones_still_list(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add_source(_skill_source(name="Good One"))
    folder = tmp_path / "skills"
    (folder / "broken.sqp").write_text("---\nname: x\n", encoding="utf-8")
    (folder / "binary.sqp").write_bytes(bytes([0xFF, 0xFE, 0x00, 0x81]))
    assert [s.name for s in store.all()] == ["Good One"]
    invalid = {entry.path.name: entry.reason for entry in store.invalid()}
    assert set(invalid) == {"broken.sqp", "binary.sqp"}
    assert all(invalid.values())


@pytest.mark.parametrize("hostile", ["../outside", "..", "a/b", "c:evil", "x" + chr(92) + "y"])
def test_an_id_that_is_a_path_names_nothing(tmp_path: Path, hostile: str) -> None:
    store = _store(tmp_path)
    (tmp_path / "outside.sqp").write_text(_skill_source(), encoding="utf-8")
    assert store.find_by_id(hostile) is None
    assert store.get_source(hostile) == ""
    with pytest.raises(KeyError):
        store.remove(hostile)
    with pytest.raises(KeyError):
        store.enable(hostile)
    assert (tmp_path / "outside.sqp").exists()


def test_a_conflict_is_replaced_only_when_the_user_says_yes(tmp_path: Path) -> None:
    store = _store(tmp_path)
    store.add_source(_skill_source(description="v1"))
    asked: list[str] = []
    with pytest.raises(SkillConflictError):
        store.add_source(
            _skill_source(description="v2"), confirm=lambda q: asked.append(q) or False
        )
    assert store.all()[0].description == "v1"
    assert asked and "My Skill" in asked[0] and "Replace it?" in asked[0]
    store.add_source(_skill_source(description="v2"), confirm=lambda _q: True)
    assert store.all()[0].description == "v2"


def test_the_library_names_unreadable_files(tmp_path: Path) -> None:
    store = _store(tmp_path)
    assert store.unreadable_summary() == ""
    store.add_source(_skill_source())
    (tmp_path / "skills" / "broken.sqp").write_text("nope", encoding="utf-8")
    assert "broken.sqp" in store.unreadable_summary()
