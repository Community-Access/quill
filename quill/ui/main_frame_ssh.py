"""Edit-over-SSH orchestration for ``MainFrame`` (issue #139).

Wires the SSH dialogs to the core SFTP service: connect (off the UI thread so the
screen reader stays responsive), browse, download a remote file to a local temp
copy, open it normally, and on save upload it back with a tilde backup in the
file's original newline style.
"""

from __future__ import annotations

import hashlib
import threading
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from quill.core.paths import app_data_dir
from quill.core.ssh.client import SftpConnection, SshDependencyError, connect
from quill.core.ssh.sites import AUTH_PASSWORD, SiteConfig
from quill.core.ssh.transfer import editor_to_remote, remote_to_editor
from quill.ui.remote_working_copies import ORPHAN_SAVE, copies_of, discard_copy, file_digest

if TYPE_CHECKING:  # The SSH dialog module is imported lazily at open time
    # (only reachable through user-invoked SSH menu items); keep it and its
    # transitive UI cost off the cold-start path.
    from quill.ui.ssh_dialogs import ConnectionRequest


@dataclass(slots=True)
class _RemoteBinding:
    connection: SftpConnection
    remote_path: str
    newline: str


def remote_temp_path(base: Path, endpoint: str, remote_path: str) -> Path:
    """Local temp copy for one remote file: unique per (connection, remote path).

    Keyed only by basename, two remote files called ``config.yml`` shared one
    temp path and one binding, so saving the first uploaded its text over the
    second (#2650). The directory is a hash of where the file lives; the file
    keeps its real name so the tab title and syntax detection stay right.
    """
    key = hashlib.sha256(f"{endpoint}\n{remote_path}".encode()).hexdigest()
    return base / key[:16] / (Path(remote_path).name or "remote-file")


def _is_kept_ssh_copy(path: object) -> bool:
    """True for a file inside QUILL's own folder of SSH working copies."""
    try:
        Path(str(path)).resolve().relative_to((app_data_dir() / "ssh-temp").resolve())
    except (OSError, ValueError):
        return False
    return True


