"""Choose an advertised feeder, then capture its ordered images locally."""

from pathlib import Path
from threading import Event

import wx

from quill.io.scanning.acquisition import API, COLOR, DPI, PageSource
from quill.io.scanning.document import ScanPage
from quill.io.scanning.feeder import discover_feeders, spool_feeder
from quill.io.scanning.session import MAX_PAGES, MAX_SESSION
from quill.ui.dialog_contract import show_modal_dialog


class FeederCommands:
    def choose_feeder(self):
        if self.busy:
            return
        self.busy = True
        self.say("Finding available feeders.")

        def found(result):
            if result.exception():
                self.finish("Could not list feeders. Check the device and WIA connection.")
                return
            choices = [
                (f, two)
                for f in result.result()
                for two in ((False, True) if f.duplex else (False,))
            ]
            if not choices:
                self.finish("No feeder reported. Check the scanner connection and try again.")
                return
            labels = [
                f"{f.name}, {f.source}, {'both sides' if two else 'one side'}" for f, two in choices
            ]
            with wx.SingleChoiceDialog(
                self,
                "Choose a source and side setting. Confirm to start image acquisition.",
                "Scan from feeder",
                labels,
            ) as dialog:
                if show_modal_dialog(dialog, "Scan from feeder") != wx.ID_OK:
                    self.finish("Feeder selection cancelled.")
                    return
                feeder, duplex = choices[dialog.GetSelection()]
            # F5 now runs this feeder again, until a flatbed is chosen (scan_go).
            self.feeder_route = (feeder, duplex)
            self.say(
                "Feeder acquisition started. Escape stops; completed images are retained. "
                "F5 now scans from this feeder."
            )
            self.start_feeder(feeder, duplex)

        self.worker(discover_feeders, found)

    def start_feeder(self, feeder, duplex):
        """Spool every sheet in *feeder*. The caller has already set ``busy``."""
        stop = self.ocr_cancel = Event()
        existing = [p.image for p in self.pages]
        side = "both sides" if duplex else "one side"
        acquired = PageSource("feeder", feeder.name, f"{feeder.source}, {side}", DPI, COLOR, API)

        def append(path):
            if self.closed:
                return
            self.pages.append(ScanPage(path, acquired=acquired))
            self.page_list.Append(f"Page {len(self.pages)}")
            self.unsaved = True
            if self.current is None:
                self.select_page(0)
            self.update()

        def run():
            remaining = MAX_SESSION - sum(p.stat().st_size for p in existing)
            return spool_feeder(
                feeder,
                duplex,
                Path(self.storage.name),
                MAX_PAGES - len(existing),
                remaining,
                stop,
                lambda p: wx.CallAfter(append, p),
            )

        def done(result):
            self.ocr_cancel = None
            self.finish(str(result.exception() or result.result()))

        self.worker(run, done)
