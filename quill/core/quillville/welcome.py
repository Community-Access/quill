"""The welcome QuillVille shows once (``qv.md`` section 1a): its words and its rules.

Four pages, each titled in the window's own title so the screen reader says
where you are without QuillVille saying it again (GATE-13):

1. **What QuillVille is**, in one paragraph.
2. **Installed or portable?** -- asked plainly, because it decides what every
   download will be. Installed is recommended; the answer preselected is the
   edition QuillVille itself is, so a portable QuillVille preselects portable.
3. **Updates** -- install automatically or ask first, and Stable or Beta.
4. **Your first apps** -- up to four of Find the Right App's everyday tasks,
   each answered by the app that does it, as checkboxes. Finish installs the
   checked ones.

What the window is lives in :mod:`quill.apps.quillville_welcome`; this module
holds what does not need a window, so the choices can be tested without one.
wx-free and strict-typed.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from quill.core.quillville.catalog import AppEntry
from quill.core.quillville.finder import find_apps
from quill.core.quillville.local import LocalEnvironment
from quill.core.quillville.settings import QuillVilleSettings

__all__ = [
    "INTENTS",
    "PAGE_TITLES",
    "WELCOME_TEXT",
    "Suggestion",
    "WelcomeChoices",
    "apply_choices",
    "default_portable_folder",
    "environment_for",
    "initial_choices",
    "suggest_first_apps",
]

#: The window's title on each page, in order. Each has its F1 purpose in
#: :mod:`quill.core.quillville.surface_help`.
PAGE_TITLES: tuple[str, ...] = (
    "Welcome to QuillVille (1 of 4)",
    "Installed or Portable? (2 of 4)",
    "Updates (3 of 4)",
    "Your First Apps (4 of 4)",
)

WELCOME_TEXT = (
    "QuillVille installs, updates and opens every QUILL app. Each app is free.\n\n"
    "The next three pages ask how apps should be installed, how they should be "
    "kept up to date, and whether you would like any to start with. Every "
    "choice can be changed later. Skip, or Escape, closes this welcome now.\n\n"
    "If an app ever will not uninstall, or leaves things behind, Tools, Emergency "
    "Removal can remove every QUILL product you choose."
)

#: Find the Right App's everyday tasks the welcome offers: (checkbox label,
#: with its access key, and the question asked of the finder). The letters are
#: the window's own (GATE-14): none of them is Back, Next, Finish or a choice.
INTENTS: tuple[tuple[str, str], ...] = (
    ("Listen to the &radio", "listen to the radio"),
    ("Read my mai&l", "read my mail"),
    ("Know about the &weather", "know about the weather"),
    ("Record or edit a&udio", "record or edit audio"),
)


@dataclass(frozen=True, slots=True)
class Suggestion:
    """One checkbox on the last page: the task, and the app that answers it."""

    label: str
    app_key: str
    app_name: str

    @property
    def checkbox_label(self) -> str:
        return f"{self.label}: {self.app_name}"


@dataclass(slots=True)
class WelcomeChoices:
    """What the welcome asks, as the person left it."""

    portable: bool = False
    portable_folder: str = ""
    install_automatically: bool = False
    beta: bool = False
    first_apps: list[str] = field(default_factory=list)


def suggest_first_apps(
    street: Sequence[AppEntry],
    installed: Iterable[str],
    *,
    intents: Sequence[tuple[str, str]] = INTENTS,
) -> list[Suggestion]:
    """Each task answered by the best app on the street that is not installed yet.

    *street* is the apps the list shows (only those can be installed); a task
    whose apps are all installed, or that no listed app answers, is left out,
    and no app is offered twice.
    """
    have = set(installed)
    offered: set[str] = set()
    suggestions: list[Suggestion] = []
    for label, question in intents:
        for match in find_apps(question, street, limit=3):
            if match.app_key in have or match.app_key in offered:
                continue
            offered.add(match.app_key)
            suggestions.append(Suggestion(label, match.app_key, match.name))
            break
    return suggestions


def default_portable_folder(env: LocalEnvironment, home: Path | None = None) -> Path:
    """Where portable apps go when nobody has chosen: beside a portable
    QuillVille, else a ``QUILL Apps`` folder in the person's own folder (an
    installed QuillVille's folder is in Program Files, which a portable copy
    cannot write to)."""
    if env.portable and env.quillville_dir is not None:
        return env.quillville_dir.parent
    return (home if home is not None else Path.home()) / "QUILL Apps"


def initial_choices(
    settings: QuillVilleSettings, env: LocalEnvironment, *, beta: bool = False
) -> WelcomeChoices:
    """The answers preselected: what was chosen before, else QuillVille's own edition."""
    if settings.default_edition:
        portable = settings.default_edition == "portable"
    else:
        portable = env.portable
    folder = settings.portable_folder or str(default_portable_folder(env))
    return WelcomeChoices(
        portable=portable,
        portable_folder=folder,
        install_automatically=settings.install_automatically,
        beta=beta or settings.default_channel == "beta",
    )


def apply_choices(settings: QuillVilleSettings, choices: WelcomeChoices) -> None:
    """Write the answers into *settings* (the caller saves)."""
    settings.welcome_shown = True
    settings.default_edition = "portable" if choices.portable else "installed"
    folder = choices.portable_folder.strip()
    settings.portable_folder = folder if choices.portable else settings.portable_folder
    settings.install_automatically = bool(choices.install_automatically)
    settings.default_channel = "beta" if choices.beta else "stable"


def environment_for(settings: QuillVilleSettings, env: LocalEnvironment) -> LocalEnvironment:
    """*env* with the welcome's and each app's edition choices on it."""
    from dataclasses import replace

    default: bool | None = None
    if settings.default_edition:
        default = settings.default_edition == "portable"
    parent: Path | None = None
    if settings.portable_folder:
        parent = Path(settings.portable_folder)
    elif default and not env.portable:
        parent = default_portable_folder(env)
    return replace(
        env,
        portable_parent=parent,
        default_portable=default,
        edition_choices={key: value == "portable" for key, value in settings.app_editions.items()},
    )
