"""Apply or Drop, for the stash chosen in Manage Stashes (#4706 row 6).

Tools > Local Git > Manage Stashes lists the stashes; choosing one opens a
two-item menu. That menu used to say "Apply" and "Drop" with no access keys,
ran git in the menu handler with the window frozen, dropped a stash -- which
cannot be undone -- without asking, and let a git failure escape as an
exception with nothing said. Now:

* the items are **&Apply** and **&Drop...**, so A and D choose them;
* **Drop asks first**, naming the stash, and No is the default answer;
* git runs on the frame's task manager, and the window stays live;
* both say how it ended: "Applied stash@{0}", "Dropped stash@{0}", or
  "Could not apply stash@{0}: <git's own words>", spoken and shown.

:class:`~quill.ui.main_frame_local_git.LocalGitMixin` inherits this.
"""

from __future__ import annotations

from typing import Any

from quill.ui.background_route import run_off_ui_thread

__all__ = ["LocalGitStashActionsMixin"]

_TITLE = "Manage Stashes"


class LocalGitStashActionsMixin:
    """The Apply / Drop menu and what each choice does."""

    def _local_git_stash_menu(self, root: str, stash: Any) -> None:
        """Offer Apply and Drop for *stash*, then do the one chosen.

        The choice is acted on after the menu has closed: a confirmation
        opened from inside a popup menu's own event is a modal inside a modal
        loop, and on Windows that can leave focus nowhere.
        """
        wx = self._wx  # type: ignore[attr-defined]
        menu = wx.Menu()
        apply_id, drop_id = wx.NewIdRef(), wx.NewIdRef()
        menu.Append(apply_id, "&Apply")
        menu.Append(drop_id, "&Drop...")
        picked: list[int] = []
        menu.Bind(wx.EVT_MENU, lambda event: picked.append(int(event.GetId())))
        try:
            self.frame.PopupMenu(menu)  # type: ignore[attr-defined]
        finally:
            menu.Destroy()
        if not picked:
            return
        if picked[0] == int(apply_id):
            self._local_git_apply_stash(root, stash)
        elif picked[0] == int(drop_id):
            self._local_git_drop_stash(root, stash)

    def _local_git_apply_stash(self, root: str, stash: Any) -> None:
        from quill.core.local_git import stash_apply

        self._local_git_stash_run(root, stash, stash_apply, "Applying", "Applied", "apply")

    def _local_git_drop_stash(self, root: str, stash: Any) -> None:
        from quill.core.local_git import stash_drop

        wx = self._wx  # type: ignore[attr-defined]
        described = f"{stash.ref}: {stash.message}" if stash.message else str(stash.ref)
        answer = self._show_message_box(  # type: ignore[attr-defined]
            f"Drop {described}?\n\n"
            "The changes saved in this stash are deleted. This cannot be undone.",
            "Drop Stash",
            wx.YES_NO | wx.NO_DEFAULT | wx.ICON_WARNING,
        )
        if answer not in (wx.YES, wx.ID_YES):
            self._set_status("Drop cancelled")  # type: ignore[attr-defined]
            return
        self._local_git_stash_run(root, stash, stash_drop, "Dropping", "Dropped", "drop")

    def _local_git_stash_run(
        self, root: str, stash: Any, action: Any, doing: str, did: str, verb: str
    ) -> None:
        ref = str(stash.ref)
        runner = self._local_git_runner()  # type: ignore[attr-defined]
        self._set_status(f"{doing} {ref}...")  # type: ignore[attr-defined]

        def failed(error: BaseException) -> None:
            wx = self._wx  # type: ignore[attr-defined]
            message = f"Could not {verb} {ref}: {error}"
            self._set_status(message)  # type: ignore[attr-defined]
            self._show_message_box(message, _TITLE, wx.ICON_ERROR | wx.OK)  # type: ignore[attr-defined]

        run_off_ui_thread(
            self,
            f"git-stash-{verb}",
            lambda: action(root, ref, runner=runner),
            lambda _result: self._set_status(f"{did} {ref}"),  # type: ignore[attr-defined]
            failed,
        )
