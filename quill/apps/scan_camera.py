"""Capture from camera: a page, or Face in View for a selfie (qs.md Part 7.1, 7.4).

The window watches the camera on a worker thread, looks at each frame with the
wx-free ``camera_frames`` module, and says only what changes, never more than
once every 1.5 seconds. When the view has been good and still for about a
second it takes the picture by itself (a check box turns that off); Space takes
it at any time and F switches between a page and Face in View.

A page goes into the document like a scanned page: straightened from its four
corners when they are certain, left whole and said so when they are not, and
then read. A selfie is saved in Pictures, Selfies and added as a page that is
not read, so Describe (Ctrl+D) and Copy picture and description (Ctrl+Shift+D)
work on it at once.

Frames are analysed and dropped. Face in View finds where a face is, never whose.
"""

from __future__ import annotations

import json
import logging
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from tempfile import gettempdir
from threading import Event, Lock

import wx

from quill.apps.scan_camera_devices import (
    ROUTE_NAMES,
    frame_size,
    list_cameras,
    open_camera,
    ordered_ways,
)
from quill.apps.scan_camera_notes import quality_note, selfie_caption, view_summary
from quill.apps.scan_camera_tone import GuideTonePlayer
from quill.core.sound_events import SoundEvent
from quill.core.storage import write_json_atomic
from quill.io.scanning import face_model, guide_tone
from quill.ui.accessible_group import GroupedRadioBox
from quill.ui.dialog_contract import apply_modal_ids, bind_close_button, show_message_box
from quill.ui.dpi import dip_size
from quill.ui.picture_preview import PicturePreview

_log = logging.getLogger(__name__)


#: The position tone's ladder, nothing in view (0) to fully in view (9).
class _Frames:
    """camera_frames, imported when the camera is first used rather than with Scan.

    It needs OpenCV, which comes with the ocr extra; importing it at load time
    stopped Scan itself from importing wherever OpenCV is absent (the unit-test
    CI, 2026-12-08), though nothing but the camera ever needs it.
    """

    def __getattr__(self, name):
        from quill.io.scanning import camera_frames

        return getattr(camera_frames, name)


cf = _Frames()

POSITION_CUES = (
    SoundEvent.SCAN_CAMERA_POSITION_0,
    SoundEvent.SCAN_CAMERA_POSITION_1,
    SoundEvent.SCAN_CAMERA_POSITION_2,
    SoundEvent.SCAN_CAMERA_POSITION_3,
    SoundEvent.SCAN_CAMERA_POSITION_4,
    SoundEvent.SCAN_CAMERA_POSITION_5,
    SoundEvent.SCAN_CAMERA_POSITION_6,
    SoundEvent.SCAN_CAMERA_POSITION_7,
    SoundEvent.SCAN_CAMERA_POSITION_8,
    SoundEvent.SCAN_CAMERA_POSITION_9,
)

MODES = ("A &page", "&Face in View, for a selfie")
#: Seconds between frames looked at: enough to guide, little enough to stay cool.
EVERY = 0.15
#: Seconds between position tones.
TONE_EVERY = 0.6
#: The Position sound choices, as saved and as shown. The guiding tone is
#: Jeff's design (C:/QS/sound.md, 2026-12-08): one smooth tone whose side, pitch
#: and loudness say where the page or face is and how far away.
SOUNDS = (
    ("off", "Off"),
    ("beeps", "Rising beeps"),
    ("guide", "Guiding tone (best with headphones)"),
)
#: Seconds the view must stay off before it counts as changed: the next automatic
#: picture, and before that the lock-on chime again. A face at the edge of "big
#: enough" flickered between good and not for a sixth of a second at a time, and
#: each flicker took another selfie (4 in 6 seconds, 2026-12-08).
AWAY_SECONDS = 1.5
UNLOCK_SECONDS = 0.75
#: How long the guiding tone stays quieter after a spoken sentence.
DUCK_SECONDS = 1.5


