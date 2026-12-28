"""The signs that light a house: QuillVille's recognition contract, in one place.

``qv.md`` "Write down the signs": nobody switches a light on by hand. An app is
offered in QuillVille -- its house is **lit** -- only when every sign is there:

========================  =====================================================
Sign                      How it is read (from the tree, so a build can say it)
========================  =====================================================
**door**                  the app's v2 update feed (``docs/site/updates/v2/<app>.json``)
                          verifies against the bundled feed key and offers a
                          release (Stable, else Beta) with a Setup ``.exe`` or a
                          portable ``.zip``, each with an ``https`` address and
                          a published SHA-256. The feed is only ever written for
                          a non-draft GitHub release whose files have digests
                          (``publish_release.py``), and QuillVille re-checks the
                          live listing on every refresh (:func:`lost_sign`).
**signed door**           that release is on **Stable**, where every installer
                          and every program in the portable zip is
                          Authenticode-signed (``promote_release.py`` P5: Stable
                          is never unsigned), or every file names its
                          Authenticode subject in the feed.
**house number**          the release's tag is the app's own tag for that
                          version, and the version is not ahead of the app's
                          version constant (``release_catalog.version_parts``).
**welcome mat**           ``docs/release/whats-new/whats-new-<app>-<ver>.md``,
                          the app's user guide, and its key card.
**guest book**            ``docs/qa/signoffs/<app>-<ver>.md`` saying
                          ``Result: pass`` with a tester, the screen readers and
                          a date (:func:`signoff_problems`, P9 of a promotion).
**front gate**            an installer script with its own ``AppId``. (The
                          AppId's uniqueness, the icon and the AppUserModelID
                          are already gated by ``test_installer_appids.py``,
                          ``build_app_icons.py`` and ``runtime_apps.py``.)
========================  =====================================================

**An app released from a repository of its own** (an
:class:`~quill.core.release_catalog.ExternalProduct`: Perspective Meetings) is
read the same way, from where QUILL keeps what it knows of it
(:func:`read_external_signs`): the door is its own v2 feed, listed from its
own repository's release; the house number is that release's own tag
(``v2.1.0``) and download names (its ``asset_pattern``) at the version the
family is preparing; the welcome mat is the What's New page, user guide and
key card QUILL hosts in its ``docs_dir`` (the What's New page must name the
version in a heading); the guest book is the same sign-off sheet; and the
front gate is its installer's ``AppId``, recorded in the catalogue, because
the installer script is in its own repository.

``<ver>`` is the version the house is offered at: the Stable release when there
is one, otherwise the version the source is being prepared as -- so the dark
street lists the paperwork the next release still needs.

**Who signed it.** The signed door names who signs the family's files: each
file's ``authenticode_subject`` in the feed when the feed names one, and
otherwise :data:`FAMILY_PUBLISHER`, the identity-validated subject every
Stable file is signed with (``docs/code-signing.md``). The build records a
named subject in :data:`SIGNS_PATH`, and :func:`publisher_for` is what
QuillVille compares a downloaded installer's signer with before running it
(:mod:`quill.core.quillville.actions`).

**Held** is a veto only: ``wave="held"`` in :mod:`quill.core.release_catalog`, or an app
off the owner's roster (:mod:`.roster`), keeps a ready house dark; nothing else lights one.

**Grandfathered** (:data:`GRANDFATHERED`): three Stable releases were published
before the welcome mat and the guest book were asked for. Each is excused only
the paperwork signs it could not have had, only for that exact version; its
next release needs every sign. The table may only shrink
(``tests/unit/core/quillville/test_quillville_signs.py``).

``scripts/build_quillville_catalog.py`` reads the signs and writes them to
:data:`SIGNS_PATH`, beside this module, which ships with every QuillVille: a
frozen app has no ``docs`` folder to read, so it reads what the build saw.
The built-in and the published catalogue take ``lit`` and ``missing_signs``
from there, and the published file is signed on every site deploy.

wx-free and strict-typed.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Collection, Iterable, Mapping, Sequence
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, Any

from quill.core.quillville.roster import is_held
from quill.core.whats_new_names import release_page

if TYPE_CHECKING:
    from quill.core.release_catalog import ExternalProduct, ReleaseProduct
    from quill.core.updater.feed import FeedRelease, ReleaseFeed

__all__ = [
    "FAMILY_PUBLISHER",
    "GRANDFATHERED",
    "LOST_DOWNLOAD",
    "LOST_VERIFICATION",
    "SIGNS",
    "SIGNS_PATH",
    "AppSigns",
    "is_lit",
    "load_signs",
    "page_names_version",
    "read_external_signs",
    "lost_sign_sentence",
    "publisher_for",
    "read_all_signs",
    "read_signs",
    "signoff_problems",
    "signs_payload",
]

_HERE = Path(__file__).resolve().parent
_REPO_ROOT = _HERE.parents[2]

#: The generated record of what the last build saw (``build_quillville_catalog.py``).
SIGNS_PATH = _HERE / "signs.json"

#: Every sign, in the order a missing one is listed.
SIGNS: tuple[str, ...] = (
    "door",
    "signed_door",
    "house_number",
    "whats_new",
    "user_guide",
    "key_card",
    "guest_book",
    "front_gate",
)

#: Paperwork a Stable release published before the signs existed could not
#: have had. ``(app, version) -> (signs excused, why)``. May only shrink.
GRANDFATHERED: Mapping[tuple[str, str], tuple[frozenset[str], str]] = {
    ("radio", "3.0.4"): (
        frozenset({"whats_new", "guest_book"}),
        "Stable since 2026-09-28, before Stable needed a sign-off sheet (2026-10-03) "
        "and before What's New pages (2026-10-27)",
    ),
    ("quilllite", "1.1.2"): (
        frozenset({"whats_new", "guest_book"}),
        "Stable since 2026-09-30, before Stable needed a sign-off sheet (2026-10-03) "
        "and before What's New pages (2026-10-27)",
    ),
    ("weather", "3.1.1"): (
        frozenset({"whats_new"}),
        "a fix release promoted on 2026-12-15 with its sign-off, before the signs "
        "asked a fix release for a What's New page of its own",
    ),
}

#: The Authenticode signer of every Stable file the family publishes: the
#: signing certificate's subject common name (``CN=Jeffrey Bishop``,
#: ``docs/code-signing.md``). A feed that names an ``authenticode_subject``
#: for a release's files overrides it for that app (:func:`publisher_for`).
FAMILY_PUBLISHER = "Jeffrey Bishop"

#: Why a house went dark on this computer (:func:`lost_sign_sentence`).
LOST_DOWNLOAD = "its download is not available"
LOST_VERIFICATION = "its download could not be verified"

#: Where an app's documents live, for the apps not under ``standalone/<key>``.
_DOCS_DIRS: Mapping[str, str] = {"quill": "docs"}
#: User guides outside ``<docs>/userguide.md``.
_USER_GUIDES: Mapping[str, str] = {"quill": "docs/user guide/userguide.md"}
#: Key cards outside ``<docs>/key-card.md``: the two editors' keys are their
#: keyboard references (Help > Key Cheat Sheet), not a one-page card.
_KEY_CARDS: Mapping[str, str] = {
    "quill": "docs/keyboard-reference.md",
    "quilllite": "standalone/quilllite/docs/guide/lite-guide-keyboard-reference.md",
}
#: Installer scripts outside ``standalone/<key>/installer``.
_INSTALLERS: Mapping[str, str] = {"quill": "installer"}

_APPID = re.compile(r"^AppId=\{\{[0-9A-Fa-f-]{36}\}", re.MULTILINE)

#: ``(feed path) -> (feed bytes, signature text)`` or None; injectable for tests.
FeedReader = Callable[[Path], tuple[bytes, str] | None]


@dataclass(frozen=True, slots=True)
class AppSigns:
    """What one house has, and what it still lacks."""

    key: str
    name: str
    #: The version the house is offered (or prepared) at.
    version: str
    #: The release the feed offers ("" when none).
    published: str = ""
    held: bool = False  # wave="held", or not on the roster (roster.is_held)
    #: One short phrase per missing sign, in :data:`SIGNS` order.
    missing: tuple[str, ...] = ()
    #: Signs excused by :data:`GRANDFATHERED`.
    waived: tuple[str, ...] = ()
    #: The Authenticode subject the feed names for the offered files; "" when
    #: it names none (then :data:`FAMILY_PUBLISHER`).
    publisher: str = ""

    @property
    def lit(self) -> bool:
        """On the street: every sign present and not held."""
        return not self.held and not self.missing

    @property
    def reasons(self) -> tuple[str, ...]:
        """Why it is dark, for a development build: the veto first, then each sign."""
        return (("held by its owner",) if self.held else ()) + self.missing


# -- reading the signs -------------------------------------------------------------


def _plain(version: str) -> str:
    from quill.core.versioning import ReleaseVersion

    parsed = ReleaseVersion.try_parse(version)
    return parsed.plain() if parsed is not None else version


def _tag_for(product: ReleaseProduct, version: str) -> str:
    from quill.core.versioning import ReleaseVersion

    parsed = ReleaseVersion.try_parse(version)
    spelled = parsed.tag_version() if parsed is not None and parsed.build else version
    return product.tag_prefix + spelled


def signoff_problems(app_key: str, version: str, root: Path = _REPO_ROOT) -> list[str]:
    """What a screen-reader sign-off sheet is missing; [] when it is complete.

    The one reading of ``docs/qa/signoffs/<app>-<version>.md``, shared with a
    Stable promotion's P9 (:func:`quill.tools.release_feed.signoff_problems`).
    """
    path = root / "docs" / "qa" / "signoffs" / f"{app_key}-{version}.md"
    if not path.is_file():
        return [f"no sign-off sheet at {path.relative_to(root).as_posix()}"]
    text = path.read_text(encoding="utf-8")
    problems = []
    # [ \t]* rather than \s*: \s matches the line break, so an empty "Tester:"
    # line used to pass by reading the first letter of the line after it -- a
    # blank sheet's three labels all passed (found 2026-10-24).
    if not re.search(r"^Result:[ \t]*pass\b", text, re.M | re.I):
        problems.append("the sheet does not say 'Result: pass'")
    for label in ("Tester", "Screen readers", "Date"):
        if not re.search(rf"^{label}:[ \t]*\S", text, re.M | re.I):
            problems.append(f"the sheet has no '{label}:' line")
    return problems


def _read_feed_files(path: Path) -> tuple[bytes, str] | None:
    sig = path.with_name(path.name + ".sig")
    try:
        return path.read_bytes(), sig.read_text(encoding="utf-8")
    except OSError:
        return None


def _feed(
    key: str, root: Path, reader: FeedReader, keys: Sequence[bytes] | None
) -> ReleaseFeed | None:
    """The app's v2 feed when it verifies against the bundled key, else None."""
    from quill.core.updater.feed import FeedError, parse_feed, verify_feed_bytes

    found = reader(root / "docs" / "site" / "updates" / "v2" / f"{key}.json")
    if found is None:
        return None
    data, sig = found
    if not verify_feed_bytes(data, sig, keys):
        return None
    try:
        return parse_feed(data, app_key=key)
    except FeedError:
        return None


