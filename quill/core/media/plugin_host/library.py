"""Which plugins this listener has, which are in the chain, and what was agreed.

Everything Player keeps about plugins lives in one JSON file, written with
:func:`quill.core.storage.write_json_atomic`, in the machine-local data folder
(:func:`quill.core.paths.machine_local_dir`): plugin binaries, their paths and
their hashes belong to this machine and never to a synced Data Folder.

The rules this module enforces (``winamp.md`` 5.3, and Jeff's decision 3):

* **Off by default.** :attr:`PluginSettings.enabled` starts False; with it off,
  Player never starts the helper and behaves exactly as it always has.
* **Consent before the first load.** :attr:`PluginSettings.consented` is set only
  by the consent dialog (:data:`CONSENT_TEXT`), never by default.
* **Only folders the user chose.** A plugin loads only from the per-user plugin
  folder (:func:`plugin_root`) or a folder the user added; :func:`allowed_path`.
* **A changed binary asks again.** The SHA-256 of each binary the user agreed to
  is recorded (:attr:`PluginSettings.trusted`); :func:`trust_verdict` says
  ``new`` or ``changed`` when it no longer matches, and Player asks before it
  loads.

wx-free and strict-typed.
"""

from __future__ import annotations

import enum
import hashlib
import math
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from pathlib import Path

from quill.core.media.plugin_host.bundle import resolve_vst3_binary
from quill.core.media.plugin_host.errors import PluginBundleError
from quill.core.storage import read_json, write_json_atomic

SCHEMA = "quill.player.plugins/1"
SETTINGS_FILE = "player-plugins.json"
PLUGIN_FOLDER = "player-plugins"
PRESET_FOLDER = "player-plugin-presets"

#: What the listener agrees to before Player loads any plugin, said plainly
#: (Jeff's decision 3: isolation, not a sandbox, and the user guide says so).
CONSENT_TEXT = (
    "Plugins are programs written by other people. A plugin runs on your computer "
    "with your permissions, and it can do anything a program you install can do, "
    "including reading your files and using the internet.\n\n"
    "QUILL Player runs plugins in a separate helper process. If a plugin crashes "
    "or stops responding, Player goes on playing without it. That protects Player "
    "from a faulty plugin. It does not protect your computer from a harmful one.\n\n"
    "Only use plugins from authors you trust. Player loads a plugin only from its "
    "own plugin folder or a folder you chose, and asks again if a plugin's file "
    "changes.\n\n"
    "Do you want to use plugins?"
)


def sha256_file(path: Path) -> str:
    """The SHA-256 of *path*, in lowercase hex."""
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def plugin_root(base: Path | None = None) -> Path:
    """The per-user VST3 folder Player installs into (no admin rights needed)."""
    if base is None:
        from quill.core.paths import machine_local_dir

        base = machine_local_dir()
    return base / PLUGIN_FOLDER / "VST3"


def settings_path(base: Path | None = None) -> Path:
    if base is None:
        from quill.core.paths import machine_local_dir

        base = machine_local_dir()
    return base / SETTINGS_FILE


def preset_root(base: Path | None = None) -> Path:
    """Where user presets live (they are the listener's, so they may sync)."""
    if base is None:
        from quill.core.paths import app_data_dir

        base = app_data_dir()
    return base / PRESET_FOLDER


@dataclass(frozen=True)
class ChainSlot:
    """One plugin in the chain, as the listener left it."""

    path: str  # what the user picked: a .vst3 bundle folder or file
    name: str
    bypass: bool = False
    params: dict[str, float] = field(default_factory=dict)
    state: str = ""  # the plugin's own state blob, base64 ("" = none kept)

    def to_dict(self) -> dict[str, object]:
        data: dict[str, object] = {
            "path": self.path,
            "name": self.name,
            "bypass": self.bypass,
            "params": dict(self.params),
        }
        if self.state:
            data["state"] = self.state
        return data

    @classmethod
    def from_dict(cls, data: Mapping[str, object]) -> ChainSlot | None:
        path, name = data.get("path"), data.get("name")
        if not isinstance(path, str) or not path:
            return None
        raw = data.get("params")
        params: dict[str, float] = {}
        if isinstance(raw, Mapping):
            for key, value in raw.items():
                if isinstance(value, (int, float)) and not isinstance(value, bool):
                    number = float(value)
                    if math.isfinite(number):
                        params[str(key)] = min(1.0, max(0.0, number))
        state = data.get("state")
        return cls(
            path=path,
            name=name if isinstance(name, str) and name else Path(path).stem,
            bypass=bool(data.get("bypass", False)),
            params=params,
            state=state if isinstance(state, str) else "",
        )

    @property
    def words(self) -> str:
        """How the chain list reads this row: ``"TDR Nova, bypassed"``."""
        return f"{self.name}, bypassed" if self.bypass else self.name


