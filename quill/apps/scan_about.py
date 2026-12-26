"""QUILL Scan's About dialog: version, credits and license links."""

import sys
from pathlib import Path

import wx
import wx.adv

from quill import get_short_version
from quill.apps.scan_version import BUILD, VERSION
from quill.core.app_version import describe_version
from quill.ui.about_notices import add_quillville_offer
from quill.ui.dialog_contract import apply_modal_ids, show_modal_dialog


def show_about(frame):
    """Show the About dialog over *frame*."""
    with wx.Dialog(frame, title="About QUILL Scan") as dialog:
        layout = wx.BoxSizer(wx.VERTICAL)
        layout.Add(
            wx.StaticText(
                dialog,
                label=(
                    f"QUILL Scan {describe_version(VERSION, build=BUILD)}"
                    f"\nQUILL {get_short_version()}"
                    "\nCopyright 2026 Jeff Bishop\n"
                    "Scanning by Pneuma Solutions PageScan.\n"
                    "Special thanks to Stephen (Steve) Clower and the Dotted Page project "
                    "for behavioral and design inspiration. QUILL's Kurzweil reader is "
                    "an independent implementation using olefile."
                ),
            ),
            0,
            wx.ALL,
            10,
        )
        links = [
            (
                "Tesseract OCR and Apache 2.0 license",
                "https://github.com/tesseract-ocr/tesseract",
            ),
            ("QUILL project and support", "https://github.com/Community-Access/quill"),
            (
                "Pneuma Solutions PageScan project",
                "https://github.com/PneumaSolutions/pagescan",
            ),
            (
                "PageScan MIT license",
                "https://github.com/PneumaSolutions/pagescan/blob/v0.1.1/LICENSE",
            ),
            (
                "PageScan third-party licenses",
                "https://github.com/PneumaSolutions/pagescan/blob/v0.1.1/THIRD-PARTY-LICENSES.html",
            ),
        ]
        links.extend([
            ("Python runtime and license", "https://docs.python.org/3/license.html"),
            ("wxPython native controls and license", "https://wxpython.org/pages/license/"),
        ])
        notices = Path(sys.executable).parent / "licenses" / "index.html"
        if getattr(sys, "frozen", False) and notices.is_file():
            links.insert(
                0, ("Read installed open-source license notices offline", notices.as_uri())
            )
        for label, url in links:
            link = wx.adv.HyperlinkCtrl(dialog, wx.ID_ANY, label, url)
            link.SetHelpText("Press Enter to open " + label + " in your browser.")
            layout.Add(link, 0, wx.ALL, 5)
        # QuillVille's line and Get QuillVille when it is not installed, as in
        # every family About (quill.ui.about_notices).
        add_quillville_offer(
            dialog,
            layout,
            app="quillscan",
            announce=getattr(frame, "_announce", lambda _message: None),
            border=5,
        )
        layout.Add(dialog.CreateButtonSizer(wx.OK), 0, wx.ALL, 5)
        dialog.SetSizerAndFit(layout)
        apply_modal_ids(dialog, affirmative_id=wx.ID_OK, escape_id=wx.ID_OK)
        show_modal_dialog(dialog, "About QUILL Scan")