def _has_door(release: FeedRelease) -> bool:
    return any(
        asset.kind in ("installer", "portable")
        and asset.url.lower().startswith("https://")
        and bool(asset.sha256.strip())
        for asset in release.assets
    )


def _is_signed(release: FeedRelease) -> bool:
    files = [asset for asset in release.assets if asset.kind in ("installer", "portable")]
    if release.listed_on("stable"):
        return True
    return bool(files) and all(asset.authenticode_subject for asset in files)


def _named_publisher(release: FeedRelease) -> str:
    """The one subject the feed names for every installer and portable file, else ""."""
    named = {
        asset.authenticode_subject.strip()
        for asset in release.assets
        if asset.kind in ("installer", "portable")
    }
    return named.pop() if len(named) == 1 and "" not in named else ""


def _docs_dir(product: ReleaseProduct) -> str:
    if product.key in _DOCS_DIRS:
        return _DOCS_DIRS[product.key]
    folder = product.wrapper or f"standalone/{product.key}"
    return f"{folder}/docs"


def _front_gate(product: ReleaseProduct, root: Path) -> bool:
    folder = (
        _INSTALLERS.get(product.key)
        or f"{(product.wrapper or f'standalone/{product.key}')}/installer"
    )
    for script in sorted((root / folder).glob("*.iss")):
        if product.key == "quill" and script.name != "quill.iss":
            continue
        try:
            if _APPID.search(script.read_text(encoding="utf-8", errors="replace")):
                return True
        except OSError:
            continue
    return False