def saved_sound(saved):
    """The saved Position sound, reading the old Play a position tone check box too."""
    value = saved.get("sound")
    if value in {key for key, _label in SOUNDS}:
        return value
    if "tone" in saved:
        return "beeps" if saved.get("tone") else "off"
    return "guide"


def camera_problem(name, access):
    """The sentence for a camera that would not start."""
    if access == "off":
        return (
            "Windows is not letting desktop apps use the camera. Turn on camera access in "
            "Windows Settings, Privacy and security, Camera, under Let desktop apps access "
            "your camera."
        )
    return (
        f"{name} could not be started. It may be in use by another program, "
        "or not connected. Choose another camera, or close the other program."
    )


def selfie_path(now=None, pictures=None):
    """Pictures\\Selfies\\Selfie 2026-12-08 21-05-03.jpg"""
    when = (now or datetime.now()).strftime("%Y-%m-%d %H-%M-%S")
    folder = (pictures or Path.home() / "Pictures") / "Selfies"
    return folder / f"Selfie {when}.jpg"


def encode(frame, suffix):
    """Image bytes; cv2.imwrite cannot write to a path with non-ASCII letters on Windows."""
    import cv2

    ok, data = cv2.imencode(suffix, frame)
    if not ok:
        raise OSError("The picture could not be encoded.")
    return data.tobytes()


def chosen_camera(cameras, saved):
    """The list position of the saved camera: by name, or by the old saved number."""
    if isinstance(saved, str):
        for i, camera in enumerate(cameras):
            if saved in (camera.key, camera.label):
                return i
        return 0
    if isinstance(saved, int) and not isinstance(saved, bool):
        return max(0, min(saved, len(cameras) - 1))
    return 0


