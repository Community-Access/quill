"""Compare's one set of whitespace and line-ending options.

Compare with File, the Compare window, the Compare Options prompt, the toggle
and the open-documents session all read and write ``_compare_options``.
"""

from __future__ import annotations

from typing import Any


class CompareOptionsMixin:
    def _compare_effective_options(self) -> Any:
        """The one whitespace/line-ending configuration every compare uses.

        Compare with File, the Compare window, the Compare Options prompt and
        the open-documents session all read and write ``_compare_options``.
        """
        from quill.core.compare_service import CompareOptions

        opts = getattr(self, "_compare_options", None)
        if opts is None:
            opts = CompareOptions(ignore_trailing_whitespace=True, ignore_line_endings=True)
            self._compare_options = opts
        return opts

    def compare_toggle_ignore_whitespace(self) -> None:
        from dataclasses import replace

        opts = self._compare_effective_options()
        if opts.ignore_all_whitespace:
            self._compare_options = replace(
                opts, ignore_all_whitespace=False, ignore_trailing_whitespace=False
            )
            msg = "Whitespace comparison: exact"
        elif opts.ignore_trailing_whitespace:
            self._compare_options = replace(opts, ignore_all_whitespace=True)
            msg = "Whitespace comparison: ignore all"
        else:
            self._compare_options = replace(opts, ignore_trailing_whitespace=True)
            msg = "Whitespace comparison: ignore trailing"
        self._announce(msg)
        self._set_status(msg)

    def open_compare_options(self) -> None:
        from dataclasses import replace

        wx = self._wx
        trailing = (
            self._show_message_box(
                "Ignore trailing spaces while comparing?",
                "Compare Options",
                wx.ICON_QUESTION | wx.YES_NO | wx.NO_DEFAULT,
            )
            == wx.YES
        )
        endings = (
            self._show_message_box(
                "Ignore line-ending differences (CRLF vs LF)?",
                "Compare Options",
                wx.ICON_QUESTION | wx.YES_NO | wx.NO_DEFAULT,
            )
            == wx.YES
        )
        self._compare_options = replace(
            self._compare_effective_options(),
            ignore_trailing_whitespace=trailing,
            ignore_line_endings=endings,
        )
        session = self._compare_session
        if session is not None:
            self._start_compare_session(session.source_documents, tab_indexes=session.tab_indexes)
        self._set_status("Updated compare options")

    def _compare_summary_ignores_trailing(self) -> bool:
        opts = self._compare_effective_options()
        return bool(
            opts.ignore_trailing_whitespace
            or opts.ignore_leading_trailing_whitespace
            or opts.ignore_all_whitespace
        )

    def _normalize_compare_line(self, line: str) -> str:
        normalized = line
        opts = self._compare_effective_options()
        if opts.ignore_line_endings:
            normalized = normalized.rstrip("\r\n")
        if opts.ignore_all_whitespace:
            normalized = "".join(normalized.split())
        elif opts.ignore_leading_trailing_whitespace:
            normalized = normalized.strip()
        elif opts.ignore_trailing_whitespace:
            normalized = normalized.rstrip()
        return normalized
