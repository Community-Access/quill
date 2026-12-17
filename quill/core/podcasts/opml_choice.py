"""Choosing which podcasts an OPML import brings in.

A subscription list exported from another app is rarely wanted whole: a
decade of listening carries shows long abandoned, a whole folder of news that
somebody only ever followed for an election, a network's twenty spin-offs.
The import window lists every podcast the file names, each row saying its own
state ("Included: ..." or "Left out: ..."), and this module decides what those
rows hold and what the import does with them:

- **Everything new starts included**, so the default stays one keystroke:
  open the file, press Enter, and the whole list comes in as it always did.
- **Already followed shows start left out**, and say so. Including one does
  not subscribe twice: it files the show into the file's folder as well.
  One the file leaves at the top level has nothing to bring, so it stays out.
- **A filter** narrows the rows by words in the title, the folder or the
  address -- every word must match somewhere -- and a **folder** narrows them
  to one folder of the file and everything inside it. Include, Leave Out and
  Invert act on exactly the rows shown, so "type cbc, leave these out" is
  two steps on a thousand-row file.
- **The summary counts the whole import**, never only the filtered view.

The choice lives only as long as the window's one import; nothing is saved.
wx-free and strict-typed: :mod:`quill.ui.podcasts.opml_import_chooser` shows it.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field

from quill.core.counted import plural
from quill.core.podcasts.opml_import import ImportCandidate, ImportPlan, normalize_feed_url

__all__ = [
    "INCLUDED",
    "LEFT_OUT",
    "ChoiceRow",
    "ImportChoice",
    "folder_label",
]

#: The two words a row starts with. A row says its own state, so a screen
#: reader reads it as ordinary text (no check box, no second column).
INCLUDED = "Included"
LEFT_OUT = "Left out"
#: What a row the listener cannot include starts with.
FOLLOWED = "Already followed"

Folder = tuple[str, ...]


def folder_label(path: Sequence[str]) -> str:
    """``News / Canada``; the top level when the path is empty."""
    return " / ".join(path) if path else "the top level"


@dataclass(slots=True)
class ChoiceRow:
    """One podcast the file names, once, with every folder it puts it in."""

    key: str
    title: str
    feed_url: str
    folders: list[Folder] = field(default_factory=list)
    followed: bool = False
    #: Another feed in the file or the library carries the same name.
    same_name: bool = False
    included: bool = True

    @property
    def can_include(self) -> bool:
        """A new show always can; a followed one only if the file files it somewhere."""
        return not self.followed or any(self.folders)

    def in_folder(self, folder: Folder) -> bool:
        size = len(folder)
        return any(path[:size] == folder for path in self.folders)

    def matches(self, words: Sequence[str]) -> bool:
        if not words:
            return True
        haystack = " ".join([
            self.title,
            self.feed_url,
            *(folder_label(path) for path in self.folders if path),
        ]).casefold()
        return all(word in haystack for word in words)

    def where(self) -> str:
        """``, in News`` / ``, in News and Tech`` / ``""`` at the top level only."""
        if not any(self.folders):
            return ""
        names = [folder_label(path) for path in self.folders]
        if len(names) == 1:
            return f", in {names[0]}"
        if len(names) == 2:
            return f", in {names[0]} and {names[1]}"
        return f", in {names[0]} and {plural(len(names) - 1, 'other folder')}"

    def text(self) -> str:
        """The row as the list shows it -- and as a screen reader reads it."""
        if not self.can_include:
            return f"{FOLLOWED}: {self.title}"
        state = INCLUDED if self.included else LEFT_OUT
        tail = ""
        if self.followed:
            tail = ", already followed" + (", filed here too" if self.included else "")
        elif self.same_name:
            tail = ", shares its name with another feed"
        return f"{state}: {self.title}{self.where()}{tail}"


class ImportChoice:
    """Which rows an import brings in, the filter over them, and what to say."""

    def __init__(self, plan: ImportPlan) -> None:
        flagged = set(plan.same_title_different_feed)
        self.rows: list[ChoiceRow] = []
        for candidate in plan.new:
            self.rows.append(self._row(plan, candidate, same_name=_label(candidate) in flagged))
        for candidate in plan.already_followed:
            row = self._row(plan, candidate, followed=True)
            row.included = False
            self.rows.append(row)
        self._file_folders: list[Folder] = [tuple(path) for path in plan.folders]
        self._words: list[str] = []
        self._text = ""
        self._folder: Folder | None = None
        self.visible: list[int] = list(range(len(self.rows)))

    @staticmethod
    def _row(
        plan: ImportPlan,
        candidate: ImportCandidate,
        *,
        followed: bool = False,
        same_name: bool = False,
    ) -> ChoiceRow:
        key = normalize_feed_url(candidate.feed_url)
        paths = plan.folder_placements.get(key) or [candidate.folder_path]
        folders: list[Folder] = []
        for path in paths:
            if tuple(path) not in folders:
                folders.append(tuple(path))
        return ChoiceRow(
            key=key,
            title=candidate.title,
            feed_url=candidate.feed_url,
            folders=folders,
            followed=followed,
            same_name=same_name,
        )

    # -- counts ---------------------------------------------------------------

    @property
    def new_total(self) -> int:
        return sum(1 for row in self.rows if not row.followed)

    @property
    def new_included(self) -> int:
        return sum(1 for row in self.rows if row.included and not row.followed)

    @property
    def followed_included(self) -> int:
        return sum(1 for row in self.rows if row.included and row.followed)

    @property
    def filtered(self) -> bool:
        return bool(self._words) or self._folder is not None

    @property
    def everything_new_included(self) -> bool:
        return self.new_included == self.new_total

    def nothing_chosen(self) -> bool:
        """True when there was something to choose and nothing is included.

        A file with nothing new at all still imports -- that is how a listener
        learns, in the report, that every show in it is already followed.
        """
        return bool(self.new_total) and not self.new_included and not self.followed_included

    def count_sentence(self) -> str:
        """``128 of 140 included.`` -- the whole import, never the filtered view."""
        return f"{self.new_included} of {self.new_total} included.{self._followed_note()}"

    def _followed_note(self) -> str:
        if not self.followed_included:
            return ""
        return f" {plural(self.followed_included, 'show')} you follow filed here too."

    def summary(self) -> str:
        """The line under the heading: what pressing Import will do now."""
        if not self.rows:
            return "Nothing new to import."
        if not self.new_total:
            if self.followed_included:
                return (
                    f"Nothing new to import. Filing {plural(self.followed_included, 'show')} "
                    "you already follow into the file's folders."
                )
            return "Nothing new to import: you already follow every podcast in this file."
        if self.nothing_chosen():
            if self.new_total == 1:
                return "Nothing included: the one podcast is left out."
            return f"Nothing included: all {self.new_total} podcasts are left out."
        folders = len(self.folders_to_create())
        said = (
            f"Importing {self.new_included} of {plural(self.new_total, 'podcast')}"
            + (f" into {plural(folders, 'folder')}" if folders else "")
            + "."
        )
        if self.followed_included:
            said += (
                f" Filing {plural(self.followed_included, 'show')} you already follow "
                "into the file's folders."
            )
        return said

    def import_label(self) -> str:
        """The Import button names its count, with its access key kept on I."""
        if not self.new_total or self.nothing_chosen():
            return "&Import"
        return f"&Import {plural(self.new_included, 'Podcast')}"

    # -- filter ---------------------------------------------------------------

    @property
    def filter_text(self) -> str:
        return self._text

    @property
    def folder(self) -> Folder | None:
        return self._folder

    def set_filter(self, text: str) -> None:
        self._text = text
        self._words = text.casefold().split()
        self._refilter()

    def set_folder(self, folder: Sequence[str] | None) -> None:
        self._folder = tuple(folder) if folder is not None else None
        self._refilter()

    def _refilter(self) -> None:
        folder = self._folder
        self.visible = [
            index
            for index, row in enumerate(self.rows)
            if row.matches(self._words) and (folder is None or row.in_folder(folder))
        ]

    def folder_choices(self) -> list[tuple[Folder, int]]:
        """Every folder of the file that holds a podcast, with how many, in file order."""
        seen: list[Folder] = []
        for path in self._file_folders:
            if path not in seen:
                seen.append(path)
        for row in self.rows:
            for path in row.folders:
                for depth in range(1, len(path) + 1):
                    if path[:depth] not in seen:
                        seen.append(path[:depth])
        counted = [(path, sum(1 for row in self.rows if row.in_folder(path))) for path in seen]
        return [(path, count) for path, count in counted if count]

    def filter_sentence(self) -> str:
        """What the filter found, said once typing pauses."""
        shown = len(self.visible)
        where = f" in {folder_label(self._folder)}" if self._folder is not None else ""
        if not shown:
            return f"No podcasts match{where}."
        if not self.filtered:
            return f"Showing all {plural(shown, 'podcast')}."
        if self._words:
            return f"{plural(shown, 'podcast')} match{'es' if shown == 1 else ''}{where}."
        return f"{plural(shown, 'podcast')}{where}."

    # -- changes --------------------------------------------------------------

    def toggle(self, index: int) -> str:
        """Include or leave out one row; returns the sentence to speak."""
        row = self.rows[index]
        if not row.can_include:
            return (
                f"{row.title} is already followed, and this file gives it no folder, "
                "so there is nothing to import."
            )
        row.included = not row.included
        state = INCLUDED if row.included else LEFT_OUT
        return f"{state}. {self.count_sentence()}"

    def set_shown(self, included: bool) -> str:
        """Include, or leave out, exactly the rows shown."""
        changed = 0
        for index in self.visible:
            row = self.rows[index]
            if row.can_include and row.included != included:
                row.included = included
                changed += 1
        if changed and not self.filtered:
            if included:
                return f"Included all {self.new_total}.{self._followed_note()}"
            return f"Left out all {self.new_total}."
        return self._bulk(("Included " if included else "Left out ") + self._scope(), changed)

    def invert_shown(self) -> str:
        changed = 0
        for index in self.visible:
            row = self.rows[index]
            if row.can_include:
                row.included = not row.included
                changed += 1
        if not self.filtered:
            return self._bulk("Inverted", changed)
        return self._bulk("Inverted " + self._scope(), changed)

    def _scope(self) -> str:
        return f"the {plural(len(self.visible), 'podcast')} shown"

    def _bulk(self, did: str, changed: int) -> str:
        if not changed:
            return f"No change. {self.count_sentence()}"
        return f"{did}. {self.count_sentence()}"

    # -- applying -------------------------------------------------------------

    def folders_to_create(self) -> list[list[str]]:
        """The file's folders the import still needs, in file order.

        A folder stays when an included podcast lives in it or below it, or
        when the file left it empty to begin with -- so an import of
        everything brings the file's structure whole, and leaving out every
        show in a folder leaves out the folder too.
        """
        kept: list[list[str]] = []
        for path in self._file_folders:
            holders = [row for row in self.rows if row.in_folder(path)]
            if not holders or any(row.included for row in holders):
                kept.append(list(path))
        return kept

    def restrict(self, plan: ImportPlan) -> ImportPlan:
        """A copy of *plan* that imports only what is included. *plan* is untouched."""
        included = {row.key for row in self.rows if row.included}
        left_out = {
            f"{row.title} ({row.feed_url})"
            for row in self.rows
            if not row.included and not row.followed
        }
        return ImportPlan(
            new=[c for c in plan.new if normalize_feed_url(c.feed_url) in included],
            duplicates_in_library=list(plan.duplicates_in_library),
            duplicates_in_file=list(plan.duplicates_in_file),
            same_title_different_feed=[
                label for label in plan.same_title_different_feed if label not in left_out
            ],
            unusable=list(plan.unusable),
            folders=self.folders_to_create(),
            folder_placements={
                key: [list(path) for path in paths]
                for key, paths in plan.folder_placements.items()
                if key in included
            },
            already_followed=list(plan.already_followed),
        )

    def left_out_titles(self) -> list[str]:
        return [row.title for row in self.rows if not row.included and not row.followed]

    def rows_text(self, indices: Iterable[int] | None = None) -> list[str]:
        chosen = self.visible if indices is None else indices
        return [self.rows[index].text() for index in chosen]


def _label(candidate: ImportCandidate) -> str:
    return f"{candidate.title} ({candidate.feed_url})"
