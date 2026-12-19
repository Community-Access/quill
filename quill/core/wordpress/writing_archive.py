"""Download My Writing, and Send a Folder as Drafts (wordpress.md 9.16).

**Download My Writing** saves every page and post on a site to a folder of
Markdown files, one per item, with the pictures beside them and a contents
page (``index.md``). It is an offline archive, a backup a person can read, and
a way to move house. A ``.quill-archive.json`` in the folder records what is
already saved and when it last changed on the site, so running it again
resumes: only new and changed items are fetched.

**Download My Writing** can write Word documents instead of Markdown, and
**Send a Folder as Drafts** turns a folder of Markdown, text, web-page or Word
files into drafts (9.17, gap 6). Each file's first heading is its title (:mod:`cross_site`), and
each is checked with Check Before Publishing first, so the one confirmation
can say what was found.

Wx-free.
"""

from __future__ import annotations

import contextlib
import re
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from urllib.parse import unquote, urlparse
from zipfile import BadZipFile

from quill.core.counted import plural
from quill.core.safe_filename import safe_file_stem
from quill.core.storage import read_json, write_bytes_atomic, write_json_atomic
from quill.core.wordpress import checks as chk
from quill.core.wordpress import cross_site as xs
from quill.core.wordpress import fences
from quill.core.wordpress import site as wp
from quill.core.wordpress.api import WordPressApi, WordPressApiError

MANIFEST = ".quill-archive.json"
KINDS = (("page", "Pages"), ("post", "Posts"))
ALL_STATUSES = ("publish", "draft", "pending", "future", "private")
FOLDER_SUFFIXES = (".md", ".markdown", ".txt", ".html", ".htm", ".docx")


def file_stem(title: str, item_id: int) -> str:
    slug = wp.slugify(title)[:60] or "untitled"
    return f"{slug}-{item_id}"


def page_markdown(item: wp.Item) -> str:
    """One item as a readable Markdown file: a heading, its facts, then its text.

    Blocks Markdown cannot hold stay as their own HTML, so nothing is lost.
    """
    body, islands = fences.post_to_markdown(item.content)
    for key, markup in islands.items():
        pattern = re.compile(rf"^::: block \S+ {re.escape(key)}\s*$", re.M)
        body = pattern.sub(markup.replace("\\", "\\\\"), body)
    status = wp.STATUS_LABELS.get(item.status, item.status).rstrip("s")
    facts = [f"Status: {'Published' if item.status == 'publish' else status}."]
    if item.date_gmt:
        facts.append(f"Date: {wp.friendly_date(item.date_gmt)}.")
    if item.link:
        facts.append(f"Address: {item.link}")
    return f"# {item.title or '(untitled)'}\n\n" + "\n".join(facts) + "\n\n" + body.strip() + "\n"


@dataclass
class ArchiveResult:
    saved: int = 0
    unchanged: int = 0
    pictures: int = 0
    failed: list[str] = field(default_factory=list)


def download_writing(
    api: WordPressApi,
    folder: Path,
    site_url: str,
    *,
    progress: Callable[[int, int], None] | None = None,
    word: bool = False,
) -> ArchiveResult:
    """Save every page and post to *folder*; resumable through :data:`MANIFEST`.

    With *word*, each item is a Word document (``.docx``) made from the same
    Markdown; the contents page stays ``index.md``, linking to them.
    """
    folder.mkdir(parents=True, exist_ok=True)
    manifest_path = folder / MANIFEST
    done = _manifest_entries(read_json(manifest_path, default={}))
    summaries = [
        (kind, s) for kind, _name in KINDS for s in wp.list_items(api, kind, statuses=ALL_STATUSES)
    ]
    result = ArchiveResult()
    pictures = folder / "pictures"
    for number, (kind, summary) in enumerate(summaries, 1):
        key = f"{kind}-{summary.id}"
        known = done.get(key, {})
        suffix = ".docx" if word else ".md"
        name = file_stem(summary.title, summary.id) + suffix
        known_file = known.get("file", "")
        if (
            known.get("modified_gmt") == summary.modified_gmt
            # A run in the other format is not "already saved" (#4694 row 55).
            and Path(known_file).suffix.lower() == suffix
            and (folder / known_file).is_file()
        ):
            result.unchanged += 1
        else:
            try:
                item = wp.load_item(api, kind, summary.id)
                text = page_markdown(item)
                for url in xs.site_pictures(item.content, site_url):
                    local = pictures / _picture_name(url)
                    if not local.exists():
                        pictures.mkdir(exist_ok=True)
                        # Atomic, so a picture cut short is fetched again next
                        # run rather than kept as if complete (#4694 row 55).
                        write_bytes_atomic(local, xs.fetch_picture(api, url))
                        result.pictures += 1
                    text = text.replace(url, f"pictures/{local.name}")
                _write_item(folder / name, text, word=word)
                done[key] = {
                    "modified_gmt": summary.modified_gmt,
                    "file": name,
                    "title": summary.title,
                    "kind": kind,
                    "status": summary.status,
                }
                result.saved += 1
            except WordPressApiError as exc:
                result.failed.append(f"{summary.title}: {exc.plain}")
            except OSError as exc:  # a full disk or a locked file fails this item only
                result.failed.append(f"{summary.title}: {exc.strerror or exc}")
            # Written after every item, so an interrupted run resumes where it
            # stopped. A failed write costs only a re-fetch next time.
            with contextlib.suppress(OSError):
                write_json_atomic(manifest_path, {"done": done})
        if progress is not None:
            progress(number, len(summaries))
    try:
        write_bytes_atomic(folder / "index.md", contents_page(done).encode("utf-8"))
    except OSError as exc:
        result.failed.append(f"The contents page: {exc.strerror or exc}")
    return result


