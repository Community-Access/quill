"""Persistent QUILL Scan library, storage and OCR/Braille settings."""

from dataclasses import replace
from pathlib import Path

import wx

from quill.io.scanning.options import ScanOptions
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog
from quill.ui.dpi import dip_size


class ScanSettings:
    def settings_commands(self):
        return [
            (
                "scan_settings",
                "Library and processing settings...",
                self.configure_scan_settings,
            )
        ]

    def settings_states(self):
        return dict.fromkeys(
            ("scan_settings", "data_folder", "family_backup", "family_restore"), not self.busy
        )

    def save_scan_options(self, options):
        try:
            options.save(self.options_path)
        except OSError:
            self.say("Could not save Scan settings. Check the settings folder permissions.")
            return False
        self.options = options
        self.update()
        return True

    def configure_scan_settings(self):
        if self.busy:
            return
        with wx.Dialog(self, title="Library and processing settings") as dialog:
            root = wx.BoxSizer(wx.VERTICAL)
            root.Add(
                wx.StaticText(
                    dialog,
                    label=(
                        "These settings apply to local Scan work. They never change or "
                        "delete originals."
                    ),
                ),
                0,
                wx.ALL,
                8,
            )
            grid = wx.FlexGridSizer(cols=2, vgap=8, hgap=8)
            grid.AddGrowableCol(1, 1)

            def field(label, *, value, help_text):
                grid.Add(wx.StaticText(dialog, label=label), 0, wx.ALIGN_CENTER_VERTICAL)
                control = wx.TextCtrl(dialog, value=value, name=label)
                control.SetHelpText(help_text)
                grid.Add(control, 1, wx.EXPAND)
                return control

            library = field(
                "Session library folder",
                value=self.options.library_folder,
                help_text="Leave blank until a library folder is chosen.",
            )
            reserve = field(
                "Storage reserve in MB",
                value=str(self.options.reserve_mb),
                help_text="Space Scan keeps available before scanner or feeder acquisition.",
            )
            threads = field(
                "OCR runtime threads",
                value=str(self.options.ocr_threads),
                help_text="Zero lets the OCR runtime choose its thread count.",
            )
            brf_table = field(
                "Braille translation table",
                value=self.options.brf_table,
                help_text="A Liblouis table such as en-ueb-g2.ctb.",
            )
            brf_cells = field(
                "BRF cells per line",
                value=str(self.options.brf_cells),
                help_text="Between 10 and 100 cells.",
            )
            brf_lines = field(
                "BRF lines per page",
                value=str(self.options.brf_lines),
                help_text="Between 5 and 100 lines.",
            )
            root.Add(grid, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 10)
            choose = wx.Button(dialog, label="Choose library folder...")
            choose.SetHelpText(
                "Pick the folder where Scan keeps saved sessions, and put its path in Session "
                "library folder."
            )
            root.Add(choose, 0, wx.ALL, 10)
            restore = wx.Button(dialog, label="Restore processing defaults")
            restore.SetHelpText(
                "Reset storage, OCR thread and Braille export values; keep the library folder."
            )
            root.Add(restore, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

            def choose_folder(_event):
                with wx.DirDialog(dialog, "Choose the QUILL Scan session library folder") as picker:
                    if show_modal_dialog(picker, "Choose library folder") == wx.ID_OK:
                        library.ChangeValue(picker.GetPath())

            choose.Bind(wx.EVT_BUTTON, choose_folder)

            def restore_defaults(_event):
                defaults = ScanOptions()
                reserve.ChangeValue(str(defaults.reserve_mb))
                threads.ChangeValue(str(defaults.ocr_threads))
                brf_table.ChangeValue(defaults.brf_table)
                brf_cells.ChangeValue(str(defaults.brf_cells))
                brf_lines.ChangeValue(str(defaults.brf_lines))

            restore.Bind(wx.EVT_BUTTON, restore_defaults)
            root.Add(dialog.CreateButtonSizer(wx.OK | wx.CANCEL), 0, wx.EXPAND | wx.ALL, 10)
            apply_modal_ids(dialog, affirmative_id=wx.ID_OK, cancel_id=wx.ID_CANCEL)
            dialog.SetSizer(root)
            dialog.SetMinSize(dip_size(dialog, 650, 480))
            library.SetFocus()
            if show_modal_dialog(dialog, "Library and processing settings") != wx.ID_OK:
                return
            try:
                options = replace(
                    self.options,
                    library_folder=library.GetValue().strip()[:4096],
                    reserve_mb=max(1, min(100_000, int(reserve.GetValue()))),
                    ocr_threads=max(0, min(64, int(threads.GetValue()))),
                    brf_table=brf_table.GetValue().strip()[:200] or "en-ueb-g2.ctb",
                    brf_cells=max(10, min(100, int(brf_cells.GetValue()))),
                    brf_lines=max(5, min(100, int(brf_lines.GetValue()))),
                )
            except ValueError:
                self.say("Storage, thread and Braille geometry values must be whole numbers.")
                return
        if self.save_scan_options(options):
            self.say("Library and processing settings saved.")

    def library_folder(self) -> Path | None:
        selected = self.options.library_folder.strip()
        return Path(selected).expanduser() if selected else None
