"""Choose an advertised feeder, then capture its ordered images locally."""

import shutil
from pathlib import Path
from threading import Event

import wx

from quill.io.scanning.acquisition import API, COLOR, DPI, PageSource
from quill.io.scanning.document import ScanPage
from quill.io.scanning.feeder import discover_feeders, spool_feeder
from quill.io.scanning.manual_duplex import plan_manual_duplex
from quill.io.scanning.session import MAX_PAGES, MAX_SESSION
from quill.ui.dialog_contract import show_message_box, show_modal_dialog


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

    def start_feeder(
        self,
        feeder,
        duplex,
        *,
        manual_back=False,
        dpi=DPI,
        color=COLOR,
        read_after=None,
        timeout=90.0,
        completed=None,
    ):
        """Spool every sheet in *feeder*. The caller has already set ``busy``."""
        stop = self.ocr_cancel = Event()
        existing = [p.image for p in self.pages]
        side = "both sides" if duplex else "one side"
        acquired = PageSource("feeder", feeder.name, f"{feeder.source}, {side}", dpi, color, API)
        added_records = []

        def append(path):
            if self.closed:
                return
            page = ScanPage(path, acquired=acquired)
            profile = getattr(self, "active_scan_profile", None)
            if profile is not None and profile.category:
                page.metadata["category"] = profile.category
            self.pages.append(page)
            if profile is not None and profile.move_cursor:
                self.select_page(len(self.pages) - 1)
            added_records.append(self.pages[-1])
            self.page_list.Append(f"Page {len(self.pages)}")
            self.unsaved = True
            if self.current is None:
                self.select_page(0)
            self.update()

        def run():
            reserve = max(1, getattr(self.options, "reserve_mb", 200)) * 1024 * 1024
            try:
                free = shutil.disk_usage(Path(self.storage.name)).free
            except OSError as error:
                raise OSError("Could not check free storage.") from error
            if free <= reserve:
                raise OSError(
                    f"Keep at least {reserve // (1024 * 1024)} MB free before using a feeder."
                )
            remaining = min(
                MAX_SESSION - sum(p.stat().st_size for p in existing),
                free - reserve,
            )
            return spool_feeder(
                feeder,
                duplex,
                Path(self.storage.name),
                MAX_PAGES - len(existing),
                remaining,
                stop,
                lambda p: wx.CallAfter(append, p),
                dpi=dpi,
                color=color,
                timeout=timeout,
            )

        def done(result):
            self.ocr_cancel = None
            message = str(result.exception() or result.result())
            if manual_back:
                if result.exception() or not added_records:
                    self.finish(message)
                    return
                answer = show_message_box(
                    "Front pass complete. Turn the stack over for the backs, keep it in "
                    "the feeder, and choose Yes to scan the second pass.\n\n"
                    "No keeps the front pages without changing their order.",
                    "Scan the back pass",
                    wx.YES_NO | wx.YES_DEFAULT | wx.ICON_QUESTION,
                    self,
                )
                if answer != wx.YES:
                    self.finish(f"{message} Front pages retained; no back pass was run.")
                    return
                self.start_feeder(
                    feeder,
                    duplex,
                    dpi=dpi,
                    color=color,
                    read_after=read_after,
                    timeout=timeout,
                    completed=lambda back_message, backs, error: self._finish_manual_duplex(
                        added_records, backs, message, back_message, error, read_after
                    ),
                )
                return
            if completed is not None:
                completed(message, added_records, result.exception())
                return
            self.finish(message)
            if read_after and added_records:
                self.batch_ocr(False)
            profile = getattr(self, "active_scan_profile", None)
            if profile is not None and profile.searchable_pdf and self.pages and not read_after:
                wx.CallAfter(self.export_pdf)

        self.worker(run, done)

    def _finish_manual_duplex(self, fronts, backs, front_message, back_message, error, read_after):
        if error:
            self.finish(f"{front_message} {back_message} All retained pages are kept.")
            return
        try:
            plan = plan_manual_duplex(
                [record.image for record in fronts],
                [record.image for record in backs],
                back_from_bottom=True,
            )
        except ValueError as problem:
            self.finish(
                f"{front_message} {back_message} {problem} All retained pages are kept "
                "in capture order."
            )
            return
        for record in fronts:
            record.metadata["duplex_side"] = "Front"
        for record in backs:
            record.metadata["duplex_side"] = "Back"
        lookup = {record.image: record for record in (*fronts, *backs)}
        ordered = [lookup[path] for path in plan.paths]
        captured_ids = {id(record) for record in (*fronts, *backs)}
        prefix = [record for record in self.pages if id(record) not in captured_ids]
        self.pages[:] = [*prefix, *ordered]
        focus = self.current if self.current in self.pages else (ordered[0] if ordered else None)
        self.redraw_pages(focus)
        self.finish("Manual duplex capture complete. Front and back pages were interleaved.")
        if read_after:
            self.batch_ocr(False)
        elif (
            getattr(self, "active_scan_profile", None) is not None
            and self.active_scan_profile.searchable_pdf
        ):
            wx.CallAfter(self.export_pdf)
