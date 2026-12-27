"""Connect an Audiobookshelf server: one dialog for every app in the family.

Quill Radio and Quill Player both open this window (through their thin
adapters); neither has a connect dialog of its own. A server connected here is
connected for both, because the list and the sign-in are stored once
(:mod:`quill.core.audiobookshelf.servers`).

The window, in Tab order: Server address, Sign in with (Username and password,
or API token), Username and Password -- or API token -- then Display name
(optional), the Result box, and Connect and Cancel. The credential fields that
do not apply are hidden rather than disabled, so a screen reader's say-all
does not read a row of "unavailable" fields.

The rules it keeps (reviewed with the accessibility lead, 2026-12-26):

* **Nothing runs on the UI thread** but the window: the check, the DNS
  question plain http asks, and the certificate read all go to the app's task
  manager. Connect stays enabled while a check runs (disabling the focused
  button strands focus) and a second press says "Still connecting."; Cancel
  abandons the check.
* **Focus first, then speech**: after a failure focus moves to the field to
  fix with its text selected, and the outcome is spoken a moment later, so the
  screen reader's reading of the field does not cut the sentence off. The
  Result box keeps the last outcome to re-read, in full.
* **Plain http** is refused for a public address before anything is sent, and
  needs a one-time Yes to a warning on the listener's own network (default
  No). **A certificate Windows does not recognize** is shown for the listener
  to trust -- fingerprint and all, as text -- and pinned; never ignored.

wx is imported inside functions; the module is importable without a display.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field, replace
from pathlib import Path
from typing import Any

from quill.core.audiobookshelf import wording
from quill.core.audiobookshelf.address import ServerAddress, parse_address
from quill.core.audiobookshelf.servers import SavedServer

__all__ = ["DELAY_MS", "AbsUiHost", "connect_server", "trust_certificate"]

#: How long after a focus move an outcome is spoken (M1 of the review).
DELAY_MS = 250

_TITLE = "Connect an Audiobookshelf Server"
_FOCUS_USERNAME = "username"


@dataclass
class AbsUiHost:
    """What an app lends the shared windows. The adapter builds one."""

    parent: Any
    #: ``submit(name, work, ok, fail)``: *work* on a worker thread, then
    #: ``ok(result)`` or ``fail(error)`` on the UI thread.
    submit: Callable[[str, Callable[[], Any], Callable[[Any], None], Callable[[Any], None]], None]
    announce: Callable[[str], None]
    data_dir: Path
    safe_mode: bool = False
    #: How this app names itself to the server ("Quill Radio", "Quill Player").
    client_name: str = "QUILL"
    #: The other apps that share the connection, for the Remove sentence.
    shared_with: str = "Quill Radio and Quill Player"
    extras: dict[str, Any] = field(default_factory=dict)


def say_later(host: AbsUiHost, text: str) -> None:
    """Speak *text* after the focus move that precedes it has been read."""
    import wx

    if text:
        wx.CallLater(DELAY_MS, host.announce, text)


def trust_certificate(host: AbsUiHost, info: Any, name: str) -> bool:
    """Ask whether to trust a certificate Windows does not recognize. True to trust."""
    import wx

    from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
    from quill.ui.dpi import dip_size

    advice = (
        "Trust it only if this is your server; Quill will refuse to connect if it ever changes."
    )
    lead = (
        f"This certificate expired on {info.expires}. {advice}"
        if info.expired
        else "Windows does not recognize this server's certificate. That is normal for a "
        f"server you set up yourself. {advice}"
    )
    issuer = f"{info.issuer} (self-signed)" if info.self_signed else info.issuer
    lines = [
        lead,
        f"Issued to: {info.subject or 'not named'}",
        f"Issued by: {issuer or 'not named'}",
        f"Expires: {info.expires or 'not stated'}",
        "SHA-256 fingerprint:",
        info.fingerprint,
        f"Ends in: {info.fingerprint_tail}",
    ]
    title = f"Trust {name}'s Certificate?"
    dialog = wx.Dialog(host.parent, title=title, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER)
    try:
        dialog.SetMinSize(dip_size(dialog, 520, 320))
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(dialog, label="Certificate &details:"), 0, wx.ALL, 8)
        details = wx.TextCtrl(
            dialog,
            value="\n".join(lines),
            style=wx.TE_MULTILINE | wx.TE_READONLY | wx.TE_DONTWRAP,
        )
        details.SetHelpText(
            "What the server presented, one fact per line. The fingerprint identifies this "
            "exact certificate; compare its last four pairs with the one your server shows "
            "(in its own settings, or the reverse proxy's). Copy it with Ctrl+C."
        )
        root.Add(details, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        trust = wx.Button(dialog, wx.ID_OK, "&Trust")
        trust.SetHelpText(
            "Trusts this certificate for this server only. Quill then connects to it, and "
            "refuses to connect if the certificate ever changes."
        )
        refuse = wx.Button(dialog, wx.ID_CANCEL, "Don't Trust")
        refuse.SetHelpText("Leaves the certificate untrusted. Nothing is sent to the server.")
        refuse.SetDefault()
        buttons.AddStretchSpacer()
        buttons.Add(trust, 0, wx.RIGHT, 6)
        buttons.Add(refuse)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 8)
        dialog.SetSizer(root)
        apply_modal_ids(
            dialog,
            affirmative_id=wx.ID_OK,
            affirmative_label="&Trust",
            cancel_id=wx.ID_CANCEL,
            escape_id=wx.ID_CANCEL,
        )
        details.SetFocus()
        return show_modal_dialog(dialog, title, announce=host.announce) == wx.ID_OK
    finally:
        dialog.Destroy()


@dataclass
class _Attempt:
    """What one press of Connect is working with."""

    address: ServerAddress
    name: str
    username: str
    password: str
    token: str
    pinned_pem: str = ""
    plain_http_ok: bool = False


class ConnectDialog:
    """The connect window. :meth:`run` returns the saved server, or ``None``."""

    def __init__(self, host: AbsUiHost, existing: SavedServer | None = None) -> None:
        import wx

        from quill.ui.dpi import dip_size

        self._host = host
        self._existing = existing
        self._busy = False
        self._generation = 0
        self._saved: SavedServer | None = None
        self._title = _TITLE if existing is None else f"Sign In to {existing.name} Again"
        self.dialog = wx.Dialog(
            host.parent, title=self._title, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        dialog = self.dialog
        dialog.SetMinSize(dip_size(dialog, 560, 420))
        root = wx.BoxSizer(wx.VERTICAL)
        grid = wx.FlexGridSizer(cols=2, gap=(6, 8))
        grid.AddGrowableCol(1, 1)
        self._rows: dict[str, tuple[Any, Any]] = {}

        def field_row(key: str, label: str, help_text: str, style: int = 0) -> Any:
            text = wx.StaticText(dialog, label=label)  # created first: it names the box
            ctrl = wx.TextCtrl(dialog, style=style)
            ctrl.SetHelpText(help_text)
            grid.Add(text, 0, wx.ALIGN_CENTER_VERTICAL)
            grid.Add(ctrl, 1, wx.EXPAND)
            self._rows[key] = (text, ctrl)
            return ctrl

        self._address = field_row(
            "address",
            label="Server &address:",
            help_text="Your Audiobookshelf server's address, for example abs.example.org, "
            "https://example.org/audiobookshelf, or 192.168.1.20:13378 at home. Without "
            "http or https, Quill uses HTTPS. Plain http is allowed only on your own "
            "network, after a warning, because your password and token would otherwise "
            "travel unencrypted; Audiobookshelf can be reached over HTTPS with a reverse "
            "proxy or Tailscale.",
        )
        grid.AddSpacer(0)
        from quill.ui.accessible_group import GroupedRadioBox

        self._method = GroupedRadioBox(  # each choice says it answers "Sign in with"
            dialog,
            label="&Sign in with",
            choices=["Username and password", "API token"],
            majorDimension=1,
            style=wx.RA_SPECIFY_COLS,
        )
        self._method.SetHelpText(
            "How to sign in. A username and password are exchanged for a token once and "
            "never stored. An API token is one you make in Audiobookshelf (called API Keys "
            "in newer versions, under Settings); it is stored in Windows' credential store."
        )
        grid.Add(self._method, 0, wx.EXPAND)
        self._username = field_row(
            "username",
            label="&Username:",
            help_text="Your Audiobookshelf username, the one you use in its web page and "
            "phone app.",
        )
        self._password = field_row(
            "password",
            label="&Password:",
            help_text="Your Audiobookshelf password. It is sent once to get a token and "
            "never stored.",
            style=wx.TE_PASSWORD,
        )
        self._token = field_row(
            "token",
            label="API &token:",
            help_text="Paste an API token made in Audiobookshelf (called API Keys in newer "
            "versions). It is stored in Windows' credential store, never in a file.",
            style=wx.TE_PASSWORD,
        )
        self._name = field_row(
            "name",
            label="&Display name (optional):",
            help_text="What Quill calls this server in its lists, such as Home. Leave it empty to "
            "use the server's address.",
        )
        root.Add(grid, 0, wx.EXPAND | wx.ALL, 10)
        root.Add(wx.StaticText(dialog, label="R&esult:"), 0, wx.LEFT | wx.RIGHT, 10)
        self._result = wx.TextCtrl(
            dialog, value="Not connected yet.", style=wx.TE_MULTILINE | wx.TE_READONLY
        )
        self._result.SetHelpText(
            "What the last connection attempt found, in full, so you can read it again."
        )
        root.Add(self._result, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self._connect = wx.Button(dialog, wx.ID_ANY, "Connect")
        self._connect.SetHelpText(
            "Checks the address and signs in. Nothing is saved until the server answers."
        )
        self._connect.SetDefault()
        cancel = wx.Button(dialog, wx.ID_CANCEL, "Cancel")
        cancel.SetHelpText("Closes without connecting. A check that is running is abandoned.")
        buttons.AddStretchSpacer()
        buttons.Add(self._connect, 0, wx.RIGHT, 6)
        buttons.Add(cancel)
        root.Add(buttons, 0, wx.EXPAND | wx.ALL, 10)
        dialog.SetSizer(root)
        self._connect.Bind(wx.EVT_BUTTON, self._on_connect)
        self._method.Bind(wx.EVT_RADIOBOX, lambda _e: self._show_method())
        if existing is not None:
            self._address.ChangeValue(existing.base_url)
            self._name.ChangeValue(existing.name)
            self._username.ChangeValue(existing.user_name)
        self._show_method()

    # -- layout ------------------------------------------------------------

    @property
    def uses_token(self) -> bool:
        return int(self._method.GetSelection()) == 1

    def _show_method(self) -> None:
        token = self.uses_token
        for key in ("username", "password"):
            for widget in self._rows[key]:
                widget.Show(not token)
        for widget in self._rows["token"]:
            widget.Show(token)
        self.dialog.Layout()

    # -- outcomes -----------------------------------------------------------

    def _focus_target(self, focus: str) -> Any:
        return {
            wording.FOCUS_ADDRESS: self._address,
            wording.FOCUS_PASSWORD: self._password,
            wording.FOCUS_TOKEN: self._token,
            _FOCUS_USERNAME: self._username,
        }.get(focus, self._connect)

    def _fail(self, spoken: str, written: str = "", focus: str = wording.FOCUS_CONNECT) -> None:
        self._busy = False
        self._result.ChangeValue(written or spoken)
        target = self._focus_target(focus)
        target.SetFocus()
        select = getattr(target, "SelectAll", None)
        if callable(select) and target is not self._connect:
            select()
        say_later(self._host, spoken)

    # -- the check ---------------------------------------------------------

    def _attempt(self) -> _Attempt | None:
        address_text = self._address.GetValue().strip()
        if not address_text:
            self._fail("Type the server address.", focus=wording.FOCUS_ADDRESS)
            return None
        address = parse_address(address_text)
        if address is None:
            self._fail(
                "That is not a server address. Type one like abs.example.org.",
                focus=wording.FOCUS_ADDRESS,
            )
            return None
        username = self._username.GetValue().strip()
        password = self._password.GetValue()
        token = self._token.GetValue().strip()
        if self.uses_token and not token:
            self._fail("Paste your API token.", focus=wording.FOCUS_TOKEN)
            return None
        if not self.uses_token and not username:
            self._fail("Type your username.", focus=_FOCUS_USERNAME)
            return None
        if not self.uses_token and not password:
            self._fail("Type your password.", focus=wording.FOCUS_PASSWORD)
            return None
        existing = self._existing
        same = existing is not None and existing.host == address.host
        return _Attempt(
            address=address,
            name=self._name.GetValue().strip() or address.host,
            username="" if self.uses_token else username,
            password="" if self.uses_token else password,
            token=token if self.uses_token else "",
            pinned_pem=existing.pinned_pem if same and existing is not None else "",
            plain_http_ok=bool(same and existing is not None and existing.plain_http_ok),
        )

    def _on_connect(self, _event: Any = None) -> None:
        if self._busy:
            self._host.announce("Still connecting.")
            return
        if self._host.safe_mode:
            self._fail("Audiobookshelf is turned off in Safe Mode.")
            return
        attempt = self._attempt()
        if attempt is None:
            return
        self._busy = True
        self._generation += 1
        self._result.ChangeValue(f"Connecting to {attempt.address.host}...")
        self._host.announce(f"Connecting to {attempt.address.host}...")
        if attempt.address.plain_http_refused:
            self._check_dns(attempt)
        else:
            self._after_address(attempt)

    def _current(self, generation: int) -> bool:
        from quill.ui.dialog_contract import dialog_alive

        return generation == self._generation and dialog_alive(self.dialog)

    def _check_dns(self, attempt: _Attempt) -> None:
        """Plain http to a name that may be local only by DNS (split horizon)."""
        from quill.core.audiobookshelf.connect import resolves_privately

        generation = self._generation
        host, port = attempt.address.host, attempt.address.port

        def ok(private: object) -> None:
            if not self._current(generation):
                return
            if private:
                attempt.address = replace(attempt.address, local_by_dns=True)
                self._after_address(attempt)
                return
            self._fail(
                wording.PLAIN_HTTP_REFUSAL_SPOKEN,
                wording.connect_failure(
                    _plain_http_error(), attempt.address, used_token=self.uses_token
                ).written,
                wording.FOCUS_ADDRESS,
            )

        self._host.submit(
            "abs-dns", lambda: resolves_privately(host, port), ok, lambda _e: ok(False)
        )

    def _after_address(self, attempt: _Attempt) -> None:
        import wx

        from quill.ui.dialog_contract import show_message_box

        if attempt.address.needs_plain_http_warning and not attempt.plain_http_ok:
            answer = show_message_box(
                "Connect over plain http? This address is on your own network, where that "
                "is common, but your password and token cross it unencrypted.",
                "Connect Without Encryption?",
                wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
                self.dialog,
            )
            if answer != wx.YES:
                self._fail("Not connected.", focus=wording.FOCUS_ADDRESS)
                return
            attempt.plain_http_ok = True
        self._probe(attempt)

    def _probe(self, attempt: _Attempt) -> None:
        from quill.core.audiobookshelf.connect import probe

        generation = self._generation
        safe_mode = self._host.safe_mode
        client_name = self._host.client_name

        def work() -> Any:
            return probe(
                attempt.address,
                username=attempt.username,
                password=attempt.password,
                token=attempt.token,
                pinned_pem=attempt.pinned_pem,
                safe_mode=safe_mode,
                client_name=client_name,
            )

        def ok(result: Any) -> None:
            if self._current(generation):
                self._connected(attempt, result)

        def fail(error: Any) -> None:
            if self._current(generation):
                self._probe_failed(attempt, error)

        self._host.submit("abs-connect", work, ok, fail)

    def _probe_failed(self, attempt: _Attempt, error: BaseException) -> None:
        from quill.core.audiobookshelf.errors import (
            AbsCertificateChangedError,
            AbsCertificateUntrustedError,
        )

        if isinstance(error, AbsCertificateUntrustedError) or (
            isinstance(error, AbsCertificateChangedError) and self._existing is not None
        ):
            self._offer_certificate(attempt, changed=isinstance(error, AbsCertificateChangedError))
            return
        failure = wording.connect_failure(
            error, attempt.address, used_token=bool(attempt.token), server_name=attempt.name
        )
        self._fail(failure.spoken, failure.written, failure.focus)

    def _offer_certificate(self, attempt: _Attempt, *, changed: bool) -> None:
        from quill.core.audiobookshelf.connect import fetch_certificate

        generation = self._generation
        safe_mode = self._host.safe_mode
        previous = attempt.pinned_pem

        def ok(info: Any) -> None:
            if not self._current(generation):
                return
            from quill.core.net import certificate_fingerprint

            if previous and certificate_fingerprint(previous) == info.fingerprint:
                # Trusted already, yet refused: the certificate names another host.
                self._fail(
                    f"The certificate was made for {info.subject or 'another name'}, not "
                    f"{attempt.address.host}. Connect using the name the certificate gives.",
                    focus=wording.FOCUS_ADDRESS,
                )
                return
            self._result.ChangeValue(
                f"{attempt.name}'s certificate has changed since you trusted it."
                if changed
                else f"Windows does not recognize {attempt.address.host}'s certificate."
            )
            if not trust_certificate(self._host, info, attempt.name):
                self._fail("The certificate was not trusted. Nothing was sent.")
                return
            attempt.pinned_pem = info.pem
            self._probe(attempt)

        def fail(error: Any) -> None:
            if self._current(generation):
                failure = wording.connect_failure(
                    error, attempt.address, used_token=bool(attempt.token)
                )
                self._fail(failure.spoken, failure.written, failure.focus)

        self._host.submit(
            "abs-certificate",
            lambda: fetch_certificate(attempt.address, safe_mode=safe_mode),
            ok,
            fail,
        )

    def _connected(self, attempt: _Attempt, result: Any) -> None:
        import wx

        from quill.core.audiobookshelf.servers import ServerStore, save_credentials

        base = self._existing or SavedServer.new(attempt.name, result.address)
        server = replace(
            base.at(result.address),
            name=attempt.name,
            user_name=result.info.user_name or attempt.username,
            plain_http_ok=attempt.plain_http_ok and not result.address.is_https,
            pinned_pem=attempt.pinned_pem if result.address.is_https else "",
            sign_in_needed=False,
        )
        if not save_credentials(server.id, result.credentials):
            self._fail(
                "Windows would not store the sign-in, so Quill cannot stay connected. "
                "Check that Windows Credential Manager is working, then try again."
            )
            return
        ServerStore(self._host.data_dir).put(server)
        self._saved = server
        self._busy = False
        message = wording.connected(
            server.name,
            server.user_name,
            [library.name for library in result.libraries],
            upgraded=result.upgraded_to_https,
        )
        self._host.extras["last_message"] = message
        self._host.extras["last_full"] = (
            f"{message} Address: {server.base_url}. Audiobookshelf {result.info.version}."
        )
        self.dialog.EndModal(wx.ID_OK)

    # -- running -----------------------------------------------------------

    def run(self) -> SavedServer | None:
        import wx

        from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog

        apply_modal_ids(
            self.dialog, cancel_id=wx.ID_CANCEL, cancel_label="Cancel", escape_id=wx.ID_CANCEL
        )
        self.dialog.CentreOnParent()
        if self._existing is not None:
            (self._token if self.uses_token else self._password).SetFocus()
        else:
            self._address.SetFocus()
        try:
            show_modal_dialog(self.dialog, self._title, announce=self._host.announce)
        finally:
            self._generation += 1  # a check still running is abandoned
            self.dialog.Destroy()
        return self._saved


def _plain_http_error() -> BaseException:
    from quill.core.audiobookshelf.errors import AbsPlainHttpRefusedError

    return AbsPlainHttpRefusedError("plain http")


def connect_server(host: AbsUiHost, existing: SavedServer | None = None) -> SavedServer | None:
    """Open the connect window; on success speak the outcome and return the server.

    The outcome is spoken after the window closes (and focus has landed where
    the caller puts it), never over the screen reader reading that focus.
    """
    saved = ConnectDialog(host, existing).run()
    if saved is not None:
        say_later(host, str(host.extras.get("last_message", "")))
    return saved
