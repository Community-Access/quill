"""Accessible named scanner profile management for QUILL Scan."""

from dataclasses import replace
from pathlib import Path
from uuid import uuid4

import wx

from quill.io.scanning.book_split import split_book_spread
from quill.io.scanning.document import ScanPage
from quill.io.scanning.scanner_profiles import (
    KINDS,
    SIDES,
    SPLITS,
    TASKS,
    ScannerProfile,
    builtin_profiles,
    copy_profile,
    delete_profile,
    load_profiles,
    rename_profile,
    restore_builtin_profiles,
    save_profile,
)
from quill.ui.dialog_contract import apply_modal_ids, show_message_box, show_modal_dialog


class ScanProfileCommands:
    def profile_folder(self) -> Path:
        return Path(self.settings_path).with_name("scanner-profiles")

    def manage_scanner_profiles(self):
        if self.busy:
            self.say("Finish the current operation before managing scanner profiles.")
            return
        folder = self.profile_folder()
        profiles = list(load_profiles(folder))
        if not profiles:
            profiles = list(builtin_profiles())
            for profile in profiles:
                save_profile(folder, profile)
        names = [profile.name for profile in profiles]
        with wx.Dialog(self, title="Scanner profiles") as dialog:
            panel = wx.Panel(dialog)
            layout = wx.BoxSizer(wx.VERTICAL)
            layout.Add(wx.StaticText(panel, label="Named profiles"), 0, wx.ALL, 8)
            listbox = wx.ListBox(panel, choices=names, name="Scanner profiles")
            listbox.SetHelpText(
                "Choose a profile, then edit, copy, delete or use it with the scanner buttons."
            )
            layout.Add(listbox, 1, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
            buttons = wx.BoxSizer(wx.HORIZONTAL)
            save = wx.Button(panel, label="Save current as new")
            copy = wx.Button(panel, label="Copy")
            rename = wx.Button(panel, label="Rename")
            edit = wx.Button(panel, label="Edit")
            delete = wx.Button(panel, label="Delete")
            run = wx.Button(panel, label="Use selected profile")
            restore = wx.Button(panel, label="Restore built-in profiles")
            close = wx.Button(panel, wx.ID_CLOSE, label="Close")
            for button in (save, copy, rename, edit, delete, run, restore, close):
                buttons.Add(button, 0, wx.RIGHT, 6)
            save.SetHelpText("Save the selected scanner and current choices as a new profile.")
            copy.SetHelpText("Make a separate copy of the selected profile.")
            rename.SetHelpText("Change the selected profile's name.")
            edit.SetHelpText("Edit the selected profile's acquisition and recognition choices.")
            delete.SetHelpText("Delete the selected profile; no scanner or document changes.")
            run.SetHelpText("Start acquisition with the selected profile.")
            restore.SetHelpText("Restore built-in profile defaults and keep your own profiles.")
            close.SetHelpText("Close the profiles and return to Scan. Changes are already saved.")
            layout.Add(buttons, 0, wx.ALL, 8)
            apply_modal_ids(dialog, cancel_id=wx.ID_CLOSE)
            panel.SetSizer(layout)
            outer = wx.BoxSizer(wx.VERTICAL)
            outer.Add(panel, 1, wx.EXPAND)
            dialog.SetSizerAndFit(outer)
            dialog.SetMinSize(dialog.FromDIP((620, 420)))
            listbox.SetFocus()

            def _selected():
                selection = listbox.GetSelection()
                copy.Enable(selection != wx.NOT_FOUND)
                rename.Enable(selection != wx.NOT_FOUND)
                edit.Enable(selection != wx.NOT_FOUND)
                delete.Enable(selection != wx.NOT_FOUND)
                run.Enable(selection != wx.NOT_FOUND)

            listbox.Bind(wx.EVT_LISTBOX, lambda _event: _selected())
            _selected()

            def save_current(_event):
                index = self.scanners.GetSelection()
                if index < 0:
                    self.say("Choose a scanner before saving a profile.")
                    return
                name_dialog = wx.TextEntryDialog(dialog, "Profile name:", "Save scanner profile")
                try:
                    if show_modal_dialog(name_dialog, "Save scanner profile") != wx.ID_OK:
                        return
                    name = name_dialog.GetValue().strip()
                finally:
                    name_dialog.Destroy()
                if not name:
                    self.say("Profile name cannot be empty.")
                    return
                device, source = self.devices[index][1:]
                profile = ScannerProfile(
                    name=name,
                    device=device,
                    source=source,
                    dpi=300,
                    color="gray",
                    duplex=False,
                    timeout=90,
                    countdown=10,
                    skip_blank=self.options.skip_blank,
                    read_ready=self.options.read_after_scan,
                    deferred_ocr=not self.options.read_after_scan,
                )
                try:
                    save_profile(folder, profile)
                except (OSError, ValueError) as error:
                    show_message_box(
                        str(error), "Could not save profile", wx.OK | wx.ICON_ERROR, dialog
                    )
                    return
                listbox.Append(name)
                listbox.SetSelection(listbox.GetCount() - 1)
                profiles.append(profile)
                _selected()
                self.say(f"Saved scanner profile {name}.")

            def copy_selected(_event):
                selection = listbox.GetSelection()
                if selection == wx.NOT_FOUND:
                    return
                original = profiles[selection]
                name_dialog = wx.TextEntryDialog(
                    dialog, "New copied profile name:", "Copy scanner profile"
                )
                try:
                    if show_modal_dialog(name_dialog, "Copy scanner profile") != wx.ID_OK:
                        return
                    name = name_dialog.GetValue().strip()
                finally:
                    name_dialog.Destroy()
                try:
                    copied = copy_profile(original, name)
                    save_profile(folder, copied)
                except (OSError, ValueError) as error:
                    show_message_box(
                        str(error), "Could not copy profile", wx.OK | wx.ICON_ERROR, dialog
                    )
                    return
                listbox.Append(name)
                listbox.SetSelection(listbox.GetCount() - 1)
                profiles.append(copied)
                _selected()
                self.say(f"Copied scanner profile as {name}.")

            def rename_selected(_event):
                selection = listbox.GetSelection()
                if selection == wx.NOT_FOUND:
                    return
                original = profiles[selection]
                name_dialog = wx.TextEntryDialog(
                    dialog, "New profile name:", "Rename scanner profile"
                )
                try:
                    if show_modal_dialog(name_dialog, "Rename scanner profile") != wx.ID_OK:
                        return
                    name = name_dialog.GetValue().strip()
                finally:
                    name_dialog.Destroy()
                try:
                    renamed = rename_profile(folder, original, name)
                except (OSError, ValueError) as error:
                    show_message_box(
                        str(error), "Could not rename profile", wx.OK | wx.ICON_ERROR, dialog
                    )
                    return
                listbox.SetString(selection, name)
                profiles[selection] = renamed
                _selected()
                self.say(f"Renamed scanner profile to {name}.")

            def edit_selected(_event):
                selection = listbox.GetSelection()
                if selection == wx.NOT_FOUND:
                    return
                edited = self._edit_scanner_profile(dialog, profiles[selection])
                if edited is None:
                    return
                try:
                    save_profile(folder, edited)
                except (OSError, ValueError) as error:
                    show_message_box(
                        str(error), "Could not save profile", wx.OK | wx.ICON_ERROR, dialog
                    )
                    return
                profiles[selection] = edited
                listbox.SetString(selection, edited.name)
                self.say(f"Scanner profile {edited.name} saved.")

            def delete_selected(_event):
                selection = listbox.GetSelection()
                if selection == wx.NOT_FOUND:
                    return
                name = profiles[selection].name
                answer = show_message_box(
                    f"Delete scanner profile {name}? The scanner itself is not changed.",
                    "Delete scanner profile",
                    wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                    dialog,
                )
                if answer != wx.YES:
                    return
                try:
                    deleted = delete_profile(folder, name)
                except OSError as error:
                    show_message_box(
                        str(error), "Could not delete profile", wx.OK | wx.ICON_ERROR, dialog
                    )
                    return
                if deleted:
                    listbox.Delete(selection)
                    profiles.pop(selection)
                    _selected()
                    self.say(f"Deleted scanner profile {name}.")

            def use_selected(_event):
                selection = listbox.GetSelection()
                if selection == wx.NOT_FOUND:
                    return
                profile = profiles[selection]
                dialog.EndModal(wx.ID_OK)
                wx.CallAfter(self.run_scanner_profile, profile)

            def restore_defaults(_event):
                answer = show_message_box(
                    "Restore the built-in scanner profiles? Your own profiles will be kept.",
                    "Restore built-in profiles",
                    wx.YES_NO | wx.NO_DEFAULT | wx.ICON_QUESTION,
                    dialog,
                )
                if answer != wx.YES:
                    return
                try:
                    restored = restore_builtin_profiles(folder)
                except OSError as error:
                    show_message_box(
                        str(error), "Could not restore profiles", wx.OK | wx.ICON_ERROR, dialog
                    )
                    return
                profiles[:] = list(restored)
                listbox.Set(profiles and [profile.name for profile in profiles])
                if profiles:
                    listbox.SetSelection(0)
                _selected()
                self.say("Built-in scanner profiles restored. Your own profiles were kept.")

            save.Bind(wx.EVT_BUTTON, save_current)
            copy.Bind(wx.EVT_BUTTON, copy_selected)
            rename.Bind(wx.EVT_BUTTON, rename_selected)
            edit.Bind(wx.EVT_BUTTON, edit_selected)
            delete.Bind(wx.EVT_BUTTON, delete_selected)
            run.Bind(wx.EVT_BUTTON, use_selected)
            restore.Bind(wx.EVT_BUTTON, restore_defaults)
            close.Bind(wx.EVT_BUTTON, lambda _event: dialog.EndModal(wx.ID_CLOSE))
            show_modal_dialog(dialog, "Scanner profiles")

    def _edit_scanner_profile(self, parent, profile: ScannerProfile) -> ScannerProfile | None:
        with wx.Dialog(parent, title=f"Edit scanner profile: {profile.name}") as dialog:
            panel = wx.ScrolledWindow(dialog)
            panel.SetScrollRate(0, 20)
            root = wx.BoxSizer(wx.VERTICAL)
            grid = wx.FlexGridSizer(cols=2, vgap=6, hgap=8)
            grid.AddGrowableCol(1, 1)
            controls: dict[str, wx.Control] = {}

            def text(label, *, key, value, help_text=""):
                grid.Add(wx.StaticText(panel, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
                control = wx.TextCtrl(panel, value=str(value), name=label)
                control.SetHelpText(help_text or f"Set this profile's {label.lower()}.")
                controls[key] = control
                grid.Add(control, 1, wx.EXPAND)

            def choice(label, *, key, values, selected, help_text=""):
                grid.Add(wx.StaticText(panel, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
                control = wx.Choice(panel, choices=list(values), name=label)
                control.SetSelection(
                    max(0, list(values).index(selected) if selected in values else 0)
                )
                control.SetHelpText(help_text or f"Choose this profile's {label.lower()}.")
                controls[key] = control
                grid.Add(control, 1, wx.EXPAND)

            def checkbox(key, label, checked, help_text=""):
                control = wx.CheckBox(panel, label=label, name=label)
                control.SetValue(checked)
                control.SetHelpText(help_text or label)
                controls[key] = control
                root.Add(control, 0, wx.BOTTOM, 4)

            text("Profile name", key="name", value=profile.name)
            choice("Acquisition kind", key="kind", values=KINDS, selected=profile.kind)
            choice(
                "Resolution",
                key="dpi",
                values=("150", "200", "300", "400", "600"),
                selected=str(profile.dpi),
            )
            choice("Colour", key="color", values=("gray", "color", "bw"), selected=profile.color)
            choice("Book split", key="split", values=SPLITS, selected=profile.split)
            choice("Book sides", key="sides", values=SIDES, selected=profile.sides)
            choice(
                "Recognition task",
                key="task",
                values=TASKS,
                selected=profile.task,
                help_text=(
                    "What the pages are. Receipt and financial keep lines in order and "
                    "say a summary first; book and newspaper put two columns in reading "
                    "order and say no summary; photograph does neither; general follows "
                    "Scanning options."
                ),
            )
            text("Scanner device ID", key="device", value=profile.device)
            text("Scanner source ID", key="source", value=profile.source)
            text("Languages (comma-separated)", key="languages", value=", ".join(profile.languages))
            text("OCR model ID (blank follows current)", key="engine", value=profile.engine)
            text("Document category", key="category", value=profile.category)
            text("Scanner timeout seconds", key="timeout", value=profile.timeout)
            text("Timed countdown seconds", key="countdown", value=profile.countdown)
            root.Add(grid, 0, wx.EXPAND | wx.ALL, 10)
            checkbox("duplex", "Use native two-sided scanning", profile.duplex)
            checkbox(
                "manual_duplex", "Use manual front/back two-pass scanning", profile.manual_duplex
            )
            checkbox("countdown_sound", "Play timed countdown sounds", profile.countdown_sound)
            checkbox("right_to_left", "Read the right book page first", profile.right_to_left)
            checkbox("recognize", "Recognize captured pages", profile.recognize)
            checkbox(
                "wait_to_recognize",
                "Keep pages waiting until scanning ends",
                profile.wait_to_recognize,
            )
            checkbox("read", "Read the first completed page", profile.read)
            checkbox("move_cursor", "Move the reading position to new pages", profile.move_cursor)
            checkbox("denoise", "Remove image noise before recognition", profile.denoise)
            checkbox(
                "tables",
                "Detect and review tables",
                profile.tables,
                "After a page is read, say when it holds a table, and note it on the "
                "page, so Read, Review table can check its cells.",
            )
            checkbox(
                "remove_blank",
                "Flag and omit blank pages",
                profile.remove_blank,
                "When Skip pages that look blank is off, a page that looked blank is "
                "read anyway; if no text is found it is removed. Undo last arrangement "
                "brings it back.",
            )
            checkbox("skip_blank", "Skip pages that look blank", profile.skip_blank)
            checkbox(
                "searchable_pdf", "Offer a searchable PDF when complete", profile.searchable_pdf
            )
            panel.SetSizer(root)
            outer = wx.BoxSizer(wx.VERTICAL)
            outer.Add(panel, 1, wx.EXPAND)
            # The buttons belong to the dialog, so they go in its own sizer, below the
            # scrolled fields (wx asserts when a sizer holds another parent's windows).
            outer.Add(dialog.CreateButtonSizer(wx.OK | wx.CANCEL), 0, wx.EXPAND | wx.ALL, 10)
            dialog.SetSizer(outer)
            apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
            dialog.SetMinSize(dialog.FromDIP((700, 620)))
            controls["name"].SetFocus()
            if show_modal_dialog(dialog, f"Edit scanner profile: {profile.name}") != wx.ID_OK:
                return None

            def value(key: str) -> str:
                control = controls[key]
                if isinstance(control, wx.Choice):
                    return control.GetStringSelection()
                return control.GetValue()

            def checked(key: str) -> bool:
                return bool(controls[key].GetValue())

            try:
                languages = tuple(
                    item.strip() for item in value("languages").split(",") if item.strip()
                ) or ("eng",)
                return replace(
                    profile,
                    name=value("name").strip(),
                    kind=value("kind"),
                    dpi=int(value("dpi")),
                    color=value("color"),
                    split=value("split"),
                    sides=value("sides"),
                    task=value("task"),
                    device=value("device").strip(),
                    source=value("source").strip(),
                    languages=languages,
                    engine=value("engine").strip(),
                    category=value("category").strip(),
                    timeout=int(value("timeout")),
                    countdown=int(value("countdown")),
                    duplex=checked("duplex"),
                    manual_duplex=checked("manual_duplex"),
                    countdown_sound=checked("countdown_sound"),
                    right_to_left=checked("right_to_left"),
                    recognize=checked("recognize"),
                    wait_to_recognize=checked("wait_to_recognize"),
                    read=checked("read"),
                    move_cursor=checked("move_cursor"),
                    denoise=checked("denoise"),
                    tables=checked("tables"),
                    remove_blank=checked("remove_blank"),
                    skip_blank=checked("skip_blank"),
                    searchable_pdf=checked("searchable_pdf"),
                    read_ready=checked("read"),
                    deferred_ocr=checked("wait_to_recognize"),
                )
            except ValueError:
                show_message_box(
                    "Timeout and countdown must be whole numbers.",
                    "Invalid scanner profile",
                    wx.OK | wx.ICON_ERROR,
                    dialog,
                )
                return None

    def run_scanner_profile(self, profile: ScannerProfile) -> None:
        if self.busy:
            self.say("Finish the current operation before using a scanner profile.")
            return
        current = self.scanners.GetSelection()
        if not profile.device and 0 <= current < len(self.devices):
            _name, device, source = self.devices[current]
            profile = replace(profile, device=device, source=source)
        index = next(
            (
                number
                for number, (_name, device, source) in enumerate(self.devices)
                if device == profile.device and source == profile.source
            ),
            wx.NOT_FOUND,
        )
        if index == wx.NOT_FOUND and profile.device:
            self.say(f"Scanner for profile {profile.name} is unavailable. Refresh scanners.")
            return
        if index != wx.NOT_FOUND:
            self.scanners.SetSelection(index)
        self.active_scan_profile = profile
        if profile.kind == "timed":
            self.start_timed_flatbed(
                delay=profile.countdown,
                recognize=profile.recognize and not profile.wait_to_recognize,
            )
            return
        if profile.kind == "feeder" or profile.manual_duplex:
            self.run_feeder_profile(profile)
            return
        recognize = profile.recognize and not profile.wait_to_recognize
        pages_before = len(self.pages)
        self.scan(recognize, book=profile.kind == "book")
        if profile.searchable_pdf and self.busy:
            # Offer a searchable PDF when complete: on the flatbed too, once the
            # page is stored and read (offer_profile_pdf, from finish).
            self.profile_pdf_from = pages_before

    def offer_profile_pdf(self) -> None:
        """Called by ``finish``: offer a flatbed profile's PDF once its work is done."""
        if getattr(self, "profile_pdf_from", None) is not None and not self.busy:
            wx.CallAfter(self._offer_profile_pdf_now)

    def _offer_profile_pdf_now(self) -> None:
        start = getattr(self, "profile_pdf_from", None)
        if start is None or self.busy or getattr(self, "closed", False):
            return  # more work began (a book spread's pages being read): its finish offers
        self.profile_pdf_from = None
        if len(self.pages) > start:  # a page was kept, not skipped as blank or lost
            self.export_pdf()

    def run_feeder_profile(self, profile: ScannerProfile) -> None:
        from quill.io.scanning.feeder import discover_feeders

        self.busy = True
        self.say(f"Finding the feeder for profile {profile.name}.")

        def found(result):
            if result.exception():
                self.finish("Could not list feeders for this scanner profile.")
                return
            feeders = list(result.result())
            selected = (
                self.devices[self.scanners.GetSelection()][1:]
                if self.scanners.GetSelection() != wx.NOT_FOUND
                else ("", "")
            )
            wanted_device = profile.device or selected[0]
            wanted_source = profile.source
            feeder = next(
                (
                    item
                    for item in feeders
                    if item.device == wanted_device
                    and (not wanted_source or item.source == wanted_source)
                ),
                None,
            )
            if feeder is None:
                self.finish(f"The feeder for profile {profile.name} is unavailable.")
                return
            self.start_feeder(
                feeder,
                profile.duplex,
                manual_back=profile.manual_duplex,
                dpi=profile.dpi,
                color=profile.color,
                read_after=profile.recognize and not profile.wait_to_recognize,
                timeout=float(profile.timeout),
            )

        self.worker(discover_feeders, found)

    def accept_profile_book_page(self, record, issue, recognize, profile):
        if issue or profile.split == "off":
            return False
        source = record.image

        def split():
            folder = Path(self.storage.name) / f"book-{uuid4().hex}"
            return split_book_spread(
                source,
                folder,
                left_to_right=not profile.right_to_left,
                mode=profile.split,
            )

        self.say("Splitting the scanned book spread.")

        def ready(result):
            if result.exception():
                self.pages.append(record)
                self.page_list.Append(record.label(len(self.pages)))
                if self.current is None:
                    self.select_page(0)
                self.unsaved = True
                self.finish(f"Book spread retained as one page. {result.exception()}")
                if recognize:
                    self.batch_ocr(False)
                return
            first, second = result.result()
            left, right = (first, second) if not profile.right_to_left else (second, first)
            chosen = (
                (left,)
                if profile.sides == "left"
                else (right,)
                if profile.sides == "right"
                else (first, second)
            )
            records = []
            metadata = {"book_spread": "The source spread is retained."}
            if profile.category:
                metadata["category"] = profile.category
            for path in chosen:
                page = ScanPage(
                    source,
                    replacement=path,
                    acquired=record.acquired,
                    attempted=False,
                    metadata=dict(metadata),
                )
                records.append(page)
                self.pages.append(page)
                self.page_list.Append(page.label(len(self.pages)))
            if self.current is None and records:
                self.select_page(0)
            self.unsaved = True
            self.finish(
                f"Book spread split into {len(records)} page"
                f"{'s' if len(records) != 1 else ''}; the original spread is retained."
            )
            if recognize:
                self.batch_ocr(False)

        self.worker(split, ready)
        return True
