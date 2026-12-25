"""The customizations Verbosity Preferences is working on (#4702 C102).

The preferences panel opens nine dialogs. Each used to be handed a fresh,
empty object and its answer was dropped when it closed: the token editor always
opened on the built-in wording, Import threw the imported profile away, Safe
Mode's reset buttons reset nothing. This module is the one place those dialogs
now read from and commit to, so the panel's launchers stay thin and every
outcome sentence is produced beside the change it describes.

Every mutating method returns the sentence to announce. A method that found
nothing to change says so rather than claiming a change: "nothing to reset" is
an answer, and "reset" for a verb that had no override is not a true one.

Pure and wx-free.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping

from quill.core.verbosity.channels import Channel
from quill.core.verbosity.data_order import DataOrder
from quill.core.verbosity.library import TemplateLibrary, TemplateSource
from quill.core.verbosity.profiles import CustomProfile
from quill.core.verbosity.qvp import QVPInstallResult
from quill.core.verbosity.storage import VerbosityCustomData
from quill.core.verbosity.verbs import VerbSpec

__all__ = ["VerbosityWorkingState", "count_noun"]


def count_noun(count: int, singular: str, plural: str | None = None) -> str:
    """``1 override`` / ``2 overrides``: spelled out, never ``override(s)``."""
    return f"{count} {singular if count == 1 else (plural or singular + 's')}"


class VerbosityWorkingState:
    """Current verbosity customizations, and the edits the dialogs make to them."""

    def __init__(self, data: VerbosityCustomData | None = None) -> None:
        self.data = data if data is not None else VerbosityCustomData()
        self._library: TemplateLibrary | None = None
        self._pack_ids: set[str] = set()

    # -- per-verb wording ---------------------------------------------------

    def template_for(self, verb: VerbSpec) -> str:
        """The wording in force for ``verb``: the user's, else the built-in."""
        return self.data.per_verb_overrides.get(verb.id, verb.default_template)

    def has_custom_template(self, verb: VerbSpec) -> bool:
        return verb.id in self.data.per_verb_overrides

    def set_template(self, verb: VerbSpec, template: str) -> str:
        """Commit the token editor's result for ``verb``."""
        if template == verb.default_template:
            if self.data.per_verb_overrides.pop(verb.id, None) is None:
                return f"{verb.human_name} already uses its built-in announcement."
            return f"{verb.human_name} is back to its built-in announcement."
        if self.data.per_verb_overrides.get(verb.id) == template:
            return f"No change to the announcement for {verb.human_name}."
        self.data.per_verb_overrides[verb.id] = template
        return f"Saved the announcement for {verb.human_name}."

    # -- data order ---------------------------------------------------------

    def order_for(self, verb: VerbSpec) -> DataOrder | None:
        """The field order in force for ``verb``, or ``None`` if it has none."""
        default = verb.default_data_order
        if default is None:
            return None
        saved = self.data.data_order.get(verb.id)
        if not saved:
            return default
        return DataOrder(default.verb_id, tuple(saved), default.separator)

    def set_order(self, verb: VerbSpec, order: DataOrder) -> str:
        """Commit the data-order dialog's result for ``verb``."""
        default = verb.default_data_order
        if default is not None and tuple(order.fields) == tuple(default.fields):
            if self.data.data_order.pop(verb.id, None) is None:
                return f"{verb.human_name} already uses its built-in field order."
            return f"{verb.human_name} is back to its built-in field order."
        if self.data.data_order.get(verb.id) == list(order.fields):
            return f"No change to the field order for {verb.human_name}."
        self.data.data_order[verb.id] = list(order.fields)
        return f"Saved the field order for {verb.human_name}: {', '.join(order.fields)}."

    # -- per-chord wording --------------------------------------------------

    @property
    def chord_overrides(self) -> dict[str, str]:
        return dict(self.data.per_chord_overrides)

    def set_chord_overrides(self, overrides: Mapping[str, str]) -> str:
        self.data.per_chord_overrides = dict(overrides)
        return f"{count_noun(len(overrides), 'per-chord override')} set."

    # -- Safe Mode resets ---------------------------------------------------

    def reset_verb(self, verb: VerbSpec) -> str:
        """Drop ``verb``'s custom wording and field order."""
        had_template = self.data.per_verb_overrides.pop(verb.id, None) is not None
        had_order = self.data.data_order.pop(verb.id, None) is not None
        if not (had_template or had_order):
            return f"Nothing to reset: {verb.human_name} already uses its built-in announcement."
        return f"Reset {verb.human_name} to its built-in announcement."

    def reset_chords_for(self, verb: VerbSpec, chords: Iterable[str]) -> str:
        """Drop the per-chord wording of every chord in ``chords`` (the ones that fire ``verb``)."""
        removed = [
            chord for chord in chords if self.data.per_chord_overrides.pop(chord, None) is not None
        ]
        if not removed:
            return f"Nothing to reset: no chord that fires {verb.human_name} has its own wording."
        return (
            f"Reset {count_noun(len(removed), 'per-chord override')} "
            f"for {verb.human_name}: {', '.join(removed)}."
        )

    def restore_builtin(self) -> str:
        """Drop every custom wording, field order and saved template."""
        total = (
            len(self.data.per_verb_overrides)
            + len(self.data.per_chord_overrides)
            + len(self.data.data_order)
            + len(self.data.templates)
        )
        if not total:
            return "Nothing to restore: verbosity already uses the built-in defaults."
        self.data.per_verb_overrides = {}
        self.data.per_chord_overrides = {}
        self.data.data_order = {}
        self.data.templates = {}
        self._library = None
        self._pack_ids.clear()
        return f"Restored built-in defaults. Removed {count_noun(total, 'customization')}."

    # -- import / export ----------------------------------------------------

    def as_profile(self, name: str, channels: Channel) -> CustomProfile:
        """What Export writes: the customizations as they stand right now."""
        return CustomProfile(
            name=name,
            base=name,
            channels=channels,
            per_verb_overrides=dict(self.data.per_verb_overrides),
            per_chord_overrides=dict(self.data.per_chord_overrides),
            templates=dict(self.data.templates),
            data_order={key: list(value) for key, value in self.data.data_order.items()},
        )

    def adopt_profile(self, imported: CustomProfile) -> str:
        """Replace the customizations with an imported profile's."""
        self.data.per_verb_overrides = dict(imported.per_verb_overrides)
        self.data.per_chord_overrides = dict(imported.per_chord_overrides)
        self.data.data_order = {key: list(value) for key, value in imported.data_order.items()}
        self.data.templates = dict(imported.templates)
        self._library = None
        verbs = count_noun(len(imported.per_verb_overrides), "custom announcement")
        chords = count_noun(len(imported.per_chord_overrides), "per-chord override")
        return f"Now using {verbs} and {chords} from {imported.name}."

    # -- template library and packs ----------------------------------------

    @property
    def library(self) -> TemplateLibrary:
        """One library for the life of the panel, seeded with the saved templates."""
        if self._library is None:
            library = TemplateLibrary()
            for name, body in self.data.templates.items():
                try:
                    library.save(name, body)
                except ValueError:
                    # A saved name that now belongs to a built-in: the built-in
                    # wins, and the stale copy is not worth refusing to open for.
                    continue
            self._library = library
        return self._library

    def sync_library(self) -> bool:
        """Fold the library's user templates back into the data. True if it changed."""
        current = {
            entry.name: entry.template
            for entry in self.library.all()
            if entry.source != TemplateSource.BUILTIN
        }
        if current == self.data.templates:
            return False
        self.data.templates = current
        return True

    @property
    def installed_pack_ids(self) -> tuple[str, ...]:
        return tuple(sorted(self._pack_ids))

    def install_pack(self, result: QVPInstallResult) -> str:
        """Commit a pack the user chose to install: its accepted templates join the library."""
        if result.pack is None or not result.ok or not result.accepted:
            return "Nothing was installed."
        for template in result.accepted:
            self.library.install_from_pack(template.name, template.template, result.pack.name)
            self._pack_ids.add(template.id)
        self.sync_library()
        added = count_noun(len(result.accepted), "template")
        return f"Installed {added} from {result.pack.name}. Find them under Templates."
