"""OCR review dialog — displays OCR results with Insert/Copy/Discard actions (OCR-4).

This module provides a stock, screen-reader-friendly dialog that displays OCR
recognition results (from :func:`quill.io.ocr.render_ocr_review`) in a
``wx.TextCtrl(... TE_MULTILINE | TE_READONLY)`` for accessible review.

The dialog offers three actions:
- **Insert**: insert the recognized text into the editor at the current cursor position
- **Copy**: copy the recognized text to the clipboard
- **Discard**: close the dialog without taking any action

Focus returns to the editor on close, meeting the A11Y-4 dialog contract.
"""

from __future__ import annotations

from quill.ui.dialog_contract import apply_modal_ids, set_accessible_name, show_modal_dialog
from quill.ui.dpi import dip_size


class OcrReviewDialog:
    """A modal dialog for reviewing OCR results before inserting or copying.

    Constructor takes ``parent`` (the MainFrame), ``title`` (dialog title),
    and ``text`` (the rendered OCR result from :func:`quill.io.ocr.render_ocr_review`).

    Call :meth:`show_modal` to display the dialog; it returns ``ID_INSERT``,
    ``ID_COPY``, or ``ID_DISCARD`` depending on the user's choice.
    """

    # Return codes for the three actions. These map to the stable wxWidgets
    # standard control IDs (wxID_OK=5100, wxID_CANCEL=5101, wxID_APPLY=5102) so
    # the buttons can be added to a wx.StdDialogButtonSizer and realized with
    # native placement on Windows. wx.StdDialogButtonSizer.AddButton silently
    # ignores buttons whose id is not one of the recognised standard ids, so a
    # custom integer (1/2/3) would leave the buttons unrealized/invisible.
    ID_INSERT = 5100  # wx.ID_OK (affirmative / default)
    ID_DISCARD = 5101  # wx.ID_CANCEL (escape)
    ID_COPY = 5102  # wx.ID_APPLY (middle action)
    #: Not a standard id on purpose: the retry button sits beside the standard
    #: button row, not inside it, so its id must not be one wx would reposition.
    ID_RETRY = 5110

    def __init__(
        self,
        parent: object,
        title: str,
        text: str,
        *,
        allow_retry: bool = False,
        text_label: str = "Recognized text",
    ) -> None:
        """Create an OCR review dialog.

        Args:
            parent: The parent window (typically MainFrame).
            title: The dialog title.
            text: The rendered OCR result text to display.
            allow_retry: Offer "Try a different prompt..." (returns ``ID_RETRY``).
            text_label: Name of the text box, for text that is not OCR output.
        """
        # Defer wx import to avoid import-time dependency on wx when testing
        import wx

        self._wx = wx
        self._result = self.ID_DISCARD

        self.dialog = wx.Dialog(
            parent, title=title, style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER
        )
        self.dialog.SetSize(dip_size(self.dialog, 820, 640))
        self.dialog.SetName(title)

        panel = wx.Panel(self.dialog)
        root = wx.BoxSizer(wx.VERTICAL)

        # Instructions at the top
        intro = wx.StaticText(
            panel,
            label=f"Review the {text_label.lower()} below, then choose Insert, Copy, or Discard.",
        )
        root.Add(intro, 0, wx.EXPAND | wx.ALL, 10)

        # Main text display (multiline readonly TextCtrl for screen-reader review)
        label = wx.StaticText(panel, label=text_label)
        root.Add(label, 0, wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        self.text_ctrl = wx.TextCtrl(panel, value=text, style=wx.TE_MULTILINE | wx.TE_READONLY)
        set_accessible_name(self.text_ctrl, text_label)
        self.text_ctrl.SetMinSize(dip_size(self.text_ctrl, 760, 440))
        root.Add(self.text_ctrl, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, 10)

        # Button row using a standard dialog button sizer for platform-native,
        # screen-reader-friendly layout (A11Y-4). Buttons carry standard wx ids
        # (matching the return codes above) so StdDialogButtonSizer.Realize()
        # positions them correctly on Windows; the visible labels stay custom.
        button_sizer = wx.StdDialogButtonSizer()
        insert_btn = wx.Button(panel, id=self.ID_INSERT, label="Insert")
        copy_btn = wx.Button(panel, id=self.ID_COPY, label="Copy")
        discard_btn = wx.Button(panel, id=self.ID_DISCARD, label="Discard")

        insert_btn.Bind(wx.EVT_BUTTON, lambda _e: self._end(self.ID_INSERT))
        copy_btn.Bind(wx.EVT_BUTTON, lambda _e: self._end(self.ID_COPY))
        discard_btn.Bind(wx.EVT_BUTTON, lambda _e: self._end(self.ID_DISCARD))

        button_sizer.AddButton(insert_btn)
        button_sizer.AddButton(copy_btn)
        button_sizer.AddButton(discard_btn)
        button_sizer.Realize()
        insert_btn.SetDefault()
        if allow_retry:
            retry_btn = wx.Button(panel, id=self.ID_RETRY, label="Try a different &prompt...")
            retry_btn.SetHelpText("Describe the picture again in a different style.")
            retry_btn.Bind(wx.EVT_BUTTON, lambda _e: self._end(self.ID_RETRY))
            root.Add(retry_btn, 0, wx.LEFT | wx.RIGHT, 10)
        root.Add(button_sizer, 0, wx.EXPAND | wx.ALL, 10)

        panel.SetSizer(root)
        outer = wx.BoxSizer(wx.VERTICAL)
        outer.Add(panel, 1, wx.EXPAND)
        self.dialog.SetSizerAndFit(outer)

        # Set Insert as the affirmative (default) action, Discard as the escape action
        apply_modal_ids(self.dialog, affirmative_id=self.ID_INSERT, escape_id=self.ID_DISCARD)

        # Bind Escape key to discard
        self.dialog.Bind(
            wx.EVT_CHAR_HOOK,
            lambda e: self._end(self.ID_DISCARD) if e.GetKeyCode() == wx.WXK_ESCAPE else e.Skip(),
        )

    def _end(self, result: int) -> None:
        """End the dialog with the given result code."""
        self._result = result
        self.dialog.EndModal(result)

    def show_modal(
        self,
        *,
        announce=None,
        enter_region=None,
        exit_region=None,
    ) -> int:
        """Show the dialog modally and return the user's choice.

        Returns:
            One of ``ID_INSERT``, ``ID_COPY``, or ``ID_DISCARD``.
        """
        self.dialog.CentreOnParent()
        try:
            show_modal_dialog(
                self.dialog,
                self.dialog.GetTitle(),
                announce=announce,
                enter_region=enter_region,
                exit_region=exit_region,
            )
        finally:
            self.dialog.Destroy()
        return self._result


__all__ = ["OcrReviewDialog"]
