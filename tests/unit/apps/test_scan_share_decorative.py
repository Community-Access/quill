"""Scan's Save safe copy for a decorative page: nothing embedded, kept words untouched."""

from concurrent.futures import Future

import pytest
from PIL import Image

from quill.io.scanning.document import ScanPage


@pytest.fixture
def scan(wx_app, tmp_path, monkeypatch):
    import wx

    from quill.apps.scan_page_actions import ScanPageActions

    image = tmp_path / "page-1.png"
    Image.new("RGB", (40, 20), "teal").save(image)

    class Window(ScanPageActions, wx.Frame):
        def __init__(self, page):
            wx.Frame.__init__(self, None)
            self.pages, self.current, self.busy, self.unsaved, self.said = [page], page, 0, 0, []

        def say(self, message):
            self.said.append(message)

        def finish(self, message):
            self.busy = False
            self.said.append(message)

        def worker(self, task, callback):
            future = Future()
            try:
                future.set_result(task())
            except Exception as error:  # noqa: BLE001 - delivered like the pool does
                future.set_exception(error)
            callback(future)

    window = Window(
        ScanPage(
            image,
            alt_short="A teal band",
            alt_extended="Kept long words",
            alt_version="v-old",
            alt_purpose="Decorative",
        )
    )
    yield window
    window.Destroy()


def test_decorative_page_safe_copy_embeds_nothing(scan, tmp_path, monkeypatch):
    import wx

    from quill.apps import scan_page_actions

    target = tmp_path / "safe.png"
    seen = {}

    def answer(dialog, _title):
        if isinstance(dialog, wx.FileDialog):
            dialog.SetPath(str(target))
        elif isinstance(dialog, wx.TextEntryDialog):
            dialog.SetValue("")
        else:
            children = dialog.GetChildren()
            boxes = [c for c in children if isinstance(c, wx.TextCtrl)]
            embed = next(c for c in children if isinstance(c, wx.CheckBox))
            seen.update(
                boxes=[b.GetValue() for b in boxes],
                editable=[b.IsEditable() for b in boxes],
                embed=embed.IsEnabled(),
                note=any(
                    isinstance(c, wx.StaticText) and "marked Decorative" in c.GetLabel()
                    for c in children
                ),
            )
            embed.SetValue(True)  # even forced on, nothing may be embedded
        return wx.ID_OK

    monkeypatch.setattr(scan_page_actions, "show_modal_dialog", answer)
    scan.share_page()

    assert scan.said[-1] == "Safe copy saved."
    assert seen["boxes"] == ["", ""] and seen["editable"] == [False, False]
    assert seen["embed"] is False and seen["note"]
    page = scan.current
    assert (page.alt_short, page.alt_extended, page.alt_version) == (
        "A teal band",
        "Kept long words",
        "v-old",
    )
    with Image.open(target) as result:
        assert b"teal band" not in result.info.get("xmp", b"")