def read_signs(
    product: ReleaseProduct,
    *,
    root: Path = _REPO_ROOT,
    source_version: str | None = None,
    feed_reader: FeedReader | None = None,
    feed_keys: Sequence[bytes] | None = None,
    grandfathered: Mapping[tuple[str, str], tuple[frozenset[str], str]] | None = None,
    roster: Collection[str] | None = None,
) -> AppSigns:
    """Every sign of *product*, read from the tree at *root*."""
    from quill.core.versioning import sort_key

    if source_version is None:
        from quill.core.release_catalog import version_parts

        source_version = version_parts(product.key)[0]
    feed = _feed(product.key, root, feed_reader or _read_feed_files, feed_keys)
    offered = None
    if feed is not None:
        offered = feed.current("stable") or feed.current("beta")
    present: dict[str, bool] = dict.fromkeys(SIGNS, True)
    detail: dict[str, str] = {}
    if offered is None or not _has_door(offered):
        present["door"] = False
        detail["door"] = "a download on a signed update feed"
        # Without a door there is nothing to sign or number: not listed twice.
    else:
        if not _is_signed(offered):
            present["signed_door"] = False
            detail["signed_door"] = f"a Stable release (only {offered.version} on Beta)"
        # A build (3.1.1+1) is that release number; the constant carries none.
        ahead = sort_key(_plain(offered.version)) > sort_key(_plain(source_version))
        if offered.tag != _tag_for(product, offered.version) or ahead:
            present["house_number"] = False
            detail["house_number"] = (
                f"a version that matches its own: the feed offers {offered.version} "
                f"as {offered.tag or 'no tag'}, the source is {source_version}"
            )
    stable = offered if offered is not None and offered.listed_on("stable") else None
    version = _plain(stable.version if stable is not None else source_version)
    docs = _docs_dir(product)
    if not (page := release_page(root, product.key, version)) or not page.is_file():  # by rule
        present["whats_new"] = False
        detail["whats_new"] = f"a What's New page for {version}"
    guide = root / _USER_GUIDES.get(product.key, f"{docs}/userguide.md")
    if not guide.is_file():
        present["user_guide"] = False
        detail["user_guide"] = "a user guide"
    card = root / _KEY_CARDS.get(product.key, f"{docs}/key-card.md")
    if not card.is_file():
        present["key_card"] = False
        detail["key_card"] = "a key card"
    if signoff_problems(product.key, version, root):
        present["guest_book"] = False
        detail["guest_book"] = f"a screen-reader sign-off for {version}"
    if not _front_gate(product, root):
        present["front_gate"] = False
        detail["front_gate"] = "an installer with its own AppId"
    table = GRANDFATHERED if grandfathered is None else grandfathered
    excused = table.get((product.key, version), (frozenset(), ""))[0] if stable else frozenset()
    waived = tuple(sign for sign in SIGNS if sign in excused and not present[sign])
    missing = tuple(
        detail[sign]
        for sign in SIGNS
        if not present[sign] and sign not in waived and sign in detail
    )
    return AppSigns(
        key=product.key,
        name=product.name,
        version=version,
        published=offered.version if offered is not None else "",
        held=is_held(product.key, product.wave, roster),
        missing=missing,
        waived=waived,
        publisher=_named_publisher(offered) if offered is not None else "",
    )


