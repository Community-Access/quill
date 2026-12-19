"""Small, offline catalogue of official actions. Pins resolved from v7 on 2026-12-19."""

from quill.core.github.workflow_authoring import WorkflowDraft, new_workflow

STARTERS = ("Basic checkout", "Python version check", "Node version check")
ACTIONS = {
    "actions/checkout": (
        "3d3c42e5aac5ba805825da76410c181273ba90b1",
        "fetch-depth",
        "History depth",
        "1",
    ),
    "actions/setup-python": (
        "6d4fd22b20465ccc0f7354476588e8df7c9ca0e0",
        "python-version",
        "Python version",
        "3.13",
    ),
    "actions/setup-node": (
        "8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce",
        "node-version",
        "Node version",
        "24",
    ),
}


def starter(name: str, index: int) -> WorkflowDraft:
    draft = new_workflow(name)
    steps = draft.data["jobs"]["build"]["steps"]
    steps[0]["uses"] = "actions/checkout@" + ACTIONS["actions/checkout"][0]
    if index:
        action = list(ACTIONS)[index]
        revision, key, label, value = ACTIONS[action]
        steps[1:] = [
            {"uses": action + "@" + revision, "with": {key: value}},
            {"name": label, "run": "python --version" if index == 1 else "node --version"},
        ]
    return draft
