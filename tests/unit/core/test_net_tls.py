from __future__ import annotations

import ast
import ssl
import subprocess
import sys
import threading
from pathlib import Path

import pytest

from quill.core.net import configure_ssl_trust, ssl_trust_configured, verified_ssl_context

_QUILL_ROOT = Path(__file__).resolve().parents[3] / "quill"

# The package-wide scans for disabled verification (CERT_NONE,
# _create_unverified_context, check_hostname = False) live in
# test_tls_one_check.py; this file keeps the fast behavioural checks.


def test_verified_context_requires_certificates() -> None:
    context = verified_ssl_context()
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname is True


def test_application_truststore_configuration_is_idempotent() -> None:
    configure_ssl_trust()
    assert ssl_trust_configured()
    context = ssl.create_default_context()
    assert context.verify_mode == ssl.CERT_REQUIRED
    assert context.check_hostname is True


def test_concurrent_truststore_configuration_injects_once(monkeypatch) -> None:
    import truststore

    from quill.core import net

    calls: list[bool] = []
    barrier = threading.Barrier(6)
    monkeypatch.setattr(net, "_SSL_TRUST_CONFIGURED", False)
    monkeypatch.setattr(truststore, "inject_into_ssl", lambda: calls.append(True))

    def configure() -> None:
        barrier.wait()
        net.configure_ssl_trust()

    threads = [threading.Thread(target=configure) for _ in range(6)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    assert calls == [True]


def test_application_entrypoints_defer_truststore_until_network_is_possible() -> None:
    main_source = (_QUILL_ROOT / "__main__.py").read_text(encoding="utf-8")
    main_tree = ast.parse(main_source)
    main = next(
        node for node in main_tree.body if isinstance(node, ast.FunctionDef) and node.name == "main"
    )
    assert not any(
        isinstance(node, ast.Call)
        and isinstance(node.func, ast.Name)
        and node.func.id == "configure_ssl_trust"
        for node in ast.walk(main)
    )

    apps_source = (_QUILL_ROOT / "apps" / "__init__.py").read_text(encoding="utf-8")
    assert "quill.core.net" not in apps_source
    app_shell_source = (_QUILL_ROOT / "ui" / "app_shell.py").read_text(encoding="utf-8")
    assert "defer_ssl_trust_setup(wx)" in app_shell_source


def test_priority_apps_leave_truststore_unloaded_until_the_window_is_ready() -> None:
    code = (
        "import importlib, sys; "
        "modules = ('quill.apps.radio', 'quill.apps.podcasts', 'quill.apps.transcribe', "
        "'quill.apps.studio', 'quill.apps.converter', 'quill.apps.player', "
        "'quill.apps.inkwell', 'quill.apps.weather', 'quill.apps.beacon.app'); "
        "[importlib.import_module(name) for name in modules]; "
        "print('truststore' in sys.modules)"
    )
    result = subprocess.run(
        [sys.executable, "-c", code],
        cwd=_QUILL_ROOT.parent,
        capture_output=True,
        text=True,
        timeout=60,
        check=True,
    )
    assert result.stdout.strip().endswith("False"), result.stderr


@pytest.mark.parametrize(
    "url,expect_https",
    [
        ("https://api.openai.com/v1/models", True),
        ("http://localhost:11434/api/tags", False),
    ],
)
def test_assistant_context_only_for_https(url: str, expect_https: bool) -> None:
    from quill.core.assistant_ai import _context_for

    context = _context_for(url)
    if expect_https:
        assert context is not None
        assert context.verify_mode == ssl.CERT_REQUIRED
    else:
        assert context is None