def page_names_version(html: str, version: str) -> bool:
    """Whether a hosted page (rendered HTML) has a heading naming *version*.

    ``<h2 id="windows-210">Windows 2.1.0</h2>`` names 2.1.0; ``2.1.0.1`` and
    ``12.1.0`` do not. A heading may run over lines, as Pandoc writes them.
    """
    pattern = rf"<h[1-3][^>]*>[^<]*(?<![\d.]){re.escape(version)}(?![\d.]*\d)[^<]*</h[1-3]>"
    return re.search(pattern, html, re.IGNORECASE) is not None


_GUID = re.compile(r"^[0-9A-Fa-f]{8}(-[0-9A-Fa-f]{4}){3}-[0-9A-Fa-f]{12}$")


def read_external_signs(
    product: ExternalProduct,
    *,
    root: Path = _REPO_ROOT,
    feed_reader: FeedReader | None = None,
    feed_keys: Sequence[bytes] | None = None,
    grandfathered: Mapping[tuple[str, str], tuple[frozenset[str], str]] | None = None,
    roster: Collection[str] | None = None,
) -> AppSigns:
    """Every sign of an app released from its own repository, read from this tree."""
    from quill.core.release_catalog import EXTERNAL_ASSET_KINDS
    from quill.core.versioning import sort_key

    feed = _feed(product.key, root, feed_reader or _read_feed_files, feed_keys)
    offered = None
    if feed is not None:
        offered = feed.current("stable") or feed.current("beta")
    present: dict[str, bool] = dict.fromkeys(SIGNS, True)
    detail: dict[str, str] = {}
    if offered is None or not _has_door(offered):
        present["door"] = False
        detail["door"] = (
            f"a download on a signed update feed (its {product.repo} release, listed by "
            "the release-feeds workflow)"
        )
    else:
        if not _is_signed(offered):
            present["signed_door"] = False
            detail["signed_door"] = f"a Stable release (only {offered.version} on Beta)"
        plain = _plain(offered.version)
        names_ok = all(
            asset.name == product.asset_name(plain, asset.kind)
            for asset in offered.assets
            if asset.kind in EXTERNAL_ASSET_KINDS
        )
        ahead = sort_key(plain) > sort_key(product.version)
        if offered.tag != product.tag(plain) or ahead or not names_ok:
            present["house_number"] = False
            detail["house_number"] = (
                f"a version that matches its own: the feed offers {offered.version} "
                f"as {offered.tag or 'no tag'}, the catalogue prepares {product.version}"
            )
    stable = offered if offered is not None and offered.listed_on("stable") else None
    version = _plain(stable.version if stable is not None else product.version)
    docs = root / product.docs_dir
    try:
        whats_new = (docs / product.whats_new).read_text(encoding="utf-8")
    except OSError:
        whats_new = ""
    if not page_names_version(whats_new, version):
        present["whats_new"] = False
        detail["whats_new"] = (
            f"a What's New page for {version} at {product.docs_dir}/{product.whats_new}"
        )
    if not (docs / product.user_guide).is_file():
        present["user_guide"] = False
        detail["user_guide"] = "a user guide"
    if not (docs / product.key_card).is_file():
        present["key_card"] = False
        detail["key_card"] = "a key card"
    if signoff_problems(product.key, version, root):
        present["guest_book"] = False
        detail["guest_book"] = f"a screen-reader sign-off for {version}"
    if not _GUID.fullmatch(product.app_id):
        present["front_gate"] = False
        detail["front_gate"] = "an installer with its own AppId"
    table = GRANDFATHERED if grandfathered is None else grandfathered
    excused = table.get((product.key, version), (frozenset(), ""))[0] if stable else frozenset()
    waived = tuple(sign for sign in SIGNS if sign in excused and not present[sign])
    missing = tuple(
        detail[sign]
        for sign in SIGNS
        if not present[sign] and sign not in waived and sign in detail
    )
    return AppSigns(
        key=product.key,
        name=product.name,
        version=version,
        published=offered.version if offered is not None else "",
        held=is_held(product.key, product.wave, roster),
        missing=missing,
        waived=waived,
        # Built with the family's signing (scripts/code_signing.py), so the
        # family's subject is implied unless its feed names another.
        publisher=_named_publisher(offered) if offered is not None else "",
    )


