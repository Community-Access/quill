"""Social account dialogs."""

from __future__ import annotations

import webbrowser

import wx

from quill.apps.social import a11y as a11y_mod
from quill.apps.social.adapters import oauth
from quill.apps.social.adapters.base import AdapterError
from quill.apps.social.adapters.registry import adapter_for
from quill.apps.social.capabilities import MASTODON_COMPATIBLE
from quill.apps.social.model import (
    Account,
)
from quill.apps.social.security.credentials import (
    InMemoryCredentialStore,
)
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip_size

INSTANCE_PRESETS = [
    "caneandable.social",
    "mastodon.online",
    "mastodon.social",
    "tweesecake.social",
]

_NETWORK_GUIDANCE = {
    "mastodon": (
        "Mastodon: pick or type your server, then choose Sign in with browser. "
        "Your browser opens the server's approval page; approve access, copy the "
        "code it shows, paste it below, and choose Finish sign-in. No app setup "
        "needed."
    ),
    "pixelfed": (
        "Pixelfed: a photo-sharing server that speaks the Mastodon API. Type your "
        "Pixelfed server, choose Sign in with browser, approve access, copy the "
        "code, paste it below, and choose Finish sign-in."
    ),
    "gotosocial": (
        "GoToSocial: a lightweight fediverse server that speaks the Mastodon API. "
        "Type your server, choose Sign in with browser, approve access, paste the "
        "code, and choose Finish sign-in."
    ),
    "firefish": (
        "Firefish: a fediverse server that speaks the Mastodon API. Type your "
        "server, choose Sign in with browser, approve access, paste the code, and "
        "choose Finish sign-in."
    ),
    "lemmy": (
        "Lemmy: a link-aggregator (like Reddit). Type your instance, for example "
        "lemmy.world. Reading a community works from the public instance with no "
        "credential; choose OK to add it. Posting and voting arrive in a later "
        "update."
    ),
    "bluesky": (
        "Bluesky: set the server to bsky.social (or your PDS) and your full "
        "handle (for example name.bsky.social). Choose Open app password page, "
        "create an app password, and paste it below -- not your main password."
    ),
    "mock": (
        "Mock: a local demo network. No server or credential is needed; it is "
        "for trying the app offline."
    ),
}

# Fediverse servers that speak the Mastodon API share Mastodon's browser OAuth
# flow (app registration + out-of-band code). Lemmy is read via its public
# instance URL and has no OAuth step yet.
_OAUTH_NETWORKS = frozenset({"mastodon", *MASTODON_COMPATIBLE})

_BLUESKY_APP_PASSWORDS_URL = "https://bsky.app/settings/app-passwords"


