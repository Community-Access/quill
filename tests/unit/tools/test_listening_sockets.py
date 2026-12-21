"""Every place QUILL listens for connections, and on what (qs.md stage 13).

The network egress audit inventories calls that go *out*; it cannot see a
server, which only answers. This is the inbound half: every HTTP server or
bound socket in quill/ is listed here as ``loopback`` (this computer only) or
``lan`` (reachable from the local network), with its reason. A new one fails
until somebody decides which it is, and a ``lan`` entry is a decision about who
else can reach the computer -- so it says what guards it.
"""

import ast
from pathlib import Path

_QUILL = Path(__file__).resolve().parents[3] / "quill"
_SERVER_NAMES = frozenset({
    "HTTPServer",
    "ThreadingHTTPServer",
    "TCPServer",
    "ThreadingTCPServer",
    "_RelayHTTPServer",
})

_LISTENERS: dict[str, str] = {
    "apps/beacon/capture_bridge.py": "loopback: 127.0.0.1 literal",
    "core/ai/chatgpt_loopback.py": "loopback: OAuth redirect, host is a loopback constant",
    "core/audio_enhance.py": "loopback: ffmpeg relay to the player, 127.0.0.1 literal",
    "core/auth/flows.py": "loopback: OAuth redirect listener",
    "core/connect/auth.py": "loopback: Perspective Connect sign-in redirect, 127.0.0.1 literal",
    "core/radio/youtube_oauth.py": "loopback: OAuth redirect listener",
    "core/scribe/auth.py": "loopback: sign-in redirect, 127.0.0.1 literal",
    "core/spotify/auth_callback.py": "loopback: OAuth redirect listener",
    "io/fmdx_audio.py": "loopback: remote-receiver audio relay to the player, 127.0.0.1 literal",
    "core/spotify/diagnostics.py": "loopback: a port probe, 127.0.0.1 literal, closed at once",
    "core/wordpress/signin_loopback.py": "loopback: LOOPBACK_HOST",
    "core/wordpress/workbench_practice_process.py": "loopback: LOOPBACK_HOST port probe",
    "ui/spotify/web_player.py": "loopback: 127.0.0.1 literal",
    "io/scanning/phone_receiver.py": (
        "lan: QUILL Scan's Receive from phone over Wi-Fi. Only while its window is open, "
        "bound to this computer's private LAN address, six-digit code checked in constant "
        "time with a lockout after 20 wrong, file count/size/type limits, ten idle minutes "
        "closes it, refused in Safe Mode. Answers only; sends nothing out."
    ),
}


def _listens(tree: ast.AST) -> bool:
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        func = node.func
        name = func.attr if isinstance(func, ast.Attribute) else getattr(func, "id", "")
        if name in _SERVER_NAMES:
            return True
        if name == "bind" and node.args and isinstance(node.args[0], ast.Tuple):
            return True
    return False


def test_every_listener_is_classified():
    found = set()
    for path in sorted(_QUILL.rglob("*.py")):
        if _listens(ast.parse(path.read_text(encoding="utf-8"))):
            found.add(path.relative_to(_QUILL).as_posix())
    assert found == set(_LISTENERS)


def test_every_listener_says_what_it_listens_on():
    assert all(reason.split(":")[0] in {"loopback", "lan"} for reason in _LISTENERS.values())
    lan = [where for where, reason in _LISTENERS.items() if reason.startswith("lan")]
    assert lan == ["io/scanning/phone_receiver.py"]