def read_all_signs(
    products: Iterable[ReleaseProduct] | None = None,
    *,
    root: Path = _REPO_ROOT,
    feed_keys: Sequence[bytes] | None = None,
) -> tuple[AppSigns, ...]:
    """The signs of every QuillVille app, in the release catalogue's order.

    With no *products*, the apps released from a repository of their own
    (``EXTERNAL_PRODUCTS``) follow the family's.
    """
    external: tuple[AppSigns, ...] = ()
    if products is None:
        from quill.core.release_catalog import EXTERNAL_PRODUCTS, PRODUCTS

        products = PRODUCTS
        external = tuple(
            read_external_signs(item, root=root, feed_keys=feed_keys)
            for item in EXTERNAL_PRODUCTS
            if item.in_quillville
        )
    return (
        tuple(
            read_signs(product, root=root, feed_keys=feed_keys)
            for product in products
            if product.in_quillville
        )
        + external
    )


def signs_payload(signs: Iterable[AppSigns]) -> dict[str, Any]:
    """The generated :data:`SIGNS_PATH` content."""
    return {
        "_generated": (
            "Written by scripts/build_quillville_catalog.py from the signs in "
            "quill/core/quillville/signs.py. Do not edit: change the tree and rebuild."
        ),
        "apps": {
            item.key: {
                "lit": item.lit,
                "version": item.version,
                "published": item.published,
                "missing_signs": list(item.reasons),
                "waived": list(item.waived),
                # Only when the feed names one: the family's own is implied.
                **({"publisher": item.publisher} if item.publisher else {}),
            }
            for item in sorted(signs, key=lambda entry: entry.key)
        },
    }


