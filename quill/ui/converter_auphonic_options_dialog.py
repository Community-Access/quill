"""Process with Auphonic's two option windows: tags and cover, and more options.

Both open from buttons in Process with Auphonic and change nothing until OK;
neither contacts anybody. Post-MVP
(``docs/planning/QUILL-Converter-Auphonic-Integration-PRD.md``, section 14).

**Tags, Cover and Chapter Marks** holds what a production carries besides
its sound: an artist and an album that replace the files' own, a JPEG or PNG
cover image uploaded with each production, and -- for a single production
only -- chapter marks typed one a line (``0:05:30 Interview``), starting from
the file's own.

**More Auphonic Options** holds Custom processing's values (used only when
Processing is set to Custom processing), a second output format, and captions
with a transcript made by Auphonic's speech recognition.

Access keys are unique within each window (GATE-14); OK and Cancel carry
none. Every control has its F1 sentence inline (GATE-CONVERTER-HELP).
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

import wx

from quill.core.publish.auphonic import OUTPUT_FORMATS
from quill.core.publish.auphonic_options import (
    BREATH_AMOUNTS,
    BREATH_DEFAULT,
    BREATH_METHODS,
    COMPRESSOR_METHODS,
    FILTER_METHODS,
    HUM_FREQUENCIES,
    LEVELER_STRENGTHS,
    LOUDNESS_METHODS,
    LOUDNESS_TARGETS,
    NOISE_AMOUNTS,
    NOISE_CHOICES,
    NOISE_METHODS,
    PEAK_LIMITS,
    REVERB_AMOUNTS,
    REVERB_METHODS,
    RMS_TARGETS,
    TRANSCRIPT_LANGUAGES,
    TREATMENT_CHOICES,
    CustomProcessing,
    cover_problem,
    format_chapters,
    parse_chapters,
)
from quill.core.publish.auphonic_plan import AuphonicChoices, episode_number_problem
from quill.ui.accessible_names import set_accessible_name
from quill.ui.dialog_contract import apply_modal_ids
from quill.ui.dpi import dip_size

TAGS_TITLE = "Tags, Cover and Chapter Marks"
MORE_TITLE = "More Auphonic Options"
_NO_COVER = "No cover image"
_SECOND: tuple[tuple[str, str], ...] = (("", "No second format"),) + tuple(OUTPUT_FORMATS.items())


def _label(parent: wx.Window, root: wx.BoxSizer, label: str) -> None:
    """The label goes in first, so it comes before its control in tab order.

    Windows names an unnamed control after the static text just before it,
    which is what makes the label (and its access key) belong to the control.
    """
    root.Add(wx.StaticText(parent, label=label), 0, wx.LEFT | wx.TOP, 8)


def _place(root: wx.BoxSizer, control: wx.Window) -> None:
    root.Add(control, 0, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)


def _check_state(value: bool | None) -> int:
    if value is None:
        return wx.CHK_UNDETERMINED
    return wx.CHK_CHECKED if value else wx.CHK_UNCHECKED


def _check_value(control: wx.CheckBox) -> bool | None:
    state = control.Get3StateValue()
    return None if state == wx.CHK_UNDETERMINED else state == wx.CHK_CHECKED


def _ok_cancel(dialog: wx.Dialog, root: wx.BoxSizer, ok_help: str) -> None:
    """Add OK and Cancel with their help; the caller wires them with apply_modal_ids."""
    root.Add(dialog.CreateStdDialogButtonSizer(wx.OK | wx.CANCEL), 0, wx.ALL | wx.EXPAND, 8)
    for button_id, text in (
        (wx.ID_OK, ok_help),
        (wx.ID_CANCEL, "Closes without changing anything."),
    ):
        button = dialog.FindWindow(button_id)
        if button is not None:
            button.SetHelpText(text)


class AuphonicTagsDialog(wx.Dialog):
    """Artist, album, cover image and chapter marks. :meth:`values` reads them back."""

    def __init__(
        self,
        parent: Any,
        *,
        artist: str,
        album: str,
        cover: str,
        chapters: tuple[tuple[float, str], ...] | None,
        source_chapters: tuple[tuple[float, str], ...],
        single: bool,
        pick_cover: Callable[[wx.Window], str],
        refuse: Callable[[str], None],
        announce: Callable[[str], None] | None = None,
        metadata_title: str = "",
        subtitle: str = "",
        summary: str = "",
        track: str = "",
        url: str = "",
    ) -> None:
        super().__init__(
            parent,
            title=TAGS_TITLE,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
            name="converter.auphonic_tags",
        )
        self._pick_cover = pick_cover
        self._refuse = refuse
        self._announce = announce
        self._cover_path = cover
        outer = wx.BoxSizer(wx.VERTICAL)
        panel = wx.ScrolledWindow(self, style=wx.VSCROLL | wx.TAB_TRAVERSAL)
        panel.SetScrollRate(0, self.FromDIP(12))
        panel.SetMinSize(dip_size(self, 460, 360))
        root = wx.BoxSizer(wx.VERTICAL)

        _label(panel, root, "&Title:")
        self._metadata_title = wx.TextCtrl(panel, value=metadata_title)
        set_accessible_name(self._metadata_title, "Title")
        self._metadata_title.SetHelpText(
            "The title sent for every production. Leave empty to use each file's title."
        )
        _place(root, self._metadata_title)
        _label(panel, root, "&Artist:")
        self._artist = wx.TextCtrl(panel, value=artist)
        set_accessible_name(self._artist, "Artist")
        self._artist.SetHelpText(
            "The artist or author every production is tagged with. Leave it empty to "
            "keep each file's own artist tag."
        )
        _place(root, self._artist)
        _label(panel, root, "A&lbum:")
        self._album = wx.TextCtrl(panel, value=album)
        set_accessible_name(self._album, "Album")
        self._album.SetHelpText(
            "The album, show or book name every production is tagged with. Leave it "
            "empty to keep each file's own album tag."
        )
        _place(root, self._album)

        _label(panel, root, "&Subtitle:")
        self._subtitle = wx.TextCtrl(panel, value=subtitle)
        set_accessible_name(self._subtitle, "Subtitle")
        self._subtitle.SetHelpText("An optional short description sent with every production.")
        _place(root, self._subtitle)
        _label(panel, root, "S&ummary:")
        self._summary = wx.TextCtrl(
            panel, value=summary, style=wx.TE_MULTILINE, size=dip_size(self, -1, 70)
        )
        set_accessible_name(self._summary, "Summary")
        self._summary.SetHelpText("An optional longer description sent with every production.")
        _place(root, self._summary)
        _label(panel, root, "&Episode number:")
        self._track = wx.TextCtrl(panel, value=track)
        set_accessible_name(self._track, "Episode number")
        self._track.SetHelpText(
            "The optional positive whole episode number sent with every production."
        )
        _place(root, self._track)
        _label(panel, root, "&Website:")
        self._url = wx.TextCtrl(panel, value=url)
        set_accessible_name(self._url, "Website")
        self._url.SetHelpText("An optional website address sent with every production.")
        _place(root, self._url)

        _label(panel, root, "Co&ver image:")
        self._cover = wx.TextCtrl(panel, value=cover or _NO_COVER, style=wx.TE_READONLY)
        set_accessible_name(self._cover, "Cover image")
        self._cover.SetHelpText(
            "The picture uploaded with each production as its cover art, or No cover "
            "image. Read-only; use Choose Cover Image to pick one."
        )
        _place(root, self._cover)
        row = wx.BoxSizer(wx.HORIZONTAL)
        self._choose = wx.Button(panel, label="&Choose Cover Image...")
        self._choose.SetHelpText(
            "Opens a file picker for a JPEG or PNG picture of up to 10 MB. It is "
            "uploaded to Auphonic with each production; the picture itself is not changed."
        )
        self._remove = wx.Button(panel, label="&Remove Cover")
        self._remove.SetHelpText("Sends no cover image. The picture file is not touched.")
        row.Add(self._choose, 0, wx.RIGHT, 6)
        row.Add(self._remove, 0)
        root.Add(row, 0, wx.ALL, 8)

        self._use_chapters = wx.CheckBox(
            panel, label="Send these chapter &marks instead of the file's own"
        )
        self._use_chapters.SetValue(single and chapters is not None)
        self._use_chapters.SetHelpText(
            "When checked, the production gets exactly the chapter marks below. When "
            "clear, it gets the file's own chapters, if it has any. Only one "
            "production at a time can have edited chapter marks."
            + ("" if single else " This submission makes several productions, so it is off.")
        )
        self._use_chapters.Enable(single)
        root.Add(self._use_chapters, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        start = chapters if chapters is not None else source_chapters
        _label(panel, root, "C&hapter marks, one a line:")
        self._chapters = wx.TextCtrl(
            panel,
            value=format_chapters(start),
            style=wx.TE_MULTILINE,
            size=dip_size(self, 460, 120),
        )
        set_accessible_name(self._chapters, "Chapter marks")
        self._chapters.SetHelpText(
            "One chapter a line: its start time, a space, and its title, such as "
            "0:00:00 Welcome and then 0:05:30 Interview. Times are hours, minutes "
            "and seconds, or minutes and seconds. It starts with the file's own chapters."
        )
        _place(root, self._chapters)
        panel.SetSizer(root)
        outer.Add(panel, 1, wx.EXPAND)
        _ok_cancel(self, outer, "Keeps these tags, cover and chapter marks for this submission.")
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label="OK",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Cancel",
        )
        self.SetSizerAndFit(outer)

        self._choose.Bind(wx.EVT_BUTTON, lambda _e: self.choose_cover())
        self._remove.Bind(wx.EVT_BUTTON, lambda _e: self.set_cover(""))
        self._use_chapters.Bind(wx.EVT_CHECKBOX, lambda _e: self._sync())
        self.Bind(wx.EVT_BUTTON, self._on_ok, id=wx.ID_OK)
        self._sync()
        self._metadata_title.SetFocus()

    def _sync(self) -> None:
        self._chapters.Enable(self._use_chapters.IsEnabled() and self._use_chapters.GetValue())
        self._remove.Enable(bool(self._cover_path))

    def choose_cover(self) -> None:
        chosen = self._pick_cover(self)
        if chosen:
            self.set_cover(chosen)

    def set_cover(self, path: str) -> None:
        reason = cover_problem(path)
        if reason:
            self._refuse(reason)
            return
        self._cover_path = path
        self._cover.SetValue(path or _NO_COVER)
        self._sync()
        if not path:
            self._choose.SetFocus()  # the Remove button just disabled itself
        # The read-only field changes on a control that is not focused, so the
        # reader says nothing: say which file was chosen, or that it was removed.
        if self._announce is not None:
            self._announce(f"Cover image: {Path(path).name}" if path else "Cover image removed.")

    def values(
        self,
    ) -> tuple[str, str, str, tuple[tuple[float, str], ...] | None, str, str, str, str, str]:
        """Return the tags, cover and chapters; ``None`` keeps the source's chapters."""
        chapters: tuple[tuple[float, str], ...] | None = None
        if self._use_chapters.IsEnabled() and self._use_chapters.GetValue():
            chapters, _problem = parse_chapters(self._chapters.GetValue())
        return (
            self._artist.GetValue().strip(),
            self._album.GetValue().strip(),
            self._cover_path,
            chapters,
            self._metadata_title.GetValue().strip(),
            self._subtitle.GetValue().strip(),
            self._summary.GetValue().strip(),
            self._track.GetValue().strip(),
            self._url.GetValue().strip(),
        )

    def _on_ok(self, event: Any) -> None:
        reason = episode_number_problem(self._track.GetValue().strip())
        if reason:
            self._refuse(reason)
            self._track.SetFocus()
            return
        if self._use_chapters.IsEnabled() and self._use_chapters.GetValue():
            _chapters, reason = parse_chapters(self._chapters.GetValue())
            if reason:
                self._refuse(reason)
                self._chapters.SetFocus()
                return
        event.Skip()


