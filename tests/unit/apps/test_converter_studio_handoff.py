"""Quill Converter's Inspect Compared Frames in Studio (issue #4154).

From Compare Converted Picture, the source and converted frames go to QUILL
Studio's picture inspector -- only when the person chooses it -- and without
Studio the command offers to save a copy instead. The window registers a tray
icon and the system-wide show/hide hotkey, hence ``machine_global``.
"""

from __future__ import annotations

import io
import os
from pathlib import Path
from types import SimpleNamespace

import pytest

pytestmark = pytest.mark.machine_global


@pytest.fixture()
def converter(wx_app, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from quill.apps import converter as app
    from quill.core import converter_settings

    monkeypatch.setattr(
        converter_settings, "settings_path", lambda _d=None: tmp_path / "converter.json"
    )
    monkeypatch.setattr(app, "_find_ffmpeg", lambda: None)
    frame = app.QuillConverterFrame()
    said: list[str] = []
    monkeypatch.setattr(frame, "_announce", lambda text, **_k: said.append(text))
    frame.said = said
    yield frame
    frame._ipc_timer.Stop()
    frame._remove_tray_icon()
    frame.frame.Destroy()
    wx_app.Yield()


def _png(color):
    from PIL import Image

    out = io.BytesIO()
    Image.new("RGB", (8, 8), color).save(out, format="PNG")
    return out.getvalue()


def _comparison():
    from quill.core.audio.picture_preview import PictureComparison

    return PictureComparison(_png("red"), _png("blue"), "Measured")


@pytest.fixture()
def studio(tmp_path, monkeypatch):
    """Studio installed (or not), every launch recorded, the frames under tmp_path."""
    from quill.apps import capture_after_save, converter_studio
    from quill.core import app_launcher

    state = SimpleNamespace(installed=True, starts=True, launches=[])
    monkeypatch.setattr(converter_studio, "_frames_root", lambda base=None: tmp_path / "frames")
    monkeypatch.setattr(
        app_launcher,
        "build_launch_argv",
        lambda key: ["quill-studio.exe"] if state.installed and key == "studio" else None,
    )

    def launch(key, *, extra_args=()):
        state.launches.append((key, extra_args))
        return state.starts

    monkeypatch.setattr(app_launcher, "launch_app", launch)
    monkeypatch.setattr(capture_after_save, "_let_studio_come_forward", lambda: None)
    return state


def _press_studio_button(converter, monkeypatch, selection, save=None):
    """Open the comparison, pick *selection*, press Inspect in QUILL Studio."""
    import wx

    from quill.apps.converter_picture import show_comparison
    from quill.ui.accessible_group import GroupedRadioBox

    def modal(dialog, label):
        if isinstance(dialog, wx.FileDialog):
            assert save is not None, "no save dialog was expected"
            return save(dialog)
        controls = dialog.GetChildren()
        group = next(c for c in controls if isinstance(c, GroupedRadioBox))
        group.SetSelection(selection)
        button = next(c for c in controls if isinstance(c, wx.Button) and "Studio" in c.GetLabel())
        assert button.GetHelpText()  # F1 answers on the new button
        button.ProcessWindowEvent(wx.CommandEvent(wx.EVT_BUTTON.typeId, button.GetId()))
        return wx.ID_OK

    monkeypatch.setattr(converter, "_show_modal_dialog", modal)
    show_comparison(converter, Path("film.mkv"), _comparison())


@pytest.mark.parametrize(
    ("selection", "first", "second"), [(0, "source", "converted"), (1, "converted", "source")]
)
def test_the_selected_frame_goes_to_studio_first(
    converter, monkeypatch, studio, selection, first, second
):
    from quill.core.app_handoff import OPEN_FLAG

    _press_studio_button(converter, monkeypatch, selection)
    [(key, args)] = studio.launches
    assert key == "studio" and args[0] == args[2] == OPEN_FLAG
    first_path, second_path = Path(args[1]), Path(args[3])
    assert first_path.name == f"film - {first} frame.png"
    assert second_path.name == f"film - {second} frame.png"
    pixels = {"source": _png("red"), "converted": _png("blue")}
    assert first_path.read_bytes() == pixels[first]
    assert second_path.read_bytes() == pixels[second]
    assert converter.said[-1] == (
        f"Opening the {first} frame in QUILL Studio's inspector; "
        f"the {second} frame follows when you close it."
    )


def test_without_studio_the_command_offers_to_save_a_copy(converter, monkeypatch, studio, tmp_path):
    import wx

    from quill.ui import dialog_contract

    studio.installed = False
    asked = []
    monkeypatch.setattr(
        dialog_contract,
        "show_message_box",
        lambda message, caption, style, parent=None, **_k: asked.append(caption) or wx.YES,
    )
    target = tmp_path / "kept.png"

    def save(dialog):
        dialog.SetPath(str(target))
        return wx.ID_OK

    _press_studio_button(converter, monkeypatch, 0, save)
    assert asked == ["QUILL Studio is not installed"]
    assert studio.launches == []  # nothing started, nothing written for Studio
    assert not (tmp_path / "frames").exists()
    assert target.read_bytes() == _png("red")  # the selected (source) frame


def test_without_studio_declining_saves_nothing(converter, monkeypatch, studio):
    import wx

    from quill.ui import dialog_contract

    studio.installed = False
    monkeypatch.setattr(dialog_contract, "show_message_box", lambda *_a, **_k: wx.NO)
    _press_studio_button(converter, monkeypatch, 1)  # a save dialog would fail the test
    assert studio.launches == []


def test_a_launch_that_fails_still_offers_the_copy(converter, monkeypatch, studio):
    import wx

    from quill.ui import dialog_contract

    studio.starts = False
    asked = []
    monkeypatch.setattr(
        dialog_contract, "show_message_box", lambda *a, **_k: asked.append(a[1]) or wx.NO
    )
    _press_studio_button(converter, monkeypatch, 1)
    assert len(studio.launches) == 1 and asked == ["QUILL Studio is not installed"]
    assert not any("Opening" in said for said in converter.said)


def test_the_menu_row_hands_the_last_comparison(converter, studio) -> None:
    import wx

    from quill.apps.converter_studio import NOTHING_COMPARED

    bar = converter.frame.GetMenuBar()
    command = bar.FindMenuItem("Convert", "Inspect Compared Frames in Studio...")
    assert command != wx.NOT_FOUND
    assert bar.FindItemById(command).GetItemLabel().endswith("\tCtrl+Alt+Shift+O")
    converter.frame.ProcessWindowEvent(wx.CommandEvent(wx.EVT_MENU.typeId, command))
    assert converter.said[-1] == NOTHING_COMPARED and studio.launches == []
    converter._last_picture_comparison = (Path("clip.mp4"), _comparison())
    converter.frame.ProcessWindowEvent(wx.CommandEvent(wx.EVT_MENU.typeId, command))
    [(_key, args)] = studio.launches
    assert Path(args[1]).name == "clip - converted frame.png"  # what the dialog opens on


def test_handed_pairs_older_than_a_week_are_removed(tmp_path) -> None:
    from quill.apps import converter_studio

    [first] = converter_studio.write_frame_pair(
        Path("a.mkv"), [("Source", b"1")], base=tmp_path, now=1_000.0
    )
    os.utime(first.parent, (1_000.0, 1_000.0))
    later = 1_000.0 + converter_studio.KEEP_SECONDS + 1
    [second] = converter_studio.write_frame_pair(
        Path("a.mkv"), [("Source", b"2")], base=tmp_path, now=later
    )
    assert not first.parent.exists() and second.read_bytes() == b"2"
