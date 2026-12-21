from __future__ import annotations

from quill.core.yaml_structure import (
    add_yaml_child,
    add_yaml_sibling,
    delete_yaml_node,
    extract_yaml_nodes,
    rename_yaml_node,
)


def test_extract_yaml_nodes_tracks_hierarchy() -> None:
    text = "root:\n  child: value\n  items:\n    - first\n"
    nodes = extract_yaml_nodes(text)
    assert [node.label for node in nodes] == ["root"]
    assert [node.label for node in nodes[0].children] == ["child", "items"]
    assert [node.label for node in nodes[0].children[1].children] == ["first"]


def test_add_and_delete_yaml_nodes_preserve_indentation() -> None:
    text = "root:\n"
    updated = add_yaml_child(text, 0, "mapping", "child")
    assert updated == "root:\n  child:\n"
    updated = add_yaml_sibling(updated, 0, "mapping", "next")
    assert updated == "root:\n  child:\nnext:\n"
    updated = delete_yaml_node(updated, 0)
    assert updated == "next:\n"


def test_rename_yaml_node_updates_mapping_and_sequence_items() -> None:
    text = "root:\n  child: value\n  items:\n    - first\n"
    updated = rename_yaml_node(text, 1, "renamed child")
    assert '"renamed child": value' in updated
    updated = rename_yaml_node(updated, 3, "second")
    assert "- second" in updated


def test_indentless_sequence_remains_part_of_its_mapping():
    text = "items:\n- first\n- second\nafter: keep\n"
    assert delete_yaml_node(text, 0) == "after: keep\n"
    assert add_yaml_sibling(text, 0, "mapping", "extra") == text.replace("after:", "extra:\nafter:")
    assert add_yaml_child(text, 0, "sequence", "third") == text.replace("after:", "- third\nafter:")
    assert delete_yaml_node(text, 1) == "items:\n- second\nafter: keep\n"


def test_block_scalars_are_one_range_including_yaml_looking_lines():
    for indicator in ("|-", ">+", "|2", " >2-"):
        text = f"note: {indicator}\r\n  text\r\n  f: v\r\n  - fake\r\n  end\r\nnext: keep\r\n"
        nodes = extract_yaml_nodes(text)
        assert not nodes[0].children
        assert delete_yaml_node(text, 0) == "next: keep\r\n"
        assert add_yaml_sibling(text, 0, "mapping", "other") == text.replace(
            "next:", "other:\r\nnext:"
        )


def test_nested_sequence_scalar_does_not_swallow_an_adjacent_mapping():
    text = "root:\n  lines:\n  - |\n    body\n  - more\n  keep: value\n"
    assert delete_yaml_node(text, 2) == "root:\n  lines:\n  - more\n  keep: value\n"
    assert delete_yaml_node(text, 1) == "root:\n  keep: value\n"


def test_scalar_at_eof_and_document_boundaries():
    source = "label: |\n  text\n  literal: value"
    assert delete_yaml_node(source, 0) == ""
    assert add_yaml_sibling(source, 0, "mapping", "tail").splitlines() == [
        *source.splitlines(),
        "tail:",
    ]
    assert delete_yaml_node("a:\n---\n- one\n", 0) == "---\n- one\n"