class AuphonicMoreDialog(wx.Dialog):
    """Custom processing, a second format and a transcript. :meth:`values` reads them."""

    def __init__(
        self,
        parent: Any,
        *,
        custom: CustomProcessing,
        second_format: str,
        transcript: bool,
        language: str,
        shownotes: bool = False,
    ) -> None:
        super().__init__(
            parent,
            title=MORE_TITLE,
            style=wx.DEFAULT_DIALOG_STYLE | wx.RESIZE_BORDER,
            name="converter.auphonic_more",
        )
        outer = wx.BoxSizer(wx.VERTICAL)
        self._content = wx.ScrolledWindow(self, style=wx.VSCROLL | wx.TAB_TRAVERSAL)
        self._content.SetScrollRate(0, self.FromDIP(12))
        self._content.SetMinSize(dip_size(self, 460, 360))
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(
            wx.StaticText(
                self._content, label="Custom processing, used when Processing is set to it:"
            ),
            0,
            wx.ALL,
            8,
        )
        self._leveler = wx.CheckBox(
            self._content,
            label="&Even out the levels",
            style=wx.CHK_3STATE | wx.CHK_ALLOW_3RD_STATE_FOR_USER,
        )
        self._leveler.Set3StateValue(_check_state(custom.leveler))
        self._leveler.SetHelpText(
            "Auphonic's leveler: quiet and loud speakers, and quiet and loud passages, "
            "come out at a similar level. Checked is on, unchecked is off, and "
            "indeterminate keeps the preset's choice."
        )
        root.Add(self._leveler, 0, wx.LEFT | wx.RIGHT, 8)
        self._leveler_strength = self._choice(
            root,
            "Leveler strengt&h:",
            "Leveler strength",
            LEVELER_STRENGTHS,
            custom.leveler_strength,
            "How strongly Auphonic evens out levels, from zero to 120 percent. "
            "The preset or Auphonic default leaves this setting unspecified.",
        )
        self._compressor = self._choice(
            root,
            "C&ompression:",
            "Compression",
            COMPRESSOR_METHODS,
            custom.compressor,
            "How strongly Auphonic compresses short-term level changes. "
            "The preset or Auphonic default leaves this setting unspecified.",
        )
        self._filtering = wx.CheckBox(
            self._content,
            label="&Filter the sound",
            style=wx.CHK_3STATE | wx.CHK_ALLOW_3RD_STATE_FOR_USER,
        )
        self._filtering.Set3StateValue(_check_state(custom.filtering))
        self._filtering.SetHelpText(
            "Auphonic's filtering: takes out rumble and other sound below the voice, "
            "and evens out the tone. Checked is on, unchecked is off, and "
            "indeterminate keeps the preset's choice."
        )
        root.Add(self._filtering, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self._filter_method = self._choice(
            root,
            "F&iltering method:",
            "Filtering method",
            FILTER_METHODS,
            custom.filter_method,
            "Choose a high-pass filter, voice AutoEQ, bandwidth extension, or "
            "Studio Voice beta. Bandwidth extension and Studio Voice may need "
            "paid Auphonic credit. The preset or Auphonic default leaves the "
            "filtering method unspecified.",
        )
        self._normalize = self._choice(
            root,
            "Loudness normali&zation:",
            "Loudness normalization",
            TREATMENT_CHOICES,
            custom.normalize,
            "Choose whether to use the preset, turn normalization on, or turn it off.",
        )
        self._loudness_method = self._choice(
            root,
            "Loudness measuremen&t:",
            "Loudness measurement",
            LOUDNESS_METHODS,
            custom.loudness_method,
            "Measure the whole programme, dialogue, or RMS levels for Audible and ACX. "
            "The preset choice leaves the measurement method unchanged.",
        )
        self._loudness = self._choice(
            root,
            "&Loudness target:",
            "Loudness target",
            RMS_TARGETS if custom.loudness_method == "rms" else LOUDNESS_TARGETS,
            custom.loudness,
            "How loud the result is overall. -16 LUFS suits most podcasts; the "
            "broadcast choices suit radio and television. RMS targets use dB RMS "
            "rather than LUFS. Auphonic does the measuring.",
        )
        self._peak = self._choice(
            root,
            "&Peak limit:",
            "Peak limit",
            PEAK_LIMITS,
            custom.max_peak,
            "How loud the loudest moment may be. -1 dB is usual; a lower limit leaves "
            "room for MP3 and AAC encoding and for audiobook stores' rules.",
        )
        self._noise = self._choice(
            root,
            "&Noise reduction:",
            "Noise reduction",
            NOISE_CHOICES,
            custom.noise,
            "How much background noise to take out: off, Auphonic's own choice, or a "
            "fixed strength. Stronger reduction can also change the voice.",
        )
        self._method = self._choice(
            root,
            "Noise reduction &method:",
            "Noise reduction method",
            NOISE_METHODS,
            custom.noise_method,
            "Which kind of noise to take out. Keep only the speech removes music and "
            "every other sound as well, so use it for speech alone.",
        )
        self._hum = self._choice(
            root,
            "H&um reduction frequency:",
            "Hum reduction frequency",
            HUM_FREQUENCIES,
            custom.hum_frequency,
            "Leave hum to the noise reduction setting, detect it automatically, or "
            "choose 50 or 60 Hz. A chosen frequency uses classic noise reduction. "
            "With noise reduction off, it enables classic hum reduction on its own.",
        )
        self._reverb = self._choice(
            root,
            "&Reverb reduction:",
            "Reverb reduction",
            REVERB_AMOUNTS,
            custom.reverb,
            "Takes out the echo of a room, such as a kitchen or a bare office. It works "
            "with a noise reduction method of steady noise, changing noise, or keep only "
            "the speech; with those, Auphonic already reduces reverb fully unless you "
            "choose less here.",
        )
        self._breath = self._choice(
            root,
            "&Breath reduction:",
            "Breath reduction",
            BREATH_AMOUNTS,
            custom.breath,
            "Makes breaths between phrases quieter. It works with a noise reduction "
            "method of changing noise, or keep only the speech.",
        )
        self._second = self._choice(
            root,
            "Also &save as:",
            "Also save as",
            _SECOND,
            second_format,
            "A second format for every result, beside the output format chosen in "
            "Process with Auphonic, such as FLAC to keep and MP3 to share. It needs an "
            "output format chosen there too.",
        )
        self._transcript = wx.CheckBox(self._content, label="Make captions and a &transcript")
        self._transcript.SetValue(transcript)
        self._transcript.SetHelpText(
            "Auphonic's speech recognition writes what is said: captions (an SRT file) "
            "and a plain-text transcript, saved beside the sound. It uses more of your "
            "Auphonic credits, and it needs an output format chosen."
        )
        root.Add(self._transcript, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self._language = self._choice(
            root,
            "Transcript lan&guage:",
            "Transcript language",
            TRANSCRIPT_LANGUAGES,
            language,
            "The language spoken in the recording, so the transcript is written in it.",
        )
        self._shownotes = wx.CheckBox(self._content, label="Generate &chapters and show notes")
        self._shownotes.SetValue(shownotes)
        self._shownotes.SetHelpText(
            "Auphonic listens to the recording and writes chapter marks, which go into "
            "the saved file and a chapters file beside it, and show notes: a subtitle, "
            "a brief and a long summary, and tags, saved as a text file beside the "
            "sound. It needs Make captions and a transcript on, and a paying Auphonic "
            "account: a free account may refuse the production."
        )
        root.Add(self._shownotes, 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        self._content.SetSizer(root)
        outer.Add(self._content, 1, wx.EXPAND)
        _ok_cancel(self, outer, "Keeps these options for this submission.")
        apply_modal_ids(
            self,
            affirmative_id=wx.ID_OK,
            affirmative_label="OK",
            cancel_id=wx.ID_CANCEL,
            cancel_label="Cancel",
        )
        self.SetSizerAndFit(outer)
        self._leveler.Bind(wx.EVT_CHECKBOX, lambda _e: self._sync())
        self._filtering.Bind(wx.EVT_CHECKBOX, lambda _e: self._sync())
        self._normalize.Bind(wx.EVT_CHOICE, lambda _e: self._sync())
        self._loudness_method.Bind(wx.EVT_CHOICE, self._on_loudness_method)
        self._noise.Bind(wx.EVT_CHOICE, lambda _e: self._sync())
        self._method.Bind(wx.EVT_CHOICE, lambda _e: self._sync())
        self._transcript.Bind(wx.EVT_CHECKBOX, lambda _e: self._sync())
        self._sync()
        self._leveler.SetFocus()

    def _choice(
        self,
        root: wx.BoxSizer,
        label: str,
        name: str,
        table: tuple[tuple[Any, str], ...],
        value: Any,
        help_text: str,
    ) -> wx.Choice:
        _label(self._content, root, label)
        control = wx.Choice(self._content, choices=[words for _key, words in table])
        keys = [key for key, _words in table]
        control.SetSelection(keys.index(value) if value in keys else 0)
        control.keys = keys  # type: ignore[attr-defined]
        set_accessible_name(control, name)
        control.SetHelpText(help_text)
        _place(root, control)
        return control

    @staticmethod
    def _value(control: wx.Choice) -> Any:
        keys = control.keys  # type: ignore[attr-defined]
        return keys[max(0, control.GetSelection())]

    def _sync(self) -> None:
        self._leveler_strength.Enable(_check_value(self._leveler) is True)
        self._compressor.Enable(_check_value(self._leveler) is True)
        self._filter_method.Enable(_check_value(self._filtering) is True)
        normalize = self._value(self._normalize) is True
        self._loudness_method.Enable(normalize)
        self._loudness.Enable(normalize)
        self._peak.Enable(normalize)
        noise_on = self._value(self._noise) not in (None, NOISE_AMOUNTS[0][0])
        method = self._value(self._method)
        self._method.Enable(noise_on)
        self._hum.Enable(not noise_on or method in {"", "classic"})
        # Each works only with some methods (Auphonic's API pages), so it is
        # offered only where it would do something.
        self._reverb.Enable(noise_on and method in REVERB_METHODS)
        self._breath.Enable(noise_on and method in BREATH_METHODS)
        self._language.Enable(self._transcript.GetValue())
        self._shownotes.Enable(self._transcript.GetValue())

    def _on_loudness_method(self, _event: Any) -> None:
        old = self._value(self._loudness)
        rms = self._value(self._loudness_method) == "rms"
        table = RMS_TARGETS if rms else LOUDNESS_TARGETS
        keys = [key for key, _label in table]
        self._loudness.SetItems([label for _key, label in table])
        self._loudness.keys = keys  # type: ignore[attr-defined]
        self._loudness.SetSelection(
            keys.index(old) if old in keys else keys.index(-20 if rms else -16)
        )

    def values(self) -> tuple[CustomProcessing, str, bool, str, bool]:
        """``(custom, second_format, transcript, language, shownotes)``."""
        noise_on = self._value(self._noise) not in (None, NOISE_AMOUNTS[0][0])
        method = self._value(self._method)
        custom = CustomProcessing(
            leveler=_check_value(self._leveler),
            filtering=_check_value(self._filtering),
            normalize=self._value(self._normalize),
            loudness_method=self._value(self._loudness_method),
            loudness=self._value(self._loudness),
            max_peak=self._value(self._peak),
            noise=self._value(self._noise),
            noise_method=method,
            # A choice that is dimmed is not sent: it could not do anything.
            reverb=self._value(self._reverb)
            if noise_on and method in REVERB_METHODS
            else REVERB_AMOUNTS[0][0],
            breath=self._value(self._breath)
            if noise_on and method in BREATH_METHODS
            else BREATH_DEFAULT,
            leveler_strength=self._value(self._leveler_strength),
            compressor=self._value(self._compressor),
            filter_method=self._value(self._filter_method),
            hum_frequency=self._value(self._hum) if self._hum.IsEnabled() else None,
        )
        transcript = bool(self._transcript.GetValue())
        return (
            custom,
            self._value(self._second),
            transcript,
            self._value(self._language),
            transcript and bool(self._shownotes.GetValue()),
        )


def _values_on_ok(dialog: Any, title: str, show_modal: Any) -> Any:
    """*dialog*'s values when it closes with OK, else ``None``; never left alive."""
    try:
        shown = show_modal(dialog, title) if show_modal is not None else wx.ID_CANCEL
        return dialog.values() if shown == wx.ID_OK else None  # dialog_button_contract: exempt
    finally:
        dialog.Destroy()


def edit_tags(
    parent: Any,
    extras: AuphonicChoices,
    single: bool,
    source_chapters: tuple[tuple[float, str], ...],
    show_modal: Any,
    refuse: Callable[[str], None],
    announce: Callable[[str], None] | None = None,
) -> AuphonicChoices:
    """Show Tags, Cover and Chapter Marks over *parent*; *extras* updated on OK."""
    dialog = AuphonicTagsDialog(
        parent,
        artist=extras.artist,
        album=extras.album,
        cover=extras.cover,
        chapters=extras.chapters,
        source_chapters=source_chapters,
        single=single,
        pick_cover=pick_cover_file,
        refuse=refuse,
        announce=announce,
        metadata_title=extras.metadata_title,
        subtitle=extras.subtitle,
        summary=extras.summary,
        track=extras.track,
        url=extras.url,
    )
    values = _values_on_ok(dialog, TAGS_TITLE, show_modal)
    if values is None:
        return extras
    artist, album, cover, chapters, metadata_title, subtitle, summary, track, url = values
    return replace(
        extras,
        artist=artist,
        album=album,
        cover=cover,
        chapters=chapters,
        metadata_title=metadata_title,
        subtitle=subtitle,
        summary=summary,
        track=track,
        url=url,
    )


def edit_more(parent: Any, extras: AuphonicChoices, show_modal: Any) -> AuphonicChoices:
    """Show More Auphonic Options over *parent*; *extras* updated on OK."""
    dialog = AuphonicMoreDialog(
        parent,
        custom=extras.custom,
        second_format=extras.second_format,
        transcript=extras.transcript,
        language=extras.language,
        shownotes=extras.shownotes,
    )
    values = _values_on_ok(dialog, MORE_TITLE, show_modal)
    if values is None:
        return extras
    custom, second, transcript, language, shownotes = values
    return replace(
        extras,
        custom=custom,
        second_format=second,
        transcript=transcript,
        language=language,
        shownotes=shownotes,
    )


def pick_cover_file(parent: wx.Window) -> str:
    """A JPEG or PNG chosen in the system's file picker, or ``""``."""
    with wx.FileDialog(
        parent,
        "Choose a cover image",
        wildcard="Pictures (*.jpg;*.jpeg;*.png)|*.jpg;*.jpeg;*.png",
        style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST,
    ) as picker:
        if picker.ShowModal() != wx.ID_OK:  # dialog_button_contract: exempt
            return ""
        return str(Path(picker.GetPath()))
