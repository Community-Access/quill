"""Classic playlist operations, all reference-only."""

from __future__ import annotations


class PlayerClassicActionsMixin:
    def _classic_add_location(self):
        from quill.apps.player_address import address_problem, title_for_address
        from quill.core.media.player_playlist import add_items

        value = self._prompt_text("Add Location", "HTTPS media address:", "")
        if not value:
            return
        from urllib.parse import urlsplit

        try:
            parts = urlsplit(value)
            problem = address_problem(value)
            if parts.username is not None or parts.password is not None:
                problem = "Credentials in playlist addresses are not supported."
        except ValueError:
            problem = "Invalid HTTPS address."
        if problem:
            self._announce(problem)
            return
        old = self._playlist
        selected = self._selected_rows()
        after = selected[-1] if selected else None
        items, rows = add_items(old, [(title_for_address(value), ("load", value))], after=after)
        current = self._playlist_index
        if after is not None and current > after:
            current += 1
        self._edit_playlist(items, current, "add location")
        self._select_playlist_rows(rows)
        self._announce("Location added. Playback unchanged.")

    def _classic_crop(self):
        rows = self._selected_rows()
        if not rows:
            self._announce("Select tracks to keep.")
            return
        self._classic_remove_rows([i for i in range(len(self._playlist)) if i not in rows])

    def _classic_remove_rows(self, rows):
        from quill.core.media.player_playlist import remove_rows

        if not rows:
            self._announce("Nothing to remove.")
            return
        items, current = remove_rows(self._playlist, rows, self._playlist_index)
        self._edit_playlist(items, current, f"remove {len(rows)} references")
        pending = getattr(self, "_continue_row", -1)
        if pending >= 0:
            self._continue_row = -1 if pending in rows else pending - sum(r < pending for r in rows)
        if items:
            self._select_playlist_rows([min(rows[0], len(items) - 1)])
        self._announce(
            f"Removed {len(rows)} playlist references, files unchanged. Undo restores them."
        )

    def _classic_remove_missing(self):
        from pathlib import Path

        import wx

        from quill.core.media.player_playlist import item_path

        # Only a definite missing local file, never a URL, network share,
        # unavailable volume or permission error. No file is deleted.
        snapshot = tuple(self._playlist)
        missing = []
        for row, item in enumerate(snapshot):
            text = item_path(item)
            if not text or "://" in text or text.startswith(("\\\\", "//")):
                continue
            path = Path(text)
            try:
                from quill.apps.player_session import _local

                if (
                    _local(text) is None
                    or any(
                        p.is_symlink() or (hasattr(p, "is_junction") and p.is_junction())
                        for p in (path, *path.parents)
                    )
                    or not path.parent.is_dir()
                ):
                    continue
                path.stat()
            except FileNotFoundError:
                missing.append(row)
            except OSError:
                continue
        if not missing:
            self._announce("No definitively missing local files.")
            return
        if (
            self._show_message_box(
                f"Remove {len(missing)} missing references? Files will not be deleted.",
                "Remove Missing References",
                wx.YES_NO | wx.NO_DEFAULT,
            )
            != wx.ID_YES
        ):
            return
        if len(snapshot) != len(self._playlist) or any(
            a is not b for a, b in zip(snapshot, self._playlist, strict=True)
        ):
            self._announce("Playlist changed. Run Remove Missing References again.")
            return
        self._classic_remove_rows(missing)

    def _classic_reverse(self):
        if len(self._playlist) > 1:
            self._reorder(list(reversed(self._playlist)), "reverse", "Order reversed")
        else:
            self._announce("Nothing to reverse.")
