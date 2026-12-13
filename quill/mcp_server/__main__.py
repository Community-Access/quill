"""Start a Quill tool session on standard input and output."""

import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread

import anyio

from quill.mcp_server.server import Session


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True, help="Workspace folder for agent files")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--desktop", action="store_true", help="Enable the native desktop app tools")
    mode.add_argument(
        "--scan-only", action="store_true", help="Only expose headless scanning tools"
    )
    parser.add_argument(
        "--allow-commands", action="store_true", help="Enable reviewed project commands"
    )
    args = parser.parse_args()
    root = args.root.expanduser().resolve()
    root.mkdir(mode=0o700, parents=True, exist_ok=True)
    with TemporaryDirectory(prefix="quill-mcp-") as tmp:
        opts = dict(commands=args.allow_commands, scan_only=args.scan_only)
        if not args.desktop:
            anyio.run(Session(root, Path(tmp), **opts).run)
            return
        import wx

        app = wx.App(False)
        app.SetExitOnFrameDelete(False)
        session = Session(root, Path(tmp), desktop_post=wx.CallAfter, **opts)

        def serve():
            try:
                anyio.run(session.run)
            finally:
                wx.CallAfter(app.ExitMainLoop)

        worker = Thread(target=serve)
        worker.start()
        try:
            app.MainLoop()
        finally:
            session.desktop.bridge.cancel()
            worker.join(timeout=5)


if __name__ == "__main__":
    main()