class CameraDialog(wx.Dialog):
    def __init__(self, parent, face=False):
        super().__init__(parent, title="Capture from camera")
        self.scan = parent
        self.settings = Path(parent.settings_path).with_name("camera.json")
        saved = self.read_settings()
        root = wx.BoxSizer(wx.VERTICAL)
        root.Add(wx.StaticText(self, label="&Camera:"), 0, wx.LEFT | wx.RIGHT | wx.TOP, 8)
        # Each camera by the name Windows gives it; how it opens is Scan's business
        # (scan_camera_devices: Media Foundation or DirectShow, whichever works).
        self.cameras = list_cameras()
        self.opened = dict(saved.get("opened") or {})
        self.camera = wx.Choice(self, choices=[camera.label for camera in self.cameras])
        self.camera.SetSelection(chosen_camera(self.cameras, saved.get("camera")))
        self.camera.SetHelpText(
            "Which camera to use, by the name Windows gives it, such as Integrated Webcam. "
            "A document camera, or a phone used as a webcam, has its own name. The last "
            "one you used is chosen."
        )
        root.Add(self.camera, 0, wx.EXPAND | wx.ALL, 8)
        self.mode = GroupedRadioBox(self, label="&What to capture", choices=list(MODES))
        self.mode.SetSelection(1 if face else 0)
        self.mode.SetHelpText(
            "A page is straightened, added to the document and read. Face in View guides "
            "you to centre your face and takes a selfie. F switches between them."
        )
        root.Add(self.mode, 0, wx.EXPAND | wx.ALL, 8)
        self.auto = wx.CheckBox(self, label="&Take the picture by itself when the view is good")
        self.auto.SetValue(bool(saved.get("auto", True)))
        self.auto.SetHelpText(
            "When on, Scan takes the picture once the page or your face has been fully in "
            "view and still for about a second. When off, only Space or Capture takes it."
        )
        root.Add(self.auto, 0, wx.ALL, 8)
        root.Add(wx.StaticText(self, label="Position s&ound:"), 0, wx.LEFT | wx.RIGHT, 8)
        self.sound = wx.Choice(self, choices=[label for _key, label in SOUNDS])
        self.sound.SetSelection([key for key, _label in SOUNDS].index(saved_sound(saved)))
        self.sound.SetHelpText(
            "A sound that helps you line up the picture without waiting for words. "
            "Guiding tone, best with headphones: one smooth tone that comes from the side "
            "the page or your face is on and moves to the middle as you centre it, is "
            "higher when it is too high and lower when too low, and is quiet when too far "
            "away and loud when too close. A two-note chime means hold still. Rising "
            "beeps: a short beep that rises as the view gets better, for one ear or one "
            "speaker. Off: the spoken guidance only."
        )
        root.Add(self.sound, 0, wx.EXPAND | wx.ALL, 8)
        root.Add(wx.StaticText(self, label="&Guidance:"), 0, wx.LEFT | wx.RIGHT, 8)
        self.guidance = wx.TextCtrl(
            self, style=wx.TE_MULTILINE | wx.TE_READONLY, size=dip_size(self, 380, 90)
        )
        self.guidance.SetHelpText(
            "What the camera sees now, the same words Scan says. Review it here at any time."
        )
        root.Add(self.guidance, 1, wx.EXPAND | wx.ALL, 8)
        self.preview = PicturePreview(self, "Camera view", (380, 214))
        self.preview.SetHelpText("What the camera sees, for anyone who can see the screen.")
        root.Add(self.preview, 2, wx.EXPAND | wx.LEFT | wx.RIGHT, 8)
        buttons = wx.BoxSizer(wx.HORIZONTAL)
        self.capture_button = wx.Button(self, label="C&apture (Space)")
        self.capture_button.SetHelpText("Take the picture now, whatever the guidance says.")
        close = wx.Button(self, wx.ID_CANCEL, "Close")
        close.SetHelpText("Stop the camera and go back to Scan. Escape does the same.")
        buttons.Add(self.capture_button, 0, wx.RIGHT, 6)
        buttons.Add(close, 0)
        root.Add(buttons, 0, wx.ALL, 8)
        self.SetSizerAndFit(root)
        apply_modal_ids(self, affirmative_id=wx.ID_CANCEL, cancel_id=wx.ID_CANCEL)
        bind_close_button(self, close, modeless=False)

        self.lock, self.latest, self.view = Lock(), None, None
        self.speaker, self.steady = cf.Speaker(), cf.Steady()
        self.stop = Event()
        self.pool = ThreadPoolExecutor(max_workers=1)
        self.fetching = None
        self.fetch_future = None
        # The download's own cancel, set only when the window closes. It once
        # shared the camera's stop event, which is already set while the model
        # is missing, so a download the user agreed to quit at once and
        # silently, and every visit to Face in View asked again (2026-12-08).
        self.fetch_cancel = Event()
        self.needs_model = False
        self.detector = None
        self.taken = 0
        self.player = GuideTonePlayer()
        self.locked = False
        # After an automatic picture, none other until the view changes: the
        # page or face leaves the good view. Without this, a face held still
        # took a selfie every second and a half (10 in 13 seconds, the first
        # real-camera test, 2026-12-08), and a page would be added again and again.
        self.waiting = False
        self.bad_since = None  # when the view last stopped being good
        self.empty_help = cf.EmptyHelp()
        self.sound_mode = ""
        self.set_sound_mode(SOUNDS[self.sound.GetSelection()][0], quiet=True)
        self.face = face
        self.capture_button.Bind(wx.EVT_BUTTON, lambda _e: self.capture())
        self.camera.Bind(wx.EVT_CHOICE, lambda _e: self.restart())
        self.mode.Bind(wx.EVT_RADIOBOX, lambda _e: self.mode_changed())
        self.sound.Bind(
            wx.EVT_CHOICE, lambda _e: self.set_sound_mode(SOUNDS[self.sound.GetSelection()][0])
        )
        self.Bind(wx.EVT_CHAR_HOOK, self.on_key)
        self.Bind(wx.EVT_WINDOW_DESTROY, self.on_destroy)
        self.camera.SetFocus()
        wx.CallAfter(self.mode_changed)

    # -- settings --------------------------------------------------------------------

    def read_settings(self):
        try:
            data = json.loads(self.settings.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def save_settings(self):
        data = {
            "camera": self.chosen().key,
            "opened": self.opened,
            "auto": self.auto.GetValue(),
            "sound": SOUNDS[self.sound.GetSelection()][0],
        }
        try:
            write_json_atomic(self.settings, data)
        except OSError:
            pass

    # -- the position sound ------------------------------------------------------------

    def set_sound_mode(self, mode, quiet=False):
        """Switch the position sound; the guiding tone falls back to beeps if it cannot play."""
        if mode == "guide" and not self.player.start():
            mode = "beeps"
            self.sound.SetSelection([key for key, _label in SOUNDS].index("beeps"))
            if not quiet:
                self.show(
                    "The guiding tone could not start on this computer, so Scan uses rising beeps."
                )
        if mode != "guide":
            self.player.stop()
        if mode != self.sound_mode:
            _log.info("Camera: position sound is %s", dict(SOUNDS)[mode])
        self.sound_mode = mode
        self.locked = False

    # -- keys ------------------------------------------------------------------------

    def on_key(self, event):
        key = event.GetKeyCode()
        plain = not (event.ControlDown() or event.AltDown() or event.ShiftDown())
        focus = self.FindFocus()
        if plain and key == wx.WXK_SPACE and not isinstance(focus, (wx.CheckBox, wx.Button)):
            self.capture()
            return
        if plain and key in (ord("F"), ord("f")) and not isinstance(focus, wx.Choice):
            self.mode.SetSelection(1 - self.mode.GetSelection())
            self.mode_changed()
            return
        event.Skip()

    # -- the camera ------------------------------------------------------------------

    def mode_changed(self):
        self.face = self.mode.GetSelection() == 1
        _log.info("Camera: capturing %s", "selfies (Face in View)" if self.face else "pages")
        self.speaker, self.empty_help = cf.Speaker(), cf.EmptyHelp()
        self.steady.reset()
        self.needs_model = self.face and not face_model.installed()
        if self.needs_model:
            # Never a dialog here: arrowing onto a radio button selects it, so a
            # question on selection would come up on every pass through the list.
            self.stop_camera()
            _log.info("Camera: Face in View chosen, the face model is not downloaded yet")
            if self.fetching is None:
                self.show(
                    "Face in View needs a small face-finding model, downloaded once. Press "
                    "Space to get it, or choose A page."
                )
            return
        self.restart()

    def ask_for_face_model(self):
        """Space (or Take picture) while the model is missing: ask, then fetch."""
        if self.fetching is not None:
            self.show("The face-finding model is still downloading.")
            return
        answer = show_message_box(
            face_model.QUESTION, "Face in View", wx.YES_NO | wx.ICON_QUESTION, self
        )
        if answer != wx.YES:
            _log.info("Camera: the face model was not downloaded (declined)")
            self.show(
                "The face model was not downloaded. Press Space to ask again, or choose A page."
            )
            return
        _log.info("Camera: downloading the face model to %s", face_model.model_path())
        self.show("Downloading the face-finding model.")
        self.fetching = ThreadPoolExecutor(max_workers=1)
        self.fetch_future = self.fetching.submit(face_model.download, self.fetch_cancel.is_set)
        self.fetch_future.add_done_callback(lambda done: wx.CallAfter(self.model_fetched, done))

    def model_fetched(self, done):
        if self.fetch_cancel.is_set() or not self:
            return
        if self.fetching is not None:
            self.fetching.shutdown(wait=False)
            self.fetching = None
        error = done.exception()
        if error is not None:
            _log.warning("Camera: the face model download failed: %s", error)
            self.show(
                f"The face-finding model could not be downloaded: {error} Press Space to try again."
            )
            return
        _log.info("Camera: the face model is downloaded and checked")
        self.needs_model = False
        if self.face:
            self.show("Face in View is ready.")
            self.restart()
        else:
            self.show("The face-finding model is ready; Face in View can be chosen.")

    def restart(self):
        self.stop_camera()
        self.stop = Event()
        self.pool = ThreadPoolExecutor(max_workers=1)
        camera = self.chosen()
        remembered = (self.opened.get(camera.key) or {}).get("route")
        self.pool.submit(self.watch, camera, remembered, self.face, self.stop)

    def stop_camera(self):
        self.stop.set()
        self.pool.shutdown(wait=False, cancel_futures=True)

    def chosen(self):
        return self.cameras[max(0, self.camera.GetSelection())]

    def watch(self, camera, remembered, face, stop):
        """The worker: read frames, look at each, hand the result to the window."""
        capture, route = open_camera(ordered_ways(camera, remembered))
        name = camera.name or f"Camera {self.camera.GetSelection() + 1}"
        try:
            if route is None:
                from quill.apps.scan_system import camera_access

                _log.warning("Camera: %s would not open by any route (%s)", name, camera.ways)
                wx.CallAfter(self.failed, camera_problem(name, camera_access()))
                return
            width, height = frame_size(capture)
            _log.info(
                "Camera: %s opened through %s at %d by %d, for %s",
                name,
                ROUTE_NAMES.get(route, route),
                width,
                height,
                "selfies" if face else "pages",
            )
            wx.CallAfter(self.camera_opened, camera.key, route, width, height)
            detect = face_model.detector() if face else None
            last_tone = 0.0
            while not stop.is_set():
                ok, frame = capture.read()
                if not ok or frame is None:
                    _log.warning("Camera: %s stopped giving pictures", name)
                    wx.CallAfter(self.failed, camera_problem(name, ""))
                    return
                view = cf.look_at_faces(frame, detect) if face else cf.look_at_page(frame)
                sentence = cf.face_guidance(view) if face else cf.page_guidance(view)
                now = time.monotonic()
                with self.lock:
                    self.latest, self.view = frame, view
                wx.CallAfter(self.seen, view, sentence, now, stop)
                if self.sound_mode == "guide":
                    # Every Scan sound follows Play sound cues; the tone too.
                    hear = getattr(getattr(self.scan, "options", None), "sound_cues", True)
                    aim = hear and not self.waiting
                    self.player.aim(guide_tone.target_for(view) if aim else None)
                elif (
                    self.sound_mode == "beeps"
                    and not self.waiting
                    and now - last_tone >= TONE_EVERY
                ):
                    last_tone = now
                    self.play_tone(cf.closeness(view))
                stop.wait(EVERY)
        finally:
            capture.release()

    def camera_opened(self, key, route, width, height):
        """Remember how this camera opened, so next time that way is tried first."""
        self.opened[key] = {"route": route, "width": width, "height": height}

    def play_tone(self, closeness):
        """One step of the position tone, as a Scan sound (scan_camera_position_N).

        A sound file rather than the Windows beep, so it follows Play sound cues,
        the chosen output and sound schemes, and can be heard on its own.
        """
        step = max(0, min(9, round(closeness * 9)))
        self.scan.cue(POSITION_CUES[step])

    # -- on the UI thread ----------------------------------------------------------------

    def failed(self, sentence):
        if not self:
            return
        self.show(sentence)

    def seen(self, view, sentence, now, stop):
        if stop.is_set() or not self:
            return
        self.preview.show_frame(cf.preview_of(self.latest))
        if view.good:
            self.bad_since = None
        elif self.bad_since is None:
            self.bad_since = now
        off_for = 0.0 if self.bad_since is None else now - self.bad_since
        if self.waiting:
            # "Selfie taken..." stays in the box, not spoken over, until the view
            # has truly changed: off for AWAY_SECONDS, not a flicker.
            self.steady.reset()
            if off_for < AWAY_SECONDS:
                return
            self.waiting = False
            _log.info("Camera: the view changed, ready for the next picture")
        if self.guidance.GetValue() != sentence:
            self.guidance.SetValue(sentence)
            _log.info("Camera guidance: %s [%s]", sentence, view_summary(view))
        hint = self.empty_help.next(  # timed from the first empty frame, every frame
            cf.nothing_in_view(view), now, cf.FACE_HELP if self.face else cf.PAGE_HELP
        )
        spoken = self.speaker.next(sentence, now) or hint
        if spoken:
            self.player.duck(DUCK_SECONDS)
            self.scan.say(spoken)
        if view.good and not self.locked and self.sound_mode != "off":
            _log.info("Camera: lined up, lock-on chime")
            self.scan.cue(SoundEvent.SCAN_CAMERA_LOCKED)
        if view.good:
            self.locked = True
        elif off_for >= UNLOCK_SECONDS:
            self.locked = False
        if self.steady.update(view.good, cf.where_of(view), now) and self.auto.GetValue():
            self.steady.reset()
            _log.info("Camera: taking the %s by itself", "selfie" if self.face else "page")
            self.capture()

    def show(self, sentence):
        self.guidance.SetValue(sentence)
        self.scan.say(sentence)

    def capture(self):
        if self.needs_model:
            self.ask_for_face_model()
            return
        with self.lock:
            frame, view = self.latest, self.view
        if frame is None:
            self.show("The camera has not shown a picture yet.")
            return
        self.steady.reset()
        self.waiting = True  # quiet, and no automatic picture, until the view changes
        self.player.aim(None)  # the tone fades under the shutter
        try:
            if self.face:
                self.take_selfie(frame, view)
            else:
                self.take_page(frame, view)
        except OSError as error:
            self.show(f"The picture could not be saved: {error}")

    def take_page(self, frame, view):
        folder = Path(gettempdir()) / "quill-scan-camera"
        folder.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now().strftime("%Y%m%d-%H%M%S-%f")
        page = cf.straighten(frame, view.corners) if view is not None else None
        note = (
            "" if page is not None else "The corners were not certain, so the page is not cropped."
        )
        path = folder / f"camera-{stamp}.png"
        path.write_bytes(encode(page if page is not None else frame, ".png"))
        self.scan.cue(SoundEvent.SCAN_CAMERA_SHUTTER)
        self.taken += 1
        _log.info("Camera: page %d taken", self.taken)
        taken = f"Page taken.{quality_note(view, face=False)} For the next, move it out of view."
        self.guidance.SetValue(taken + (f" {note}" if note else ""))
        then = (lambda: self.scan.say(note)) if note else None
        self.scan.add_pictures([path], "from the camera", then)

    def take_selfie(self, frame, view=None):
        when = datetime.now()
        path = selfie_path(when)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(encode(frame, ".jpg"))
        self.scan.cue(SoundEvent.SCAN_CAMERA_SHUTTER)
        self.taken += 1
        _log.info("Camera: selfie %d taken", self.taken)
        self.show(
            f"Selfie taken.{quality_note(view, face=True)} Saved in Pictures, Selfies. "
            "For another, move out of view and back, or press Space."
        )
        caption = selfie_caption(path, view, when)
        self.scan.add_pictures([path], "from the camera", read=False, caption=caption)

    def finish(self):
        """Stop the camera and keep the choices. Safe to call twice."""
        if not self.stop.is_set():
            _log.info("Camera: window closed after %d picture(s)", self.taken)
        self.stop_camera()
        self.player.stop()
        self.fetch_cancel.set()
        if self.fetching is not None:
            _log.info("Camera: the face model download was cancelled (window closed)")
            self.fetching.shutdown(wait=False, cancel_futures=True)
            self.fetching = None
        self.save_settings()

    def on_destroy(self, event):
        if event.GetEventObject() is self:
            self.finish()
        event.Skip()


class ScanCamera:
    def camera_commands(self):
        return [
            ("camera", "Capture from &camera...\tCtrl+Shift+C", self.capture_from_camera),
            (
                "selfie",
                "Take a selfie with Face &in View...",
                lambda: self.capture_from_camera(True),
            ),
        ]

    def capture_from_camera(self, face=False):
        from quill.ui.dialog_contract import show_modal_dialog

        with CameraDialog(self, face=face) as dialog:
            try:
                show_modal_dialog(dialog, "Capture from camera")
            finally:
                dialog.finish()