@lru_cache(maxsize=1)
def load_signs(path: Path = SIGNS_PATH) -> dict[str, dict[str, Any]]:
    """What the last build saw, by app key; {} when the file is missing or unreadable."""
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    apps = raw.get("apps") if isinstance(raw, dict) else None
    if not isinstance(apps, dict):
        return {}
    return {str(key): dict(value) for key, value in apps.items() if isinstance(value, dict)}


def is_lit(app_key: str) -> bool:
    """Whether *app_key*'s house was lit when this build was made."""
    return bool(load_signs().get(app_key, {}).get("lit", False))


def publisher_for(app_key: str, signs: Mapping[str, Mapping[str, Any]] | None = None) -> str:
    """Who *app_key*'s installer must be Authenticode-signed by.

    The subject its feed named when this build was made, else
    :data:`FAMILY_PUBLISHER`. *signs* defaults to :func:`load_signs`.
    """
    record = (load_signs() if signs is None else signs).get(app_key, {})
    named = record.get("publisher") if isinstance(record, Mapping) else None
    return named.strip() if isinstance(named, str) and named.strip() else FAMILY_PUBLISHER


# -- on this computer -------------------------------------------------------------


def lost_sign_sentence(name: str, reason: str, *, installed: bool) -> str:
    """The one sentence a house that went dark on refresh says.

    "Quill Radio is not offered right now: its download is not available.
    Nothing on your computer was changed." An installed app keeps working, so
    its row says why no update is offered instead (``qv.md`` section 7).
    """
    subject = f"Updates for {name} are" if installed else f"{name} is"
    return f"{subject} not offered right now: {reason}. Nothing on your computer was changed."
