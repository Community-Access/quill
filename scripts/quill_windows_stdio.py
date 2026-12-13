"""Relay SSH stdio to Quill in the same Windows user's signed-in desktop.

Two local, one-use pipes carry MCP bytes. No TCP listener, password, periodic
trigger, or elevation. Task Scheduler provides the interactive user token.
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path
from queue import Queue
from threading import Thread
from uuid import uuid4

HOME = Path(__file__).resolve().parents[1]


def pipe_name(token, direction):
    return rf"\\.\pipe\quill-mcp-{token}-{direction}"


def desktop(token, root):
    # pythonw provides no standard streams. Use separate handles so a blocking
    # read cannot block an independent response or elicitation request.
    sys.stdin = open(pipe_name(token, "in"), encoding="utf-8")
    sys.stdout = open(pipe_name(token, "out"), "w", encoding="utf-8")
    sys.stderr = open(os.devnull, "w")
    sys.path.insert(0, str(HOME))
    sys.argv = ["quill_mcp", "--desktop", "--root", str(root)]
    from quill.mcp_server.__main__ import main

    main()


def make_pipe(token, direction, access):
    import pywintypes
    import win32api
    import win32con
    import win32pipe
    import win32security as security

    current = security.OpenProcessToken(win32api.GetCurrentProcess(), win32con.TOKEN_QUERY)
    try:
        sid = security.GetTokenInformation(current, security.TokenUser)[0]
    finally:
        current.Close()
    acl = security.ACL()
    acl.AddAccessAllowedAce(security.ACL_REVISION, win32con.GENERIC_ALL, sid)
    attributes = pywintypes.SECURITY_ATTRIBUTES()
    attributes.SECURITY_DESCRIPTOR.SetSecurityDescriptorDacl(True, acl, False)
    # FILE_FLAG_FIRST_PIPE_INSTANCE and PIPE_REJECT_REMOTE_CLIENTS
    return win32pipe.CreateNamedPipe(
        pipe_name(token, direction),
        access | 0x80000,
        win32pipe.PIPE_TYPE_BYTE | 0x8,
        1,
        65536,
        65536,
        5000,
        attributes,
    )


def start_task(token, root):
    import win32api
    import win32com.client
    import win32con

    service = win32com.client.Dispatch("Schedule.Service")
    service.Connect()
    folder = service.GetFolder("\\")
    spec = service.NewTask(0)
    user = win32api.GetUserNameEx(win32con.NameSamCompatible)
    spec.Principal.UserId = user
    spec.Principal.LogonType = 3  # TASK_LOGON_INTERACTIVE_TOKEN
    spec.Principal.RunLevel = 0
    spec.Settings.DisallowStartIfOnBatteries = False
    spec.Settings.StopIfGoingOnBatteries = False
    spec.Settings.ExecutionTimeLimit = "PT0S"
    action = spec.Actions.Create(0)
    action.Path = str(Path(sys.executable).with_name("pythonw.exe"))
    action.WorkingDirectory = str(HOME)
    action.Arguments = subprocess.list2cmdline([
        str(Path(__file__).resolve()),
        "--pipe",
        token,
        "--root",
        str(root),
    ])
    name = "QuillMCP-" + token
    task = folder.RegisterTaskDefinition(name, spec, 2, user, None, 3)
    try:
        task.Run(None)
    except Exception:
        folder.DeleteTask(name, 0)
        raise
    return folder, name


def relay(root):
    import pywintypes
    import win32file
    import win32pipe

    token = uuid4().hex
    incoming = make_pipe(token, "in", win32pipe.PIPE_ACCESS_OUTBOUND)
    outgoing = make_pipe(token, "out", win32pipe.PIPE_ACCESS_INBOUND)
    ready = Queue()

    def connect():
        try:
            for pipe in (incoming, outgoing):
                try:
                    win32pipe.ConnectNamedPipe(pipe, None)
                except pywintypes.error as exc:
                    if exc.winerror != 535:  # client connected first
                        raise
            ready.put(None)
        except Exception as exc:
            ready.put(exc)

    def send():
        try:
            while data := os.read(sys.stdin.fileno(), 65536):
                win32file.WriteFile(incoming, data)
        finally:
            incoming.Close()

    Thread(target=connect, daemon=True).start()
    folder, name = start_task(token, root)
    try:
        error = ready.get(timeout=10)
        if error:
            raise error
    finally:
        folder.DeleteTask(name, 0)
    Thread(target=send, daemon=True).start()
    try:
        while True:
            _, data = win32file.ReadFile(outgoing, 65536)
            if not data:
                break
            sys.stdout.buffer.write(data)
            sys.stdout.buffer.flush()
    except pywintypes.error as exc:
        if exc.winerror not in (109, 232):
            raise
    finally:
        outgoing.Close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.home() / "Quill")
    parser.add_argument("--pipe")
    args = parser.parse_args()
    root = args.root.expanduser().resolve()
    if args.pipe:
        desktop(args.pipe, root)
    else:
        relay(root)
