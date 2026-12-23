"""The apps QuillVille offers whose code and releases live in a repository of their own.

Split from :mod:`quill.core.release_catalog`, which re-exports every name here;
read :class:`ExternalProduct` for what a row holds and why nothing that
iterates the family's ``PRODUCTS`` ever sees one.

wx-free and strict-typed.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Literal

#: The one repository every row of :data:`PRODUCTS` releases from.
MAIN_REPO = "Community-Access/quill"

#: The two downloads an external app's release carries, by feed kind:
#: ``{kind}`` in :attr:`ExternalProduct.asset_pattern`.
EXTERNAL_ASSET_KINDS: MappingProxyType[str, str] = MappingProxyType({
    "installer": "setup.exe",
    "portable": "portable.zip",
})


@dataclass(frozen=True, slots=True)
class ExternalProduct:
    """A QuillVille app whose code and releases live in a repository of its own.

    QUILL holds none of its code. It holds what QuillVille needs to offer it:
    where its releases are, how its files are named, how Windows knows an
    installed copy, and where QUILL hosts its documents (the signs read them
    there). Nothing that iterates :data:`PRODUCTS` sees these rows, so no
    family build, version or sibling gate ever looks for a source file that is
    not in this tree; the places that *offer* an app -- QuillVille's catalogue,
    its signs, and the signed v2 feed tools -- read both tables.

    **The version.** :attr:`version` is the release the family is preparing to
    offer: what an in-tree app's version constant is to its signs (the dark
    street lists the paperwork for it). It moves when the app's next release is
    prepared, in the same change as that release's hosted What's New page.
    """

    key: str
    name: str
    #: ``owner/name`` on GitHub; always under ``Community-Access``.
    repo: str
    #: The tag is this followed by the plain version: ``v2.1.0``. No builds.
    tag_prefix: str
    #: Every download's name, from ``{version}`` and ``{kind}`` (a value of
    #: :data:`EXTERNAL_ASSET_KINDS`): ``Perspective-Meetings-{version}-{kind}``.
    asset_pattern: str
    #: The checksum file the release carries beside its downloads.
    checksums: str
    version: str
    #: The Inno Setup ``AppId`` (a GUID, without braces): Windows keeps the
    #: installed copy under the Uninstall key ``{<AppId>}_is1``.
    app_id: str
    #: The program in its install or portable folder.
    launcher_exe: str
    #: The one folder its portable zip unpacks to.
    portable_dir: str
    #: Where QUILL hosts its documents (the signs read them here).
    docs_dir: str
    user_guide: str = "USER-GUIDE.html"
    key_card: str = "KEYBOARD-REFERENCE.html"
    whats_new: str = "WHATS-NEW.html"
    changelog: str = "CHANGELOG.html"
    wave: Literal["platform", "companion", "later", "held"] = "companion"
    in_quillville: bool = True

    @property
    def asset_prefix(self) -> str:
        """``Perspective-Meetings``: what every download's name starts with."""
        return self.asset_pattern.split("{", 1)[0].rstrip("-_. ")

    @property
    def channels_enabled(self) -> bool:
        """Whether the feed tools may list it (an owner's ``held`` veto stops them)."""
        return self.wave != "held"

    @property
    def uninstall_key(self) -> str:
        """``{<AppId>}_is1``: the Uninstall subkey Inno Setup writes for it."""
        return "{" + self.app_id + "}_is1"

    def tag(self, version: str) -> str:
        """``v2.1.0`` for ``2.1.0``."""
        return self.tag_prefix + version

    def asset_name(self, version: str, kind: str) -> str:
        """The download of *kind* (``installer`` or ``portable``) for *version*."""
        return self.asset_pattern.format(version=version, kind=EXTERNAL_ASSET_KINDS[kind])


EXTERNAL_PRODUCTS: tuple[ExternalProduct, ...] = (
    # Perspective Meetings for Windows, with Techopolis: its code, builds and
    # releases are in its own repository; QUILL hosts its documents
    # (docs/site/docs/perspective-meetings) and offers it in QuillVille.
    ExternalProduct(
        key="perspectivemeetings",
        name="Perspective Meetings",
        repo="Community-Access/perspective-meetings-windows",
        tag_prefix="v",
        asset_pattern="Perspective-Meetings-{version}-{kind}",
        checksums="SHA256SUMS.txt",
        version="2.1.0",
        app_id="BCB09648-4E72-4267-85E8-06BCE475AB6C",
        launcher_exe="Perspective Meetings.exe",
        portable_dir="Perspective Meetings",
        docs_dir="docs/site/docs/perspective-meetings",
    ),
)

EXTERNAL_BY_KEY: MappingProxyType[str, ExternalProduct] = MappingProxyType({
    product.key: product for product in EXTERNAL_PRODUCTS
})


__all__ = [
    "EXTERNAL_ASSET_KINDS",
    "EXTERNAL_BY_KEY",
    "EXTERNAL_PRODUCTS",
    "MAIN_REPO",
    "ExternalProduct",
]
