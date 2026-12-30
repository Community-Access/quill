"""Keep Player's installer registration identical to the shared safe plan."""

from __future__ import annotations

import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
ISS = REPO / "standalone" / "player" / "installer" / "quill-player.iss"
sys.path.insert(0, str(REPO))

from quill.core.windows_installer_lines import inno_registry_lines, replace_block  # noqa: E402
from quill.core.windows_media import PLAYER  # noqa: E402


def synced(text: str) -> str:
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = inno_registry_lines(
        PLAYER,
        launcher=r"{app}\QuillPlayer.exe",
        application=PLAYER.exe_name,
        icon=r'"{app}\quill-player.ico"',
    )
    return replace_block(text, lines, newline=newline)


def main(argv: list[str]) -> int:
    raw = ISS.read_bytes().decode("utf-8")
    wanted = synced(raw)
    if "--check" in argv:
        return int(raw != wanted)
    if wanted != raw:
        ISS.write_bytes(wanted.encode("utf-8"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
