"""One table says what every app offers on every Scribe result (PRD 9, Appendix A).

``quill/core/scribe/offers.py`` is the table. This builds each app's real host,
hands it each format as a finished result, and compares the Next Steps it
offers, in order, with the row. Phase one found its gaps by reading apps one at
a time; a row here fails the build instead.

The gate half fails when a format, an app, an install or an enhancement has no
row, and when a Next Step's words are not in :data:`KIND_LABELS`.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any
from unittest import mock

import pytest

from quill.core.scribe import offers
from quill.core.scribe import queue as q
from quill.core.scribe.model import FORMAT_IDS, HTML_SHAPING_FIELDS
from tests.unit.apps.test_scribe_family_apps import worktree_quill_social  # noqa: F401


def _host(app: str) -> Any:
    owner = mock.MagicMock()
    if app == "quill":
        from quill.ui.main_frame_scribe import QuillScribeHost

        return QuillScribeHost(owner)
    if app == "lite":
        from quill.apps.lite_window_scribe import LiteScribeHost

        return LiteScribeHost(mock.MagicMock())
    if app == "player":
        from quill.apps.player_scribe import PlayerScribeHost

        return PlayerScribeHost(owner, "Quill Media Player")
    if app == "converter":
        from quill.apps.converter_scribe import ConverterScribeHost

        return ConverterScribeHost(owner, "Quill Converter")
    if app == "studio":
        from quill.apps.studio_scribe import StudioScribeHost

        return StudioScribeHost(owner, "QUILL Studio")
    if app == "social":
        from quill.apps.social.ui.scribe import SocialScribeHost

        return SocialScribeHost(owner, "QUILL Social")
    if app == "beacon":
        from quill.apps.beacon.scribe_ui import BeaconScribeHost

        return BeaconScribeHost(owner, "Quill Beacon")
    from quill.ui.scribe_app_host import AppScribeHost  # Cast: the shared host as it is

    return AppScribeHost(owner, "QUILL Cast")


@pytest.fixture
def installed(monkeypatch: pytest.MonkeyPatch) -> Any:
    """Choose what is installed: QUILL (with Lite beside it), or only QUILL Lite."""
    from quill.apps import lite_window_scribe
    from quill.ui import scribe_app_host, scribe_entry

    def choose(install: str) -> None:
        editor = "QUILL" if install == "with_quill" else "QUILL Lite"
        monkeypatch.setattr(scribe_app_host, "editor_name", lambda: editor)
        monkeypatch.setattr(lite_window_scribe, "_quill_installed", lambda: editor == "QUILL")
        monkeypatch.setattr(scribe_entry, "player_available", lambda: True)  # released here
        monkeypatch.setattr("quill.ui.scribe_beacon_place.beacon_available", lambda: True)

    return choose


def _cases() -> list[Any]:
    cases = []
    for app in offers.APPS:
        for install in offers.INSTALLS:
            if app == "quill" and install == "lite_only":
                continue  # QUILL is the install
            for format_id in FORMAT_IDS:
                cases.append(
                    pytest.param(app, install, format_id, id=f"{app}-{install}-{format_id}")
                )
    return cases


@pytest.mark.parametrize(("app", "install", "format_id"), _cases())
def test_every_app_offers_what_the_table_says(
    app: str,
    install: str,
    format_id: str,
    installed: Any,
    tmp_path: Path,
    worktree_quill_social: None,  # noqa: F811 - the shared fixture, used by name
) -> None:
    installed(install)
    # The offline page is offered only when it is one HTML file, as Scribe sends it.
    name = "N.html" if format_id == "offline_html" else f"N.{format_id}"
    job = q.Job(file_name="N.pdf", document_id="d1")
    steps = _host(app).scribe_next_steps(job, {format_id: tmp_path / name})
    assert tuple(offers.kind_of(label) for label, _run in steps) == offers.expected_kinds(
        app, install, format_id
    )


# ----------------------------------------------------------------------- gates


def test_every_format_and_app_has_a_row() -> None:
    """A new format or a new app is a failing test until somebody writes its row."""
    for app in offers.APPS:
        assert set(offers.WITH_QUILL[app]) == set(FORMAT_IDS), f"{app}: a format has no row"
    assert set(offers.WITH_QUILL) == set(offers.APPS)
    assert set(offers.LITE_ONLY) <= set(offers.APPS) - {"quill"}
    for app, rows in offers.LITE_ONLY.items():
        assert set(rows) == set(FORMAT_IDS), f"{app}: a Lite-only format has no row"
    for app in offers.APPS:
        for install in offers.INSTALLS:
            if app == "quill" and install == "lite_only":
                continue
            for format_id in FORMAT_IDS:
                assert set(offers.expected_kinds(app, install, format_id)) <= offers.KINDS


def test_every_enhancement_has_a_route_in_every_app() -> None:
    assert set(offers.ENHANCEMENT_ROUTES) == set(offers.APPS)
    for app, routes in offers.ENHANCEMENT_ROUTES.items():
        assert set(routes) == set(offers.ENHANCEMENTS), f"{app}: an enhancement has no row"
        for name, route in routes.items():
            assert route in offers.ROUTES
            if route == "not_offered":
                assert offers.NOT_OFFERED.get((app, name)), f"{app}/{name}: say why"
    assert {key for key in offers.NOT_OFFERED} <= {
        (app, name) for app in offers.APPS for name in offers.ENHANCEMENTS
    }


def test_the_enhancements_are_things_the_convert_dialog_really_offers() -> None:
    """``convert_dialog`` is only true while the dialog has the tick: a setting
    fixed at upload, or a format of its own."""
    for name, (kind, ident) in offers.ENHANCEMENTS.items():
        if kind == "setting":
            assert ident in HTML_SHAPING_FIELDS, name
        else:
            assert ident in FORMAT_IDS, name


def test_an_unnamed_next_step_is_refused() -> None:
    with pytest.raises(KeyError):
        offers.kind_of("Teach It to Fly")
    assert offers.kind_of("Open in QUILL (Braille View)") == "quill_braille_view"
    assert offers.kind_of("Open in QUILL Lite (Word)") == "open_lite"
    assert offers.kind_of("Open in QUILL (Word)") == "open_quill"
