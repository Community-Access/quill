"""QUILL Lite reaches every Workbench feature, not only the nine menu doors (GX13).

The menu rows are tested one by one in ``test_lite_github_workbench``. A feature
Lite has the shared window for but no door to is invisible, so this walks the
whole node tree: each node is handed to the one shared Workbench, with Lite's own
provider and guide, and nothing is renamed or dropped on the way.
"""

from __future__ import annotations

import pytest

from quill.core.github.workbench_tree import GITHUB_TREE
from tests.unit.apps.test_lite_github_workbench import _Host, opened  # noqa: F401

_NODES = sorted({spec.key for _template, spec in GITHUB_TREE.all_nodes()})

#: One node for each triaged feature row, named so a rename shows up here.
_FEATURES = {
    "GX02 attention queue": "attention",
    "GX02 notifications": "notifications",
    "GX06 projects": "projects",
    "GX09d merge queue": "merge_queue",
    "GX11 security overview": "security",
    "GX12 discussions": "discussions",
    "GX12 wiki": "wiki",
    "GX13 account": "my_profile",
    "GX16 across issues": "across_issues",
    "GX16 across alerts": "across_alerts",
    "CO codeowners across": "across_by_codeowners",
    "RS rulesets": "repo_rulesets",
    "RS organization rulesets": "org_rulesets",
    "Y16 star lists": "star_lists",
    "Y16 sponsorships": "sponsorships",
}


def test_every_feature_row_names_a_node_that_exists() -> None:
    assert {key for key in _FEATURES.values() if key not in _NODES} == set()


@pytest.mark.parametrize("node", _NODES)
def test_lite_opens_every_node_in_the_shared_workbench(opened, node: str) -> None:  # noqa: F811
    host = _Host()

    host.open_github_items(node=node)

    assert opened[0] == ("provider", "secret")
    kind, token, kwargs = opened[1]
    assert (kind, token) == ("workbench", "secret")
    assert kwargs["node"] == node
    assert kwargs["repository"] == "owner/repo"
    assert kwargs["guide_product"] == "quilllite"
    assert host.said == []  # the window's title says where it is (GATE-13)