def _manifest_entries(raw: object) -> dict[str, dict[str, str]]:
    """The manifest's ``done`` record, keeping only well-formed entries.

    A hand-edited or damaged manifest used to crash the run on its first odd
    entry (#4694 row 55); an entry that is not a mapping of text is dropped,
    so that item is simply saved again.
    """
    done = raw.get("done") if isinstance(raw, dict) else None
    if not isinstance(done, dict):
        return {}
    return {
        str(key): {str(k): v for k, v in entry.items() if isinstance(v, str)}
        for key, entry in done.items()
        if isinstance(entry, dict)
    }


def _write_item(path: Path, text: str, *, word: bool) -> None:
    if not word:
        write_bytes_atomic(path, text.encode("utf-8"))
        return
    from quill.core.document import Document
    from quill.io.docx_writer import write_docx

    write_docx(Document(text=text, line_ending="\n"), path)


def word_available() -> bool:
    """Whether this build can write Word documents (python-docx is bundled in every build)."""
    from quill.io.docx_writer import python_docx_available

    return bool(python_docx_available())


def _picture_name(url: str) -> str:
    path = Path(unquote(urlparse(url).path))
    parent = re.sub(r"[^\w-]", "", "-".join(path.parts[-3:-1]))
    # The site names the picture: never ".." or "", a device name, or a
    # character Windows refuses (#4694 row 55).
    name = safe_file_stem(path.name, fallback="picture")
    return f"{parent}-{name}" if parent else name


def contents_page(done: dict[str, dict[str, str]]) -> str:
    lines = ["# Contents", ""]
    for kind, name in KINDS:
        rows = sorted(
            (v for v in done.values() if v.get("kind") == kind),
            key=lambda v: v.get("title", "").casefold(),
        )
        if not rows:
            continue
        lines += [f"## {name}", ""]
        lines += [f"- [{r.get('title') or '(untitled)'}]({r.get('file', '')})" for r in rows]
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def archive_sentence(site_name: str, folder: Path, result: ArchiveResult) -> str:
    parts = [f"{result.saved} saved"]
    if result.unchanged:
        parts.append(f"{result.unchanged} already up to date")
    if result.pictures:
        parts.append(f"{result.pictures} pictures")
    said = f"Your writing on {site_name} is in {folder.name}: " + ", ".join(parts) + "."
    if result.failed:
        said += f" {len(result.failed)} could not be saved; run it again to try those."
    from quill.core.wordpress.workbench_carry import ARCHIVE_LEFT_OUT

    return f"{said} {ARCHIVE_LEFT_OUT}"


# --------------------------------------------------------------------------- #
# Send a Folder as Drafts


@dataclass(frozen=True)
class FolderFile:
    path: Path
    title: str
    text: str
    text_format: str
    findings: tuple[str, ...]


def read_folder(folder: Path, *, site_name: str) -> list[FolderFile]:
    """The folder's documents, in name order, each titled and checked."""
    out: list[FolderFile] = []
    for path in sorted(folder.iterdir(), key=lambda p: p.name.casefold()):
        if not path.is_file() or path.suffix.lower() not in FOLDER_SUFFIXES:
            continue
        source = path
        try:
            if path.suffix.lower() == ".docx":
                from quill.io.office_word import read_docx_xml

                raw = read_docx_xml(path)  # Word becomes Markdown, headings and lists kept
                source = path.with_suffix(".md")
            else:
                raw = path.read_bytes().decode("utf-8-sig")
        except (OSError, UnicodeDecodeError, KeyError, ValueError, SyntaxError, BadZipFile):
            continue
        # Markdown, block markup, HTML or plain text, as Send This Document reads it.
        prepared = xs.prepare_document(raw, source, path.stem.replace("-", " ").strip())
        title, body, text_format = prepared.title, prepared.text, prepared.text_format
        markup = body if text_format == "html" else fences.convert_markdown(body).html
        findings = chk.check_content(markup, title=title, site_name=site_name)
        out.append(FolderFile(path, title, body, text_format, tuple(f.message for f in findings)))
    return out


def folder_sentence(files: list[FolderFile], site_name: str) -> str:
    flagged = sum(1 for f in files if f.findings)
    head = f"Send {plural(len(files), 'file')} to {site_name} as drafts?"
    if flagged:
        return head + f" Check Before Publishing found things to look at in {flagged} of them."
    return head + " Check Before Publishing found nothing to look at."


def send_folder(
    api: WordPressApi,
    files: list[FolderFile],
    *,
    progress: Callable[[int, int], None] | None = None,
) -> tuple[list[wp.Item], list[str]]:
    sent: list[wp.Item] = []
    failed: list[str] = []
    for number, file in enumerate(files, 1):
        markup = (
            file.text if file.text_format == "html" else fences.convert_markdown(file.text).html
        )
        try:
            sent.append(
                wp.create_item(
                    api,
                    wp.Item(id=0, kind="post", title=file.title, content=markup, status="draft"),
                )
            )
        except WordPressApiError as exc:
            failed.append(f"{file.path.name}: {exc.plain}")
        if progress is not None:
            progress(number, len(files))
    return sent, failed