class SshEditingMixin:
    def _ssh_state(self) -> tuple[list[SftpConnection], dict[str, _RemoteBinding]]:
        if not hasattr(self, "_ssh_connections"):
            self._ssh_connections: list[SftpConnection] = []
            self._ssh_remote_files: dict[str, _RemoteBinding] = {}
        return self._ssh_connections, self._ssh_remote_files

    def _bind_ssh_file_menu(self) -> None:
        """Bind the File > Open over SSH submenu items (kept off main_frame_menu)."""
        wx = self._wx
        self.frame.Bind(
            wx.EVT_MENU, lambda _e: self.open_ssh_quick_connect(), id=self._id_ssh_quick_connect
        )
        self.frame.Bind(
            wx.EVT_MENU, lambda _e: self.open_ssh_site_manager(), id=self._id_ssh_site_manager
        )

    # ------------------------------------------------------------- entry points
    def open_ssh_quick_connect(self) -> None:
        from quill.ui.ssh_dialogs import QuickConnectDialog

        request = QuickConnectDialog(self.frame).show()
        if request is not None:
            self._ssh_connect_and_browse(request)

    def open_ssh_site_manager(self) -> None:
        from quill.ui.ssh_dialogs import SiteManagerDialog

        site = SiteManagerDialog(self.frame).show()
        if site is None:
            return
        request = self._request_for_site(site)
        if request is not None:
            self._ssh_connect_and_browse(request)

    def _request_for_site(self, site: SiteConfig) -> ConnectionRequest | None:
        password = ""
        if site.auth == AUTH_PASSWORD:
            wx = self._wx
            with wx.PasswordEntryDialog(
                self.frame, f"Password for {site.username or ''}@{site.host}", "SSH Password"
            ) as dialog:
                if self._show_modal_dialog(dialog, "SSH Password") != wx.ID_OK:
                    return None
                password = dialog.GetValue()
        from quill.ui.ssh_dialogs import ConnectionRequest

        return ConnectionRequest(
            host=site.host,
            port=site.port,
            username=site.username,
            auth=site.auth,
            password=password,
            key_path=site.key_path,
            default_dir=site.default_dir or "/",
        )

    # ------------------------------------------------------------- connect flow
    def _ssh_connect_and_browse(self, request: ConnectionRequest) -> None:
        self._set_status_quiet(f"Connecting to {request.host}...")
        self._announce(f"Connecting to {request.host}")

        def worker() -> None:
            try:
                connection = connect(
                    request.host,
                    port=request.port,
                    username=request.username,
                    password=request.password,
                    auth=request.auth,
                    key_path=request.key_path,
                    # For key auth the password field doubles as the key passphrase
                    # (used to decrypt an encrypted OpenSSH or .ppk key).
                    key_passphrase=request.password or None,
                )
            except SshDependencyError as error:
                self._wx.CallAfter(self._ssh_error, str(error))
            except Exception as error:  # noqa: BLE001 - report any connect failure plainly
                self._wx.CallAfter(self._ssh_error, f"Could not connect to {request.host}: {error}")
            else:
                self._wx.CallAfter(self._on_ssh_connected, connection, request)

        threading.Thread(  # GATE-40-OK: SSH connect worker.
            target=worker, daemon=True
        ).start()

    def _ssh_error(self, message: str) -> None:
        self._set_status(message)
        self._show_message_box(message, "SSH", self._wx.ICON_ERROR | self._wx.OK)

    def _on_ssh_connected(self, connection: SftpConnection, request: ConnectionRequest) -> None:
        connections, _bindings = self._ssh_state()
        connections.append(connection)
        connection.endpoint = f"{request.username}@{request.host}:{request.port}"  # type: ignore[attr-defined]
        self._set_status(f"Connected to {request.host}")
        from quill.ui.ssh_dialogs import RemoteBrowserDialog

        remote_path = RemoteBrowserDialog(
            self.frame,
            list_dir=connection.service.list_dir,
            start_dir=request.default_dir,
            announce_cb=self._announce,
        ).show()
        if remote_path is None:
            connection.close()
            connections.remove(connection)
            self._set_status("SSH browse cancelled")
            return
        self._ssh_fetch_remote_file(connection, remote_path)

    # ------------------------------------------------------------- open / save
    def _ssh_fetch_remote_file(self, connection: SftpConnection, remote_path: str) -> None:
        """Read the remote file on a worker (a big file or slow link must not freeze QUILL)."""
        name = Path(remote_path).name

        def work(_progress: object) -> tuple[bytes | None, str]:
            try:
                return connection.service.read_file(remote_path), ""
            except Exception as error:  # noqa: BLE001 - shown in the SSH error box below
                return None, f"Could not read {remote_path}: {error}"

        def landed(outcome: object) -> None:
            data, problem = outcome  # type: ignore[misc]
            if data is None:
                self._ssh_error(problem)
            else:
                self._ssh_open_remote_file(connection, remote_path, data)

        self._announce(f"Reading {name}")
        self._run_background_task(f"Reading {name} over SSH", work, landed)

    def _ssh_open_remote_file(
        self, connection: SftpConnection, remote_path: str, data: bytes | None = None
    ) -> None:
        if data is None:
            try:
                data = connection.service.read_file(remote_path)
            except Exception as error:  # noqa: BLE001
                self._ssh_error(f"Could not read {remote_path}: {error}")
                return
        text, newline = remote_to_editor(data)
        endpoint = str(getattr(connection, "endpoint", "") or f"connection-{id(connection)}")
        local_path = remote_temp_path(app_data_dir() / "ssh-temp", endpoint, remote_path)
        local_path.parent.mkdir(parents=True, exist_ok=True)
        local_path.write_text(text, encoding="utf-8", newline="")
        _connections, bindings = self._ssh_state()
        bindings[str(local_path)] = _RemoteBinding(connection, remote_path, newline)
        self.open_file(local_path)
        find_tab = getattr(self, "_find_tab_index", None)
        if callable(find_tab) and find_tab(local_path) < 0:
            # The copy did not open (#4691 row 27): no binding is left to
            # upload a file nobody is editing, and no plain-text copy stays.
            bindings.pop(str(local_path), None)
            discard_copy(local_path, own_folder=True)
            return
        # Removed when its tab closes, unless a save never reached the host
        # (#4691 row 12, #4711 B06).
        copies_of(self).register(
            local_path,
            f"{endpoint}:{remote_path}",
            send_hint="Save again to retry the upload.",
            own_folder=True,
        )
        self._set_status_quiet(f"Editing {remote_path} (saves upload back over SSH)")
        self._announce(f"Opened remote file {Path(remote_path).name}")

    def maybe_upload_remote_on_save(self) -> None:
        """After a local save, upload the file back to its remote origin (#139)."""
        path = getattr(self.document, "path", None)
        if path is None:
            return
        _connections, bindings = self._ssh_state()
        binding = bindings.get(str(path))
        copies = copies_of(self)
        if binding is None:
            # "Saved" alone would be untrue for a copy of a remote file: say
            # that it went no further than this computer (#4691 row 12).
            copy = copies.get(path)
            if copy is not None:
                self._set_status(copy.local_only_sentence())
            elif _is_kept_ssh_copy(path):
                self._set_status(ORPHAN_SAVE)
            return
        saved_as = file_digest(path)  # a save made while this uploads stays unsent
        # Take the text now (the user may keep typing); the transfer runs on a worker.
        data = editor_to_remote(self.document.text, binding.newline)
        remote_path = binding.remote_path

        def work(_progress: object) -> tuple[str | None, str]:
            try:
                backup = binding.connection.service.write_file(remote_path, data, make_backup=True)
            except Exception as error:  # noqa: BLE001 - shown in the SSH error box below
                return None, (
                    f"Saved locally but could not upload to {remote_path}: {error}. "
                    "Save again to retry the upload."
                )
            return backup, ""

        def uploaded(outcome: object) -> None:
            backup, problem = outcome  # type: ignore[misc]
            if problem:
                copy = copies.get(path)
                if copy is not None and copy.closed:
                    problem = f"{problem} {copy.kept_sentence()}"
                self._ssh_error(problem)
                return
            copies.sent(path, saved_as)
            if backup:
                message = f"Uploaded to {remote_path} (backup {Path(str(backup)).name})"
            else:
                message = f"Uploaded to {remote_path}"
            self._set_status(message)  # speaks as well

        self._announce(f"Uploading to {remote_path}")
        self._run_background_task(f"Uploading to {remote_path}", work, uploaded)

    def _ssh_forget_binding(self, path: object) -> None:
        """The tab for *path* closed: a later save of it must not upload."""
        _connections, bindings = self._ssh_state()
        bindings.pop(str(path), None)

    def close_ssh_connections(self) -> None:
        """Close any open SSH connections (best effort, e.g. on app shutdown).

        Also where remote working copies end: every copy the remote already
        has in full is removed, and one holding an unsent save is left where
        it is for the next session to find.
        """
        connections, bindings = self._ssh_state()
        for connection in connections:
            connection.close()
        connections.clear()
        bindings.clear()
        copies_of(self).release_all()
