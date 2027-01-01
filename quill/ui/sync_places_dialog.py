"""**Carry My Place Between Machines...** -- the setup, in one window.

Three things to decide and one button that does the work: a folder both machines
can see, a recovery phrase, and a name for this machine. Then Sync Now.

The window is built around the one question that makes or breaks this feature:
**is this the first machine, or the second?** Getting that wrong is the failure
that loses data -- setting up a fresh vault over a folder that already has one
orphans every record already in it -- so the window answers the question
*itself*, by looking at the folder, and says which case it is in. Choosing a
folder that is already set up switches the phrase field from *"here is your new
phrase, write it down"* to *"type the phrase from your other machine"*, and the
button changes with it.

**The phrase is spoken once, on request, and never again.** *Read My Phrase
Aloud* says it a word at a time with numbers, which is what somebody writing it
down needs. It is stored in the platform credential store like every other
secret, never in a settings file.

**What gets shared is three switches, not one.** They carry genuinely
different exposure, so collapsing them would be a lie about what the folder
learns. The encrypted half is QUILL to QUILL and needs the phrase. The plain
half writes a published ``listening-places/1`` file that another app -- Earshot
on a phone -- reads and writes, and it needs **no phrase at all**: gating it
behind encryption would mean a feature nobody can set up, which syncs nothing.
Names are a third switch because the ids in that file are hashed and the names
are not.

**Sync runs off the UI thread**, and its report is a sentence: what came back,
what went out, and whether two machines disagreed about a place.
"""

from __future__ import annotations

import threading
from collections.abc import Callable
from pathlib import Path
from typing import Any

from quill.core.sync import recovery_phrase, vault_file
from quill.core.sync.listening_places import new_device_id as _new_device_id
from quill.core.sync.places_config import PlacesConfig, default_device_name
from quill.ui.accessible_group import describe_group
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size
from quill.ui.spoken_name import set_spoken_name
from quill.ui.sync_unfollow_review import review_unfollows


def _start_io(work: Callable[[], None]) -> None:
    threading.Thread(
        target=work, daemon=True
    ).start()  # GATE-40-OK: one folder query or manual sync, posts via CallAfter.


TITLE = "Carry My Place Between Machines"

#: What the window says about a folder nobody has synced to yet.
NEW_VAULT_HEADING = (
    "This folder is not set up yet. QUILL will make a recovery phrase for it -- "
    "write it down, because it is the only way to add another machine."
)

#: And one that already has a vault: the second machine's case.
JOIN_VAULT_HEADING = (
    "This folder is already set up. Type the recovery phrase from your other machine to join it."
)


#: Sync Places' choices for what another device may change (ear.md 6.9): the
#: stored value, then the words the listener hears.
_FOLLOW_NEW = (("follow", "Follow them here too"), ("suggest", "Tell me, and let me choose"))
_UNFOLLOWS = (("remove", "Unfollow them here too"), ("keep", "Keep following them here"))


def _index_of(options: tuple[tuple[str, str], ...], value: str) -> int:
    return next((i for i, (stored, _w) in enumerate(options) if stored == value), 0)