class AddAccountDialog(wx.Dialog):
    """Add an account with an in-app OAuth browser sign-in (PRD 11.1, 31.1).

    Mastodon uses the accessible out-of-band OAuth flow: Sign in with browser
    registers the app with the server (once, cached), opens the approval page,
    and -- after you paste the code -- exchanges it for an access token. Bluesky
    uses an app password. Either way the secret goes to the OS credential vault,
    never the database, and Verify connection tests it before you commit.
    """

    def __init__(self, parent):
        super().__init__(
            parent, title="Add Account", style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self._frame = parent
        self._oauth: tuple[str, str, str] | None = None  # instance, client_id, secret
        self._token = ""  # access token obtained via OAuth

        sizer = wx.BoxSizer(wx.VERTICAL)

        sizer.Add(wx.StaticText(self, label="&Network:"), 0, wx.LEFT | wx.TOP, 6)
        self.network = wx.Choice(
            self,
            choices=[
                "mastodon",
                "pixelfed",
                "gotosocial",
                "firefish",
                "lemmy",
                "bluesky",
                "mock",
            ],
        )
        self.network.SetHelpText("Choose the service you want to connect.")
        self.network.SetName("Network")
        self.network.SetSelection(0)
        sizer.Add(self.network, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        sizer.Add(wx.StaticText(self, label="&Server / instance:"), 0, wx.LEFT | wx.TOP, 6)
        self.instance = wx.ComboBox(
            self, value=INSTANCE_PRESETS[0], choices=INSTANCE_PRESETS, style=wx.CB_DROPDOWN
        )
        self.instance.SetHelpText("Enter the address of the server that hosts your account.")
        self.instance.SetName("Server or instance")
        sizer.Add(self.instance, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        sizer.Add(wx.StaticText(self, label="&Handle:"), 0, wx.LEFT | wx.TOP, 6)
        self.handle = wx.TextCtrl(self)
        self.handle.SetHelpText("Enter your account handle on that service.")
        self.handle.SetName("Handle")
        sizer.Add(self.handle, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        # OAuth row: sign-in button, code entry, finish button.
        self.signin_btn = wx.Button(self, label="Sign in with &browser")
        self.signin_btn.SetHelpText("Open the selected service in your browser to sign in.")
        sizer.Add(self.signin_btn, 0, wx.LEFT | wx.RIGHT | wx.TOP, 6)

        sizer.Add(
            wx.StaticText(self, label="Authorization &code (from the browser):"),
            0,
            wx.LEFT | wx.TOP,
            6,
        )
        crow = wx.BoxSizer(wx.HORIZONTAL)
        self.code = wx.TextCtrl(self)
        self.code.SetHelpText("Paste the authorization code returned by your browser.")
        self.code.SetName("Authorization code")
        self.code.Enable(False)
        crow.Add(self.code, 1, wx.RIGHT, 6)
        self.finish_btn = wx.Button(self, label="&Finish sign-in")
        self.finish_btn.SetHelpText("Complete sign-in using the code from your browser.")
        self.finish_btn.Enable(False)
        crow.Add(self.finish_btn, 0)
        sizer.Add(crow, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        sizer.Add(
            wx.StaticText(self, label="Or paste an access &token / app password:"),
            0,
            wx.LEFT | wx.TOP,
            6,
        )
        self.secret = wx.TextCtrl(self, style=wx.TE_PASSWORD)
        self.secret.SetHelpText(
            "Enter a network access token or app password, never your normal account password."
        )
        self.secret.SetName("Access token or app password")
        sizer.Add(self.secret, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)

        self.guidance = wx.StaticText(self, label=_NETWORK_GUIDANCE["mastodon"])
        self.guidance.SetName("Guidance")
        self.guidance.Wrap(430)
        sizer.Add(self.guidance, 0, wx.ALL, 6)

        vrow = wx.BoxSizer(wx.HORIZONTAL)
        self.verify_btn = wx.Button(self, label="&Verify connection")
        self.verify_btn.SetHelpText("Check whether the service accepts these credentials.")
        vrow.Add(self.verify_btn, 0, wx.RIGHT, 8)
        self.status = wx.StaticText(self, label="")
        self.status.SetName("Status")
        vrow.Add(self.status, 1, wx.ALIGN_CENTER_VERTICAL)
        sizer.Add(vrow, 0, wx.EXPAND | wx.ALL, 6)

        sizer.Add(self.CreateButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        self.SetSizer(sizer)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
        self.SetSize(dip_size(self, 480, 560))

        self.network.Bind(wx.EVT_CHOICE, self._on_network)
        self.signin_btn.Bind(wx.EVT_BUTTON, self._on_signin)
        self.finish_btn.Bind(wx.EVT_BUTTON, self._on_finish)
        self.verify_btn.Bind(wx.EVT_BUTTON, self._on_verify)

    # -- state helpers --------------------------------------------------------

    def _temp_account(self) -> Account:
        return Account(
            network=self.network.GetStringSelection(),
            handle=self.handle.GetValue().strip(),
            display_name=self.handle.GetValue().strip(),
            instance=self.instance.GetValue().strip(),
        )

    def _effective_secret(self) -> str:
        """The OAuth token if we have one, else whatever was pasted."""
        return self._token or self.secret.GetValue().strip()

    def _set_status(self, text: str) -> None:
        self.status.SetLabel(text)
        self.Layout()

    def _on_network(self, _e) -> None:
        net = self.network.GetStringSelection()
        self.guidance.SetLabel(_NETWORK_GUIDANCE.get(net, ""))
        self.guidance.Wrap(430)
        self._oauth = None
        self._token = ""
        self.code.SetValue("")
        self.code.Enable(False)
        self.finish_btn.Enable(False)
        self._set_status("")
        if net in _OAUTH_NETWORKS:
            self.signin_btn.SetLabel("Sign in with &browser")
            self.signin_btn.Enable(True)
            if net == "mastodon" and self.instance.GetValue() in ("", "bsky.social"):
                self.instance.SetValue(INSTANCE_PRESETS[0])
            elif net != "mastodon" and self.instance.GetValue() in (
                "bsky.social",
                *INSTANCE_PRESETS,
            ):
                # Mastodon-preset servers don't apply to other fediverse software.
                self.instance.SetValue("")
        elif net == "bluesky":
            self.signin_btn.SetLabel("Open app &password page")
            self.signin_btn.Enable(True)
            self.instance.SetValue("bsky.social")
        elif net == "lemmy":
            # Read via the public instance URL; no browser sign-in step yet.
            self.signin_btn.SetLabel("Sign in with &browser")
            self.signin_btn.Enable(False)
            if self.instance.GetValue() in ("bsky.social", *INSTANCE_PRESETS):
                self.instance.SetValue("")
        else:
            self.signin_btn.SetLabel("Sign in with &browser")
            self.signin_btn.Enable(False)
        self.Layout()

    # -- OAuth flow -----------------------------------------------------------

    def _on_signin(self, _e) -> None:
        net = self.network.GetStringSelection()
        if net == "bluesky":
            webbrowser.open(_BLUESKY_APP_PASSWORDS_URL)
            self._set_status(
                "Opened Bluesky app passwords. Create one and paste it below with your handle."
            )
            return
        if net not in _OAUTH_NETWORKS:
            self._set_status("This network needs no browser sign-in.")
            return
        instance = self.instance.GetValue().strip()
        if not instance:
            self._set_status("Enter your server first.")
            return
        self._set_status(f"Registering with {instance}...")
        wx.SafeYield(self)
        try:
            client_id, client_secret = oauth.register_app(instance, self._frame.data_dir)
            url = oauth.auth_url(instance, client_id, client_secret)
        except Exception as exc:  # noqa: BLE001 - report any server/client failure
            self._set_status(f"Sign-in could not start: {exc}")
            return
        self._oauth = (instance, client_id, client_secret)
        webbrowser.open(url)
        self.code.Enable(True)
        self.finish_btn.Enable(True)
        self.code.SetFocus()
        self._set_status(
            "Browser opened. Approve access, copy the code it shows, paste it in "
            "the Authorization code field, and choose Finish sign-in."
        )

    def _on_finish(self, _e) -> None:
        if not self._oauth:
            self._set_status("Choose Sign in with browser first.")
            return
        code = self.code.GetValue().strip()
        if not code:
            self._set_status("Paste the authorization code from the browser.")
            return
        instance, client_id, client_secret = self._oauth
        self._set_status("Exchanging the code for an access token...")
        wx.SafeYield(self)
        try:
            self._token = oauth.exchange_code(instance, client_id, client_secret, code)
        except Exception as exc:  # noqa: BLE001 - surface auth failures to the user
            self._set_status(f"Could not get a token: {exc}")
            return
        self._set_status(
            "Signed in. Choose Verify connection to test it, or OK to add the account."
        )

    def _on_verify(self, _e) -> None:
        """Test the credential against the live network without persisting it."""
        net = self.network.GetStringSelection()
        if net == "mock":
            self._set_status("Mock network needs no credential.")
            return
        secret = self._effective_secret()
        # Lemmy reads from its public instance, so a credential is optional here.
        if net == "lemmy":
            if not self.instance.GetValue().strip():
                self._set_status("Enter your Lemmy instance first.")
                return
        elif not secret:
            self._set_status("Sign in, or paste a token / app password first.")
            return
        if net == "bluesky" and not self.handle.GetValue().strip():
            self._set_status("Bluesky needs your handle to sign in.")
            return
        tmp = InMemoryCredentialStore()
        acct = self._temp_account()
        if secret:
            tmp.store(net, acct.account_id, secret)
        self._set_status("Connecting...")
        wx.SafeYield(self)
        try:
            adapter = adapter_for(acct, tmp)
            items = adapter.home_timeline(limit=1)
            self._set_status(
                f"Connected to {net}. Fetched {len(items)} post(s). Choose OK to add the account."
            )
        except AdapterError as exc:
            self._set_status(f"Could not connect: {exc}")
        except Exception as exc:  # noqa: BLE001 - surface any client error to the user
            self._set_status(f"Connection error: {exc}")

    def run_and_apply(self, frame) -> None:
        net = self.network.GetStringSelection()
        if show_modal_dialog(self, self.GetTitle()) == wx.ID_OK and (
            self.handle.GetValue().strip() or self.instance.GetValue().strip()
        ):
            acct = self._temp_account()
            frame.store.put_account(acct)
            frame.caps.seed_from_network(acct.account_id, acct.network)
            secret = self._effective_secret()
            if secret and net != "mock":
                try:
                    frame.credentials.store(acct.network, acct.account_id, secret)
                    frame.announcer.say(
                        f"Added {acct.label}; credential stored securely. Press F5 to refresh.",
                        "normal",
                    )
                except Exception:
                    frame.announcer.say(
                        f"Added {acct.label}; could not store the credential.", "normal"
                    )
            else:
                frame.announcer.say(f"Added {acct.label}.", "normal")
        self.Destroy()


class PreferencesDialog(wx.Dialog):
    """Accessibility preferences (PRD 28.5)."""

    def __init__(self, parent, settings):
        super().__init__(parent, title="Preferences")
        self._settings = settings
        sizer = wx.BoxSizer(wx.VERTICAL)
        sizer.Add(wx.StaticText(self, label="Announcement verbosity:"), 0, wx.ALL, 6)
        self.verbosity = wx.Choice(self, choices=["minimal", "normal", "verbose"])
        self.verbosity.SetHelpText("Choose how much feedback Social announces.")
        self.verbosity.SetName("Verbosity")
        self.verbosity.SetStringSelection(settings.verbosity)
        sizer.Add(self.verbosity, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 6)
        self.high_contrast = wx.CheckBox(self, label="High contrast")
        self.high_contrast.SetValue(settings.high_contrast)
        self.high_contrast.SetHelpText(
            "Draws Quill Social in strong, high-contrast colors that are easier to see."
        )
        sizer.Add(self.high_contrast, 0, wx.ALL, 6)
        self.speak_network = wx.CheckBox(self, label="Speak network on each row")
        self.speak_network.SetValue(settings.speak_network_prefix)
        self.speak_network.SetHelpText(
            "Starts each timeline row with the network it came from, such as Mastodon "
            "or Bluesky. Clear it to hear the post sooner when you follow one network."
        )
        sizer.Add(self.speak_network, 0, wx.ALL, 6)
        self.speak_engagement = wx.CheckBox(self, label="Speak engagement counts on each row")
        self.speak_engagement.SetValue(settings.speak_engagement)
        self.speak_engagement.SetHelpText(
            "Adds the reply, boost and like counts to each timeline row. Clear it for "
            "shorter rows; the counts stay available in the post's details."
        )
        sizer.Add(self.speak_engagement, 0, wx.ALL, 6)
        sizer.Add(self.CreateButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALIGN_RIGHT | wx.ALL, 8)
        self.SetSizerAndFit(sizer)
        apply_modal_ids(self, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)

    def run_and_apply(self, frame) -> None:
        if show_modal_dialog(self, self.GetTitle()) == wx.ID_OK:
            self._settings.verbosity = self.verbosity.GetStringSelection()
            self._settings.high_contrast = self.high_contrast.GetValue()
            self._settings.speak_network_prefix = self.speak_network.GetValue()
            self._settings.speak_engagement = self.speak_engagement.GetValue()
            a11y_mod.save(frame.data_dir, self._settings)
            frame.announcer.set_verbosity(self._settings.verbosity)
            a11y_mod.apply_to_frame(frame, self._settings)
            frame._render_list(keep_selection=True)
            frame.announcer.say("Preferences saved.", "normal")
        self.Destroy()
