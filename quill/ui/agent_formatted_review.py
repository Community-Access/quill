"""Owner-bound lifetime of an existing formatted conversation preview.

The WebView is hidden and disabled on retirement and its enclosing modal
is cancelled and destroyed. This is not a guarantee that the asynchronous
browser engine or assistive technology has drained previously read content.
"""

from __future__ import annotations

from typing import Any

import wx

from quill.ui.conversation_read_privacy import ReadReviewScope
from quill.ui.dialog_contract import show_modal_dialog


def _content_controls(dialog: Any) -> tuple[Any, ...]:
    """Only public native child controls that the existing preview supports."""
    from wx import html

    types: tuple[type[Any], ...] = (wx.TextCtrl, html.HtmlWindow)
    try:
        from wx import html2
    except ImportError:
        pass
    else:
        types += (html2.WebView,)
    found = []
    children = list(dialog.GetChildren())
    while children:
        child = children.pop()
        children.extend(child.GetChildren())
        if isinstance(child, types):
            found.append(child)
    return tuple(found)


def _retire(dialog: Any, controls: tuple[Any, ...]) -> None:
    """Synchronous removal from the live native surface, before modal unwind."""
    if not dialog:
        return
    try:
        dialog.Disable()
        for control in controls:
            if control:
                control.Disable()
                control.Hide()
        from quill.ui.preview_dialog import clear_formatted_fallback

        for control in controls:
            if not control:
                continue
            # Clear native fallbacks first, independently from browser Stop.
            if isinstance(control, wx.TextCtrl):
                control.ChangeValue("")
            else:
                clear_formatted_fallback(control)
        for control in controls:
            # Stop does not guarantee renderer-memory or AT-cache erasure.
            if control and callable(stop := getattr(control, "Stop", None)):
                stop()
    finally:
        if dialog.IsModal():
            dialog.EndModal(wx.ID_CANCEL)
        else:
            dialog.Hide()


def show_bound_formatted(wrapper: Any, scope: ReadReviewScope) -> bool | None:
    """Use the real native preview dialog under one existing owner review.

    None means the wrapper has no supported native read control; callers may
    offer their existing native plain-text viewer while the original scope
    is still valid. False means a retired opening (never restore its focus).
    The ordinary library show_modal path is unchanged for other previews.
    """
    dialog = getattr(wrapper, "dialog", None)
    if not isinstance(dialog, wx.Dialog):
        return None
    # A failed native traversal must not leave an unshown raw dialog
    # reachable after an ordinary fallback.
    try:
        controls = _content_controls(dialog)
    except (AttributeError, RuntimeError, TypeError):
        dialog.Hide()
        dialog.Destroy()
        return None
    if not controls:
        dialog.Hide()
        dialog.Destroy()
        return None

    lifetime = ReadReviewScope(scope.parent)
    bound_show = False

    def on_show(event: Any) -> None:
        # No unguarded library CallAfter focus callback for this opening.
        if event.IsShown() and scope.check() and lifetime.check():
            for control in controls:
                if control and control.IsShown():
                    control.SetFocus()
                    break
        event.Skip()

    try:
        if not scope.check():
            _retire(dialog, controls)
            return False
        lifetime.bind_native(dialog, lambda: _retire(dialog, controls))
        if not scope.check() or not lifetime.check():
            return False
        dialog.Bind(wx.EVT_SHOW, on_show)
        bound_show = True
        dialog.CentreOnParent()
        if not scope.check() or not lifetime.check():
            return False
        # The library's public dialog and child controls are used as-is;
        # its real rendered document and keyboard/ARIA handlers remain intact.
        show_modal_dialog(dialog, "Formatted message")
        return scope.check() and lifetime.check()
    finally:
        lifetime.close()
        if dialog:
            if bound_show:
                dialog.Unbind(wx.EVT_SHOW, handler=on_show)
            dialog.Destroy()