@dataclass(frozen=True)
class PluginSettings:
    """Everything Player keeps about plugins."""

    enabled: bool = False
    consented: bool = False
    folders: tuple[str, ...] = ()
    trusted: dict[str, str] = field(default_factory=dict)  # binary path -> sha256
    chain: tuple[ChainSlot, ...] = ()
    needs_attention: tuple[str, ...] = ()

    def to_dict(self) -> dict[str, object]:
        return {
            "schema": SCHEMA,
            "enabled": self.enabled,
            "consented": self.consented,
            "folders": list(self.folders),
            "trusted": dict(self.trusted),
            "chain": [slot.to_dict() for slot in self.chain],
            "needs_attention": list(self.needs_attention),
        }

    @classmethod
    def from_dict(cls, data: object) -> PluginSettings:
        if not isinstance(data, Mapping) or data.get("schema") != SCHEMA:
            return cls()
        folders = data.get("folders")
        trusted = data.get("trusted")
        chain = data.get("chain")
        attention = data.get("needs_attention")
        slots = []
        for row in chain if isinstance(chain, list) else []:
            if isinstance(row, Mapping):
                slot = ChainSlot.from_dict(row)
                if slot is not None:
                    slots.append(slot)
        return cls(
            enabled=bool(data.get("enabled", False)),
            consented=bool(data.get("consented", False)),
            folders=tuple(str(f) for f in folders if isinstance(f, str))
            if isinstance(folders, list)
            else (),
            trusted={
                str(k): str(v) for k, v in trusted.items() if isinstance(v, str) and len(v) == 64
            }
            if isinstance(trusted, Mapping)
            else {},
            chain=tuple(slots),
            needs_attention=tuple(str(a) for a in attention if isinstance(a, str))
            if isinstance(attention, list)
            else (),
        )


def load_settings(path: Path | None = None) -> PluginSettings:
    """The saved settings, or the defaults (everything off) when there are none."""
    return PluginSettings.from_dict(read_json(path or settings_path(), None))


def save_settings(settings: PluginSettings, path: Path | None = None) -> None:
    target = path or settings_path()
    write_json_atomic(target, settings.to_dict(), base=target.parent)


# -- where a plugin may come from -------------------------------------------------


