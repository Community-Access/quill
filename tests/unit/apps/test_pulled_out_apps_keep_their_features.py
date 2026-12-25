"""Quill GitHub and QuillPress keep what QUILL gave up (2026-12-25).

GitHub, WordPress and Forms are ``released=False``: a public build of QUILL
does not offer them. The two apps that *are* those features grant them to
themselves, the way Quill Radio grants itself ``core.radio``. Without the grant
their Command Palettes would list nothing in a public build -- and Quill
GitHub's listed nothing in any build, because it registered its commands under
``core.github``, which was never a feature.

Each app is built here as the public gets it, under **Casual Writer**: the
profile that turns GitHub and remote files off in QUILL. The apps read the same
``features.json``, so a grant that only got past the release gate would still
leave Quill GitHub empty for that writer.
"""

from __future__ import annotations

import json

import pytest

wx = pytest.importorskip("wx")

#: Real app frames: system-wide hotkeys and the screen-reader bridges.
pytestmark = pytest.mark.machine_global


@pytest.fixture
def public_writer(tmp_path, monkeypatch: pytest.MonkeyPatch):
    from quill.core.features import PROFILE_WRITER

    (tmp_path / "features.json").write_text(
        json.dumps({"active_profile_id": PROFILE_WRITER}), encoding="utf-8"
    )
    monkeypatch.setenv("QUILL_DATA_DIR", str(tmp_path))
    monkeypatch.delenv("QUILL_DEV_BUILD", raising=False)
    return PROFILE_WRITER


def _close(frame) -> None:
    from quill.ui.dialog_contract import set_transition_announcement_policy

    frame.frame.Destroy()
    set_transition_announcement_policy(None)


def test_quill_itself_has_none_of_them_in_this_build(public_writer) -> None:
    from quill.core.features import FeatureManager

    editor = FeatureManager.load()
    assert editor.active_profile_id == public_writer
    for feature_id in ("core.github_remote", "core.wordpress", "core.forms", "core.forms_payments"):
        assert editor.is_enabled(feature_id) is False, feature_id
        assert editor.is_withheld(feature_id) is True, feature_id


def test_quill_github_shows_every_command_it_has(wx_session_app, public_writer) -> None:
    from quill.apps.quillgithub import PRODUCT_FEATURES, QuillGitHubFrame

    app = QuillGitHubFrame()
    try:
        assert app.features.active_profile_id == public_writer
        for feature_id in PRODUCT_FEATURES:
            assert app.features.is_enabled(feature_id) is True, feature_id
        registered = {c.id for c in app.commands.list()}
        listed = {c.id for c in app.commands.list(app.features)}
        github = {c for c in registered if c.startswith("github.")}
        assert github >= {
            "github.workbench",
            "github.open_url",
            "github.accounts",
            "github.save_as",
            "github.palette",
        }
        assert github <= listed, sorted(github - listed)
        assert all(app.commands.get(c).feature_id == "core.github_remote" for c in github)
    finally:
        _close(app)


def test_quillpress_shows_every_command_it_has(wx_session_app, public_writer) -> None:
    from quill.apps.quillpress import PRODUCT_FEATURES, QuillPressFrame

    app = QuillPressFrame()
    try:
        for feature_id in PRODUCT_FEATURES:
            assert app.features.is_enabled(feature_id) is True, feature_id
        registered = {c.id for c in app.commands.list()}
        listed = {c.id for c in app.commands.list(app.features)}
        assert registered == listed, sorted(registered - listed)
        assert {"wordpress.workbench", "wordpress.publish", "forms.new", "forms.check"} <= listed
        assert len([c for c in listed if c.startswith(("wordpress.", "forms.", "press."))]) >= 16
    finally:
        _close(app)


def test_the_grant_is_this_process_only_and_outranks_the_profile(public_writer) -> None:
    from quill.apps.quillgithub import PRODUCT_FEATURES
    from quill.core.features import FEATURE_STATE_ON, FeatureManager

    granted = FeatureManager.load()
    granted.grant_product_features(PRODUCT_FEATURES)
    assert granted.state_for("core.remote") == FEATURE_STATE_ON  # off in Casual Writer
    assert granted.is_visible("core.github_remote") is True
    granted.save()
    # Nothing of the grant reaches the file QUILL reads.
    again = FeatureManager.load()
    assert again.is_enabled("core.github_remote") is False
    assert again.is_enabled("core.remote") is False
    assert again.overrides == {}


def test_neither_app_is_released_by_this_change() -> None:
    """The pull-out moves features between products; it publishes nothing."""
    from quill.core import release_catalog

    source = open(release_catalog.__file__, encoding="utf-8").read()
    for key in ("quillgithub", "quillpress"):
        at = source.index(f'"{key}"')
        assert 'wave="held"' in source[at : at + 1500], key


def test_quill_github_open_by_url_opens_the_workbench_on_the_repository(
    wx_session_app, public_writer, monkeypatch: pytest.MonkeyPatch
) -> None:
    """It passed ``node=""`` to an opener that takes none, and raised TypeError."""
    from quill.apps import quillgithub

    opened: list[dict] = []
    app = quillgithub.QuillGitHubFrame()
    try:
        monkeypatch.setattr(app, "_github_provider", lambda: object())
        monkeypatch.setattr(
            quillgithub, "open_github_workbench", lambda *_a, **kwargs: opened.append(kwargs)
        )
        app.open_github_url("https://github.com/Community-Access/quill/issues/12")
        assert [o["repository"] for o in opened] == ["Community-Access/quill"]
        # The Workbench's Account > Manage GitHub Accounts reaches this app's own.
        has, run = opened[0]["editor_command_available"], opened[0]["editor_command"]
        assert has("file.github_manage_accounts") is True
        assert has("github.fork_repository") is False
        assert run("github.fork_repository") is False
        called: list[str] = []
        monkeypatch.setattr(app, "manage_accounts", lambda: called.append("accounts"))
        monkeypatch.setattr(quillgithub.wx, "CallAfter", lambda fn, *a, **k: fn(*a, **k))
        assert run("file.github_manage_accounts") is True
        assert called == ["accounts"]
    finally:
        _close(app)