class SyncPlacesDialog:
    """Set up (or join) a shared folder, and sync on demand."""

    def __init__(
        self,
        parent: Any,
        *,
        config: PlacesConfig,
        on_save: Callable[[PlacesConfig, str], None] | None = None,
        prepare_sync: Callable[[PlacesConfig, str], Callable[[], Callable[[], str]]] | None = None,
        announce: Callable[[str], None] | None = None,
        show_modal_dialog: Callable[[Any, str], int] | None = None,
        pick_folder: Callable[[], str] | None = None,
        phrase: str = "",
        allow_collections: bool = False,
    ) -> None:
        import wx

        self._wx = wx
        self._config = config
        self._on_save = on_save
        self._prepare_sync = prepare_sync
        self._closed = self._syncing = False
        self._probe: Any = None
        self._announce = announce or (lambda _m: None)
        self._show_modal_dialog = show_modal_dialog
        self._pick_folder = pick_folder

        self._dialog = wx.Dialog(
            parent, title=TITLE, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        root = wx.BoxSizer(wx.VERTICAL)

        self._heading = wx.StaticText(self._dialog, label="")
        root.Add(self._heading, 0, wx.ALL | wx.EXPAND, 10)

        self._enabled = wx.CheckBox(self._dialog, label="&Carry my place between machines")
        self._enabled.SetName(
            "Send where you got to in a book, an episode or a recording to a shared folder"
        )
        self._enabled.SetValue(config.enabled)
        root.Add(self._enabled, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        root.Add(wx.StaticText(self._dialog, label="Shared &folder:"), 0, wx.LEFT | wx.RIGHT, 10)
        folder_row = wx.BoxSizer(wx.HORIZONTAL)
        self._folder = wx.TextCtrl(self._dialog, value=config.remote_dir)
        self._folder.SetName("A folder both machines can see, such as one inside OneDrive")
        folder_row.Add(self._folder, 1, wx.RIGHT, 6)
        self._browse_btn = wx.Button(self._dialog, label="&Browse...")
        folder_row.Add(self._browse_btn, 0)
        root.Add(folder_row, 0, wx.EXPAND | wx.ALL, 10)

        root.Add(wx.StaticText(self._dialog, label="&Recovery phrase:"), 0, wx.LEFT | wx.RIGHT, 10)
        self._phrase = wx.TextCtrl(self._dialog, value=phrase)
        self._phrase.SetName("Eight words that unlock the shared folder")
        root.Add(self._phrase, 0, wx.EXPAND | wx.ALL, 10)

        phrase_row = wx.BoxSizer(wx.HORIZONTAL)
        self._make_btn = wx.Button(self._dialog, label="&Make a New Phrase")
        self._speak_btn = wx.Button(self._dialog, label="Read My Phrase A&loud")
        phrase_row.Add(self._make_btn, 0, wx.RIGHT, 6)
        phrase_row.Add(self._speak_btn, 0)
        root.Add(phrase_row, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        root.Add(
            wx.StaticText(self._dialog, label="Name for &this machine:"), 0, wx.LEFT | wx.RIGHT, 10
        )
        self._device = wx.TextCtrl(self._dialog, value=config.device or default_device_name())
        self._device.SetName("Shown in the sync history so you can tell the machines apart")
        root.Add(self._device, 0, wx.EXPAND | wx.ALL, 10)

        self._on_stop = wx.CheckBox(self._dialog, label="Sync when playback &stops, as well")
        self._on_stop.SetName("Otherwise syncing happens only when you ask for it")
        self._on_stop.SetValue(config.sync_on_stop)
        root.Add(self._on_stop, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        shared = wx.StaticBoxSizer(wx.VERTICAL, self._dialog, "What goes in that folder")
        self._encrypted = wx.CheckBox(
            shared.GetStaticBox(), label="&Encrypted, for my other QUILL machines"
        )
        self._encrypted.SetName(
            "Locked with your recovery phrase. Only a machine that has the phrase "
            "can read it, and the folder's provider learns nothing but sizes."
        )
        self._encrypted.SetValue(config.encrypted)
        shared.Add(self._encrypted, 0, wx.ALL, 6)

        self._interchange = wx.CheckBox(
            shared.GetStaticBox(), label="A &plain file other apps can read"
        )
        self._interchange.SetName(
            "Writes a Listening Places file other podcast apps understand, so your "
            "place follows you to a phone as well as to another computer. It needs "
            "no recovery phrase. Every id in it is hashed, so anybody who can see "
            "the folder learns how much you listen and when, but not to what."
        )
        self._interchange.SetValue(config.interchange)
        shared.Add(self._interchange, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)

        self._labels = wx.CheckBox(shared.GetStaticBox(), label="Include episode and file &names")
        self._labels.SetName(
            'With this off, a message says "an episode" instead of naming it, and '
            "anybody who can see the folder learns less about what you listen to."
        )
        self._labels.SetValue(config.include_labels)
        shared.Add(self._labels, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)

        self._subscriptions = wx.CheckBox(
            shared.GetStaticBox(), label="Also share the podcasts I follo&w"
        )
        self._subscriptions.SetHelpText(
            "Adds the podcasts you follow to the plain file, so following or unfollowing a "
            "podcast on one device can do the same on the others; the choices below say how "
            "much. Anybody who can see the folder can read the list. Private feeds, ones with a "
            "sign-in or a key in their address, never go in it. Unfollowing elsewhere never "
            "deletes episodes or downloads here, and every podcast added or removed is named "
            "when you sync."
        )
        self._subscriptions.SetValue(config.share_subscriptions)
        shared.Add(self._subscriptions, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)
        self._build_subscription_rules(shared, config)
        self._collections = self._collection_conflicts = self._guarded_memberships = None
        if allow_collections:
            self._collections = wx.CheckBox(
                shared.GetStaticBox(), label="S&hare the podcast lists I follow"
            )
            self._collections.SetHelpText(
                "Sync Now shares the public addresses of the podcast collections you follow, "
                "with their names, folders and pins. Anyone who can open the folder can read "
                "them. Nothing is followed for you, and no private address or audio is shared."
            )
            self._collections.SetValue(config.share_collections)
            shared.Add(self._collections, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)
            from quill.ui.podcasts.collection_membership import enabled as membership_enabled

            if membership_enabled():
                self._guarded_memberships = wx.CheckBox(
                    shared.GetStaticBox(), label="Share my collection podcasts"
                )
                self._guarded_memberships.SetHelpText(
                    "Sync Now shares the public addresses and titles of the podcasts you follow "
                    "from a collection. Your other devices list them, and Refresh Feed there "
                    "fetches the episodes. Unfollowing on one device unfollows on the others, "
                    "but each keeps its own places and downloaded audio. Anyone who can open "
                    "the folder can read the list."
                )
                self._guarded_memberships.SetValue(config.share_guarded_memberships)
                shared.Add(self._guarded_memberships, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)
            self._collection_conflicts = wx.CheckBox(
                shared.GetStaticBox(), label="Keep this computer's changes if devices disa&gree"
            )
            self._collection_conflicts.SetHelpText(
                "For the next Sync Now only. When your podcast lists or collection podcasts "
                "were changed differently on two devices, keep what this computer has. Leave "
                "unchecked to stop without changing either one. Check both devices before "
                "choosing this."
            )
            shared.Add(self._collection_conflicts, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)
        describe_group(
            shared,
            self._encrypted,
            self._interchange,
            self._labels,
            self._subscriptions,
            self._follow_new,
            self._unfollows,
            self._collections,
            self._guarded_memberships,
            self._collection_conflicts,
        )
        root.Add(shared, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        self._status = wx.TextCtrl(
            self._dialog,
            style=wx.TE_MULTILINE | wx.TE_READONLY,
            size=dip_size(self._dialog, -1, 60),
        )
        self._status.SetName("What happened")
        set_spoken_name(self._status, "What happened")
        self._status.SetValue(config.describe())
        root.Add(self._status, 0, wx.EXPAND | wx.ALL, 10)

        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self._sync_btn = wx.Button(self._dialog, label="S&ync Now")
        buttons.Add(self._sync_btn, 0, wx.RIGHT, 6)
        buttons.Add(wx.Button(self._dialog, wx.ID_OK, "Sa&ve"), 0, wx.RIGHT, 6)
        buttons.Add(wx.Button(self._dialog, wx.ID_CANCEL, "Cl&ose"), 0)
        root.Add(buttons, 0, wx.ALL, 10)

        self._dialog.SetSizer(root)
        self._dialog.SetMinSize(dip_size(self._dialog, 640, 520))
        self._dialog.Fit()
        apply_modal_ids(self._dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)

        self._browse_btn.Bind(wx.EVT_BUTTON, lambda _e: self.browse())
        self._make_btn.Bind(wx.EVT_BUTTON, lambda _e: self.make_phrase())
        self._speak_btn.Bind(wx.EVT_BUTTON, lambda _e: self.speak_phrase())
        self._sync_btn.Bind(wx.EVT_BUTTON, lambda _e: self.sync())
        self._folder.Bind(wx.EVT_TEXT, lambda _e: self._sync_heading())
        self._dialog.Bind(wx.EVT_BUTTON, self._on_save_clicked, id=wx.ID_OK)
        self._sync_heading()
        self._enabled.SetFocus()

    @property
    def dialog(self) -> Any:
        return self._dialog

    def _set_status(self, text: str) -> None:
        self._status.SetValue(text)
        self._announce(text)

    def _sync_heading(self) -> None:
        """Say whether this is the first machine or the second.

        Answered by looking at the folder rather than asking, because getting it
        wrong is the failure that loses data, and somebody who has to decide has
        to already understand the thing they are setting up.
        """
        folder = self._folder.GetValue().strip()
        if self._probe is not None:
            self._probe.Stop()
            self._probe = None
        token = self._probe_token = object()

        def apply(joining: bool | None) -> None:
            if (
                self._closed
                or token is not self._probe_token
                or folder != self._folder.GetValue().strip()
            ):
                return
            if joining is None:
                self._set_status("Could not check this folder. Choose an accessible folder.")
                return
            self._heading.SetLabel(JOIN_VAULT_HEADING if joining else NEW_VAULT_HEADING)
            self._make_btn.Enable(not joining)
            self._dialog.Layout()

        if not folder:
            apply(False)
            return
        self._make_btn.Enable(False)
        self._heading.SetLabel("Checking the folder...")

        def probe() -> None:
            try:
                joining: bool | None = vault_file.exists(folder)
            except OSError:
                joining = None
            self._wx.CallAfter(apply, joining)

        self._probe = self._wx.CallLater(350, lambda: _start_io(probe))

    def config(self) -> PlacesConfig:
        """What the fields currently say, as a config record."""
        interchange = bool(self._interchange.GetValue())
        return PlacesConfig(
            enabled=bool(self._enabled.GetValue()),
            remote_dir=self._folder.GetValue().strip(),
            device=self._device.GetValue().strip() or default_device_name(),
            has_phrase=bool(recovery_phrase.normalise(self._phrase.GetValue())),
            sync_on_stop=bool(self._on_stop.GetValue()),
            encrypted=bool(self._encrypted.GetValue()),
            interchange=interchange,
            # Minted here, once, the first time the plain half is switched on:
            # it names this device's file in a folder other people may see, so
            # it is random rather than the machine's name, and it must not
            # change afterwards or this device starts leaving a second file
            # behind on every sync.
            device_id=self._config.device_id or (_new_device_id() if interchange else ""),
            include_labels=bool(self._labels.GetValue()),
            share_subscriptions=bool(self._subscriptions.GetValue()),
            share_collections=(
                self._config.share_collections
                if self._collections is None
                else bool(self._collections.GetValue())
            ),
            share_guarded_memberships=(
                self._config.share_guarded_memberships
                if self._guarded_memberships is None
                else bool(self._guarded_memberships.GetValue())
            ),
            collection_conflicts_keep_local=(
                self._collection_conflicts is not None
                and bool(self._collection_conflicts.GetValue())
            ),
            sub_follow_new=_FOLLOW_NEW[max(0, self._follow_new.GetSelection())][0],
            sub_unfollows=_UNFOLLOWS[max(0, self._unfollows.GetSelection())][0],
            sync_folders=bool(self._folders.GetValue()),
            sync_speed=bool(self._speed.GetValue()),
            new_podcasts_sync=bool(self._new_share.GetValue()),
            # Chosen podcast by podcast in Settings for This Podcast; kept as is.
            local_only=list(self._config.local_only),
            share_anyway=list(self._config.share_anyway),
        )

    def _build_subscription_rules(self, sizer: Any, config: PlacesConfig) -> None:
        """What another device may change here, when podcasts are shared (ear.md 6.9)."""
        wx = self._wx
        # Every control the group lays out is a child of its box. One made on the
        # dialog instead stops the whole window opening (wx raises in Fit).
        box = sizer.GetStaticBox()
        follow_label = wx.StaticText(box, label="Podcasts followed on &another device:")
        self._follow_new = wx.Choice(box, choices=[words for _v, words in _FOLLOW_NEW])
        set_spoken_name(self._follow_new, "Podcasts followed on another device")
        self._follow_new.SetHelpText(
            "Follow them here too adds a podcast you follow on your phone or another computer. "
            "Tell me, and let me choose names it once after a sync and leaves it for you to add."
        )
        self._follow_new.SetSelection(_index_of(_FOLLOW_NEW, config.sub_follow_new))
        unfollow_label = wx.StaticText(box, label="Podcasts &unfollowed on another device:")
        self._unfollows = wx.Choice(box, choices=[words for _v, words in _UNFOLLOWS])
        set_spoken_name(self._unfollows, "Podcasts unfollowed on another device")
        self._unfollows.SetHelpText(
            "Unfollow them here too removes the subscription only; episodes, downloads and "
            "history stay. Keep following them here names it once and changes nothing."
        )
        self._unfollows.SetSelection(_index_of(_UNFOLLOWS, config.sub_unfollows))
        self._folders = wx.CheckBox(
            box, label="Share fol&ders, and which folder each podcast is in"
        )
        self._folders.SetHelpText(
            "With this off, your folders stay on this device, and folders another device "
            "shares are left as they are, never removed."
        )
        self._folders.SetValue(config.sync_folders)
        self._speed = wx.CheckBox(box, label="&Keep each podcast's playback speed the same")
        self._speed.SetHelpText(
            "A podcast's own speed, set in Settings for This Podcast, follows you between "
            "devices. Your general speed is never changed."
        )
        self._speed.SetValue(config.sync_speed)
        self._new_share = wx.CheckBox(box, label="Shar&ing includes podcasts I follow from now on")
        self._new_share.SetHelpText(
            "With this off, each podcast you follow on this device from now on starts as "
            "kept on this device only; you can change that in its own settings. Podcasts "
            "you already follow keep their choice. Feeds with a sign-in always stay here."
        )
        self._new_share.SetValue(config.new_podcasts_sync)
        describe_group(box, self._folders, self._speed, self._new_share)
        for label, control in ((follow_label, self._follow_new), (unfollow_label, self._unfollows)):
            row = wx.BoxSizer(wx.HORIZONTAL)
            row.Add(label, 0, wx.ALIGN_CENTER_VERTICAL | wx.RIGHT, 6)
            row.Add(control, 1)
            sizer.Add(row, 0, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)
        sizer.Add(self._folders, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)
        sizer.Add(self._speed, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)
        sizer.Add(self._new_share, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 6)
        self._rule_controls = (
            follow_label,
            self._follow_new,
            unfollow_label,
            self._unfollows,
            self._folders,
            self._speed,
            self._new_share,
        )
        self._subscriptions.Bind(wx.EVT_CHECKBOX, lambda _e: self._enable_rules())
        self._enable_rules()

    def _enable_rules(self) -> None:
        """The rules mean something only while podcasts are being shared."""
        on = bool(self._subscriptions.GetValue())
        for control in self._rule_controls:
            control.Enable(on)

    def browse(self) -> str:
        """Choose the shared folder."""
        wx = self._wx
        if self._pick_folder is not None:
            chosen = self._pick_folder()
        else:
            with wx.DirDialog(  # dialog_button_contract: exempt
                self._dialog, "Choose a folder both machines can see"
            ) as dialog:
                chosen = dialog.GetPath() if dialog.ShowModal() == wx.ID_OK else ""
        if chosen:
            self._folder.SetValue(chosen)
            self._sync_heading()
        return chosen

    def make_phrase(self) -> str:
        """Generate a phrase, put it in the field, and say to write it down."""
        phrase = recovery_phrase.generate()
        self._phrase.SetValue(phrase)
        self._set_status(
            "A new recovery phrase is in the box. Write it down now: it is the "
            "only way to add another machine, and QUILL cannot recover it for you."
        )
        return phrase

    def speak_phrase(self) -> bool:
        """Read the phrase back, numbered, one word at a time."""
        phrase = self._phrase.GetValue().strip()
        if not phrase:
            self._set_status("There is no recovery phrase to read yet.")
            return False
        self._announce(recovery_phrase.spoken(phrase))
        return True

    def _validate(self, *, check_folder: bool = True) -> str:
        """Everything wrong with the form, as one sentence, or ""."""
        config = self.config()
        if not config.enabled:
            return ""
        if not config.remote_dir:
            return "Choose a folder both machines can see first."
        if check_folder and not Path(config.remote_dir).is_dir():
            return "That folder does not exist. Choose one both machines can see."
        if (
            not config.encrypted
            and not config.interchange
            and not config.share_collections
            and not (self._guarded_memberships is not None and config.share_guarded_memberships)
        ):
            return "Choose at least one thing to put in that folder."
        # A phrase is the key to the encrypted half and is meaningless to the
        # plain one, so it is only required when the encrypted half is wanted.
        if not config.encrypted:
            return ""
        return recovery_phrase.describe_problem(self._phrase.GetValue())

    def _on_save_clicked(self, event: Any) -> None:
        if self._syncing:
            self._set_status("Wait for Sync Now to finish before saving.")
            return
        problem = self._validate()
        if problem:
            # Never closes on a form that would not work: saving a half-set-up
            # sync means finding out at the next sync, somewhere else.
            self._set_status(problem)
            return
        if self._on_save is not None:
            self._on_save(self.config(), recovery_phrase.normalise(self._phrase.GetValue()))
        event.Skip()

    def sync(self) -> bool:
        """Run one sync now and report what it did."""
        if self._syncing:
            return False
        problem = self._validate(check_folder=False)
        if problem:
            self._set_status(problem)
            return False
        if self._prepare_sync is None:
            self._set_status("Syncing is not available here.")
            return False
        config = self.config()
        if not config.enabled:
            self._set_status("Turn on carrying your place first.")
            return False
        work = self._prepare_sync(config, recovery_phrase.normalise(self._phrase.GetValue()))
        self._syncing = True
        self._sync_btn.Enable(False)
        self._set_status("Syncing...")

        def done(finish: Callable[[], str]) -> None:
            self._syncing = False
            self._config.device_id = config.device_id
            self._config.local_only = list(config.local_only)
            if self._closed:
                return
            self._sync_btn.Enable(True)
            conflicts = getattr(self, "_collection_conflicts", None)
            if conflicts is not None:
                conflicts.SetValue(False)
            self._set_status(finish())
            self._sync_heading()
            shares = config.interchange and config.share_subscriptions
            if shares and review_unfollows(
                self._dialog, announce=self._set_status, show_modal=self._show_modal_dialog
            ):
                self.sync()  # acts on the answer, and says what it did

        def run() -> None:
            try:
                if not Path(config.remote_dir).is_dir():
                    self._wx.CallAfter(
                        done,
                        lambda: "That folder does not exist. Choose one both machines can see.",
                    )
                    return
                result = work()
            except Exception:
                self._wx.CallAfter(
                    done,
                    lambda: "Sync did not finish. Check the shared folder before trying again.",
                )
                return
            self._wx.CallAfter(done, result)

        _start_io(run)
        return True

    def show(self) -> int:
        """Show the window, and always destroy it afterwards (A11Y-4)."""
        try:
            if self._show_modal_dialog is not None:
                return int(self._show_modal_dialog(self._dialog, TITLE))
            return int(self._dialog.ShowModal())  # dialog_button_contract: exempt
        finally:
            self._closed = True
            if self._probe is not None:
                self._probe.Stop()
            self._dialog.Destroy()