def _within(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
    except (ValueError, OSError):
        return False
    return True


def allowed_path(path: Path, folders: Iterable[str], *, root: Path | None = None) -> bool:
    """True when *path* is inside the per-user plugin folder or a folder the user chose."""
    roots = [root or plugin_root(), *(Path(f) for f in folders)]
    return any(_within(path, r) for r in roots)


def find_plugins(folders: Iterable[str], *, root: Path | None = None) -> list[Path]:
    """Every VST3 in the per-user folder and the chosen folders, by name.

    A bundle folder counts once (its inner binary is not listed again).
    """
    found: dict[str, Path] = {}
    for base in [root or plugin_root(), *(Path(f) for f in folders)]:
        if not base.is_dir():
            continue
        for candidate in sorted(base.rglob("*.vst3")):
            if any(parent.suffix.lower() == ".vst3" for parent in candidate.parents):
                continue  # the binary inside a bundle
            found.setdefault(str(candidate).casefold(), candidate)
    return sorted(found.values(), key=lambda p: p.stem.casefold())


# -- the hash check ---------------------------------------------------------------


class TrustVerdict(enum.Enum):
    TRUSTED = "trusted"  # agreed to, and unchanged
    NEW = "new"  # never agreed to
    CHANGED = "changed"  # agreed to once, and the file is different now


@dataclass(frozen=True)
class TrustCheck:
    """What :func:`trust_verdict` found for one plugin."""

    verdict: TrustVerdict
    binary: Path
    sha256: str


def trust_verdict(picked: Path, settings: PluginSettings) -> TrustCheck:
    """Resolve *picked* to its binary, hash it, and compare with what was agreed.

    Raises :class:`PluginBundleError` when it is not a loadable plugin, or when
    it is outside every folder a plugin may load from.
    """
    if not allowed_path(picked, settings.folders):
        raise PluginBundleError(
            f"{picked.stem} is not in Player's plugin folder or a folder you chose."
        )
    binary = resolve_vst3_binary(picked)
    digest = sha256_file(binary)
    known = settings.trusted.get(str(binary))
    if known is None:
        verdict = TrustVerdict.NEW
    elif known == digest:
        verdict = TrustVerdict.TRUSTED
    else:
        verdict = TrustVerdict.CHANGED
    return TrustCheck(verdict=verdict, binary=binary, sha256=digest)


def with_trusted(settings: PluginSettings, checks: Sequence[TrustCheck]) -> PluginSettings:
    """*settings* with each check's hash recorded as agreed to."""
    trusted = dict(settings.trusted)
    for check in checks:
        trusted[str(check.binary)] = check.sha256
    return replace(settings, trusted=trusted)


def trust_question(checks: Sequence[TrustCheck]) -> str:
    """The question asked before loading plugins not yet agreed to, or "" for none."""
    new = [c.binary.stem for c in checks if c.verdict is TrustVerdict.NEW]
    changed = [c.binary.stem for c in checks if c.verdict is TrustVerdict.CHANGED]
    parts = []
    if changed:
        names = ", ".join(changed)
        verb = "has" if len(changed) == 1 else "have"
        parts.append(
            f"{names} {verb} changed since you last agreed to use "
            f"{'it' if len(changed) == 1 else 'them'}. An update can do this, and so "
            "can something you did not install."
        )
    if new:
        parts.append(f"Player has not loaded {', '.join(new)} before.")
    if not parts:
        return ""
    one = len(new) + len(changed) == 1
    parts.append(
        "This plugin is native code from its author; it runs with your permissions."
        if one
        else "Each is native code from its author, and runs with your permissions."
    )
    parts.append("Load it and play through it?" if one else "Load them?")
    return " ".join(parts)


# -- chain edits: one implementation, for the Plugin Chain window (kept at once)
# -- and Preferences > Plugins (kept on OK) ------------------------------------


def chain_add(
    settings: PluginSettings, picked: Path, *, at: int | None = None
) -> tuple[PluginSettings, int]:
    """*picked* added to the chain (its hash recorded: the listener chose it)."""
    check = trust_verdict(picked, settings)  # raises with a plain reason
    chain = list(settings.chain)
    index = len(chain) if at is None else max(0, min(at, len(chain)))
    chain.insert(index, ChainSlot(path=str(picked), name=picked.stem))
    return replace(with_trusted(settings, [check]), chain=tuple(chain)), index


def chain_remove(settings: PluginSettings, index: int) -> PluginSettings:
    chain = list(settings.chain)
    if not 0 <= index < len(chain):
        return settings
    chain.pop(index)
    return replace(settings, chain=tuple(chain))


def chain_move(settings: PluginSettings, index: int, delta: int) -> tuple[PluginSettings, int]:
    """The chain with row *index* moved by *delta*, and where it is now."""
    chain = list(settings.chain)
    target = index + delta
    if not (0 <= index < len(chain) and 0 <= target < len(chain)):
        return settings, index
    chain[index], chain[target] = chain[target], chain[index]
    return replace(settings, chain=tuple(chain)), target


def chain_bypass(settings: PluginSettings, index: int) -> PluginSettings:
    """Row *index* bypassed or back on (and no longer marked as having failed)."""
    chain = list(settings.chain)
    if not 0 <= index < len(chain):
        return settings
    slot = replace(chain[index], bypass=not chain[index].bypass)
    chain[index] = slot
    attention = tuple(p for p in settings.needs_attention if p != slot.path)
    return replace(settings, chain=tuple(chain), needs_attention=attention)


def chain_rows(settings: PluginSettings) -> list[str]:
    """The chain as the list shows it, a failed plugin marked."""
    rows = []
    for slot in settings.chain:
        words = slot.words
        if slot.path in settings.needs_attention:
            words += ", stopped working last time"
        rows.append(words)
    return rows


def with_folder(settings: PluginSettings, folder: Path) -> PluginSettings:
    if str(folder) in settings.folders:
        return settings
    return replace(settings, folders=(*settings.folders, str(folder)))


__all__ = [
    "CONSENT_TEXT",
    "chain_add",
    "chain_bypass",
    "chain_move",
    "chain_remove",
    "chain_rows",
    "with_folder",
    "ChainSlot",
    "PluginSettings",
    "TrustCheck",
    "TrustVerdict",
    "allowed_path",
    "find_plugins",
    "load_settings",
    "plugin_root",
    "preset_root",
    "save_settings",
    "settings_path",
    "sha256_file",
    "trust_question",
    "trust_verdict",
    "with_trusted",
]
