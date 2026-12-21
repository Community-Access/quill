"""First-run marker failures through the onboarding entry point."""


class _Marker:
    def __init__(self, mtime):
        self.mtime = mtime
        self.unlink_attempts = 0

    def exists(self):
        return True

    def stat(self):
        from types import SimpleNamespace

        return SimpleNamespace(st_mtime=self.mtime)

    def resolve(self):
        return "C:/Program Files/Quill/quill-new-install.txt"

    def unlink(self):
        self.unlink_attempts += 1


def _marker_onboarding_host(completed):
    from types import SimpleNamespace

    from quill.ui.main_frame_onboarding_flow import OnboardingFlowMixin

    events = []
    host = SimpleNamespace(
        settings=SimpleNamespace(setup_wizard_completed=completed),
        _report_startup_task_failure=lambda step: events.append(step),
        _surface_data_migration_notice=lambda: events.append("migration"),
        _maybe_offer_legacy_data_import=lambda: False,
        run_startup_wizard=lambda *, first_run: events.append(("wizard", first_run)),
        editor=SimpleNamespace(SetFocus=lambda: events.append("focus")),
        _wx=SimpleNamespace(CallAfter=lambda callback: callback()),
        _request_menu_refresh=lambda: events.append("menu refresh"),
    )
    return OnboardingFlowMixin._maybe_run_first_run_onboarding, host, events


def test_unreadable_install_marker_preserves_completed_onboarding(monkeypatch):
    from quill.core import paths

    class UnreadableMarker(_Marker):
        def stat(self):
            raise PermissionError("mock denied marker access")

    marker = UnreadableMarker(1)
    monkeypatch.setattr(paths, "new_install_marker_path", lambda: marker)
    run, host, events = _marker_onboarding_host(completed=True)

    run(host)

    assert events == ["new-install marker read", "migration", "focus"]
    assert host.settings.setup_wizard_completed
    assert marker.unlink_attempts == 0


def test_malformed_install_history_is_not_treated_as_first_read(monkeypatch, tmp_path):
    from quill.core import paths, settings

    marker = _Marker(1)
    monkeypatch.setattr(paths, "new_install_marker_path", lambda: marker)
    monkeypatch.setattr(paths, "app_data_dir", lambda: tmp_path)
    saved = []
    monkeypatch.setattr(settings, "save_settings", saved.append)
    history = tmp_path / "new-install-marker-consumed.json"
    for damaged in ("[]", "{not json"):
        history.write_text(damaged, encoding="utf-8")
        run, host, events = _marker_onboarding_host(completed=False)

        run(host)

        assert events == [
            "new-install marker history",
            "migration",
            ("wizard", True),
            "focus",
            "menu refresh",
        ]
        assert history.read_text(encoding="utf-8") == damaged
    assert marker.unlink_attempts == 0
    assert saved == []
