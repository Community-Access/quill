"""Helpers for redacting sensitive information from logs and bundles.

This module is the single point through which the crash-bundle builder
(H-2) and the safe-subprocess logger (H-1) pass strings that might
contain secrets, file paths, or other personally identifying
information. Keeping the redaction rules in one place is the only
way to make the bundle redaction contract (``docs/SECURITY.md``) testable.

The module is intentionally dependency-free and platform-neutral so it
can be imported from ``quill.core`` (wx-free) and from the early-startup
logging configuration in ``quill/__main__.py``.

Implements: ROADMAP SEC-13 (broad diagnostics secret redaction,
covering ``token``, ``password``, and ``NAME_KEY`` assignment
patterns) and the redaction contract in ``docs/SECURITY.md:81``.
"""

from __future__ import annotations

import os
import re
from collections.abc import Sequence

# Patterns that are almost always sensitive when they appear as
# command-line arguments or environment variables. We match the
# "name=value" form *or* the long/short flag form.
_SECRET_NAME_RE = re.compile(
    r"(?i)"
    r"(?:"
    # name=value
    r"(?:api[_-]?key|token|secret|password|passphrase|auth(?:orization)?|"
    r"access[_-]?key|client[_-]?secret|cookie|session|signature|hmac|"
    r"ssh[_-]?key|private[_-]?key|bearer)"
    # optional closing quote after a JSON-style key, the separator, and an
    # optional opening quote before the value: matches name=value,
    # name: value, "name": "value", and name="value" alike.
    r"[\"']?\s*[=:]\s*[\"']?"
    # value (stop at whitespace, quote, or end)
    r"[^\s\"'\\]+"
    r")"
    r"|"
    # A quoted "pass" key, as in the Write.as API's sign-in body
    # ({"alias": ..., "pass": ...}). Quoted only: a bare "pass: 3" is a log word.
    r"(?:[\"']pass[\"']\s*:\s*[\"'][^\"']*)"
    r"|"
    # -H "Authorization: …" or --header "…"
    r"(?:-{1,2}[A-Za-z_-]+\s+\"?[^\"]*(?:token|key|secret|password|auth|"
    r"bearer|cookie|signature)[^\"]*\"?)"
)

# Absolute Windows / POSIX paths. We replace only the *directory*
# portion so the trailing file name (often meaningful) remains, but
# the user-specific prefix is gone.
# One backslash, two (a path inside JSON or a Python repr, as the crash
# reports in #1838 and #1841 quoted them) or a forward slash: all three
# reach a report, and the user folder's name is cut from each.
#
# A user folder's name can hold spaces (C:\Users\John Smith). Until 2026-12
# the name stopped at the first space, so "John" went and "Smith" stayed in
# the report. A name of up to four words is now taken whole when a path
# separator or a quote follows it -- which is what shows it is a folder and
# not a sentence -- and otherwise only the first word is, as before, so
# "C:\Users\bob is missing" keeps its "is missing".
_WIN_NAME_WORD = r"[^\\/\s\"'<>|:*?]+"
_WINDOWS_PATH_RE = re.compile(
    r"(?i)\b[A-Z]:(?:\\{1,2}|/)(?:Users|Documents and Settings)(?:\\{1,2}|/)"
    r"(?:" + _WIN_NAME_WORD + r"(?:\x20" + _WIN_NAME_WORD + r"){1,3}(?=[\\/\"'])"
    r"|[^\\/\s\"']+)"
)
# The POSIX and macOS home folders. Until 2026-12 both began with a word
# boundary before "/", and there is no word boundary between a space (or the
# start of the text) and "/", so "File /Users/jane/x.py" -- the shape of a
# traceback line -- was never matched; only a "/" glued to a word was. A home
# path now starts anywhere except after a word character, a dot or a dash,
# so a URL's "example.com/Users/x" and a relative "src/home/x" are left alone.
_POSIX_NAME_WORD = r"[^/\s\"']+"
_POSIX_HOME_NAME = (
    r"(?:" + _POSIX_NAME_WORD + r"(?:\x20" + _POSIX_NAME_WORD + r"){1,3}(?=[/\"'])"
    r"|" + _POSIX_NAME_WORD + r")"
)
_POSIX_PATH_RE = re.compile(
    r"(?<![\w.\-])/(?:home|Users)/" + _POSIX_HOME_NAME + r"(?:/[^/\s\"']+)*"
)
_MACOS_PATH_RE = re.compile(r"(?<![\w.\-])/Users/" + _POSIX_HOME_NAME + r"(?:/[^/\s\"']+)*")


def _home_folder_re() -> re.Pattern[str] | None:
    """This machine's own home folder, in every spelling a report quotes it.

    The patterns above have to guess where a name with spaces ends; the real
    home folder needs no guess, so it is cut exactly -- even at the end of a
    line, where no separator follows to show the name is a folder.
    """
    try:
        home = os.path.expanduser("~")
    except Exception:  # noqa: BLE001 - no home folder is nothing to redact
        return None
    parts = [part for part in re.split(r"[\\/]+", home or "") if part]
    if home == "~" or len(parts) < 2:
        return None
    sep = r"(?:\\{1,2}|/)"
    lead = sep if home[:1] in "\\/" else ""
    flags = re.IGNORECASE if os.name == "nt" else 0
    return re.compile(
        lead + sep.join(re.escape(part) for part in parts) + r"(?=[\\/\"'\s]|$)", flags
    )


def redact_home_folder(text: str) -> str:
    """Replace this machine's own home folder in *text* with ``[PATH]``."""
    pattern = _home_folder_re()
    return pattern.sub("[PATH]", text) if pattern is not None else text


# Simple email regex — used to drop addresses from the bundle.
_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+\-]+@[A-Za-z0-9.\-]+\.[A-Za-z]{2,}\b")

# Hex / base64-looking long tokens (>=32 chars of [0-9a-fA-F-_]).
_TOKEN_RE = re.compile(r"\b[A-Fa-f0-9_\-]{32,}\b")

# Modern API key prefixes that contain non-hex characters and would escape
# _TOKEN_RE: GitHub tokens (ghp_/gho_/ghu_/ghs_/ghr_/github_pat_ -- gho_ is
# the Copilot device-flow token, ghu_ a GitHub App user token), OpenAI (sk-),
# AWS access keys (AKIA), Slack (xoxb-/xoxp-), generic long alphanumeric keys.
# 2026-10-16 (D-31): the cloud speech providers' key shapes -- Groq (gsk_),
# ElevenLabs (sk_), AWS temporary keys (ASIA).
# 2026-11-07 (Forms payments): Stripe's restricted keys (rk_live_/rk_test_)
# and webhook signing secrets (whsec_), and PayPal's OAuth access tokens
# (A21AA...). QUILL never holds any of them -- the QAF plugin keeps them on
# the site -- but a WordPress error pasted into a report could carry one.
# Stripe's secret keys are sk_, already covered.
_PREFIXED_KEY_RE = re.compile(
    r"(?:ghp_|gho_|ghu_|ghs_|ghr_|github_pat_|sk-|sk_|rk_live_|rk_test_|whsec_|gsk_|AKIA|ASIA|A21AA)"
    r"[A-Za-z0-9_\-]{16,}"
    r"|"
    r"xox[bp]-[A-Za-z0-9_\-]{20,}"
    r"|"
    r"\b[A-Za-z0-9_\-]{36,}\b"
)

# Microsoft-style account tokens (TDI / refresh / eyJ… JWT).
_JWT_RE = re.compile(r"\beyJ[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\.[A-Za-z0-9_\-]{10,}\b")

# URL userinfo (https://user:password@host/...) — private podcast feeds embed
# credentials this way for playback engines that only take a URL string.
# icecast://source:password@host/mount is how FFmpeg names a stream server (#4715
# E1-8), so a stream URL's login is cut like a web address's.
_URL_USERINFO_RE = re.compile(r"(\b(?:https?|icecast|icy|shout|rtmps?|rtsp|ftps?)://)[^/\s@]+@")

# Browser sign-in cookies (Quill Radio's "Use my YouTube sign-in"): Quill
# never writes one anywhere, and these make sure a yt-dlp debug line or a
# pasted cookies.txt row cannot carry one into a log or a crash bundle either.
# Google's session cookie names, and the Netscape cookies.txt row shape
# (domain, flag, path, secure, expiry, name, value -- tab separated).
_COOKIE_NAME_RE = re.compile(
    r"(?:\b(?:SAPISID|APISID|HSID|SSID|SID|SIDCC|LOGIN_INFO|PREF|VISITOR_INFO1_LIVE)"
    r"|__Secure-[0-9A-Za-z_-]+)\s*[=:\t]\s*\S+"
)
_NETSCAPE_COOKIE_RE = re.compile(
    r"^#?(?:HttpOnly_)?\.?[A-Za-z0-9.-]+\t(?:TRUE|FALSE)\t/[^\t]*\t(?:TRUE|FALSE)\t\d+\t"
)

# A short secret carried as a URL query value: ``?key=abc123``, ``?code=xyz``
# (an OAuth authorization code), ``&sig=...`` and ``&sas=...`` (signed storage
# links). "key", "code", "sig" and "sas" are not in ``_SECRET_NAME_RE`` -- alone
# they are ordinary words -- and a short value is not token-shaped, so until
# 2026-12 it reached a bundle and quill.log whole (review #2365). Only after a
# "?" or "&", which is what makes it a query value and not a sentence.
_QUERY_SECRET_RE = re.compile(
    r"(?i)([?&](?:key|code|sig|sas|apikey|api_key|access_token|id_token|"
    r"refresh_token|token|signature|auth|password|secret)=)[^&\s\"'#<>]+"
)


def redact_url_query_secrets(text: str) -> str:
    """*text* with the value of every secret-named URL query field cut.

    The field name stays (``?code=[REDACTED]``), so a report still shows which
    request it was.
    """
    return _QUERY_SECRET_RE.sub(r"\1[REDACTED]", text)


_MAX_LINE_BYTES = 4096

# Flag names (normalized: leading dashes stripped, lower-cased) whose
# *following* argv element carries a secret value and must be redacted --
# e.g. ``--password hunter2`` / ``--api-key sk-…``. Used by
# :func:`format_args_for_log` for the split-argv case that the per-arg
# token regexes cannot catch.
_SECRET_VALUE_FLAGS = frozenset({
    "password",
    "passwd",
    "pass",
    "passphrase",
    "token",
    "api-key",
    "api_key",
    "apikey",
    "key",
    "secret",
    "client-secret",
    "client_secret",
    "auth",
    "authorization",
    "bearer",
    "access-key",
    "access_key",
    "cookie",
    "cookies",
    "cookiefile",
})


#: The literal values of secrets QUILL holds in memory right now -- a speech
#: provider's key read from the credential store (D-31) -- scrubbed wherever
#: they appear, whatever shape they have. Never written anywhere.
_KNOWN_SECRETS: set[str] = set()
_MIN_KNOWN_SECRET = 8


def remember_secret(value: str) -> None:
    """Scrub *value* from every redacted line from now on (this process only).
    Values shorter than eight characters are ignored: too likely to be a word."""
    text = str(value or "").strip()
    if len(text) >= _MIN_KNOWN_SECRET:
        _KNOWN_SECRETS.add(text)


def redact_known_secrets(text: str) -> str:
    """*text* with every remembered secret replaced by ``[SECRET]``."""
    for secret in sorted(tuple(_KNOWN_SECRETS), key=len, reverse=True):
        if secret in text:
            text = text.replace(secret, "[SECRET]")
    return text


def redact_source_tokens(text: str) -> str:
    """Replace known API key patterns in *text* with ``[TOKEN]``.

    Lighter than :func:`redact_text_for_bundle`: only tokens are
    replaced, paths and emails are preserved. Used for console history
    so code structure is readable but accidental key pastes are masked.
    """
    text = _TOKEN_RE.sub("[TOKEN]", text)
    text = _JWT_RE.sub("[JWT]", text)
    text = _PREFIXED_KEY_RE.sub("[TOKEN]", text)
    text = _URL_USERINFO_RE.sub(r"\1", text)
    return redact_url_query_secrets(text)


def redact_url_userinfo(text: str) -> str:
    """Strip ``user:password@`` userinfo from any URL in *text*."""
    return _URL_USERINFO_RE.sub(r"\1", text)


def redact_command_arg(arg: str) -> str:
    """Return a redacted form of a single command-line argument.

    The redaction rules are intentionally simple: anything that looks
    like a secret value (key=, --token, etc.) is replaced wholesale.
    Long hex/base64-looking tokens are shortened. Paths are stripped
    down to their trailing component. Each argument is also length-
    capped to keep log lines readable.
    """

    if not arg:
        return arg
    arg = redact_url_query_secrets(redact_known_secrets(arg))
    original = arg
    if _SECRET_NAME_RE.search(arg):
        return "[REDACTED]"
    # Drop the JWT / long token first to avoid double work.
    if _JWT_RE.search(arg) or _TOKEN_RE.search(arg) or _PREFIXED_KEY_RE.search(arg):
        arg = _TOKEN_RE.sub("[TOKEN]", arg)
        arg = _JWT_RE.sub("[JWT]", arg)
        arg = _PREFIXED_KEY_RE.sub("[TOKEN]", arg)
    arg = _URL_USERINFO_RE.sub(r"\1", arg)
    arg = redact_home_folder(arg)
    arg = _WINDOWS_PATH_RE.sub("[PATH]", arg)
    arg = _POSIX_PATH_RE.sub("[PATH]", arg)
    arg = _MACOS_PATH_RE.sub("[PATH]", arg)
    arg = _EMAIL_RE.sub("[EMAIL]", arg)
    if len(arg) > 200:
        arg = arg[:200] + "…"
    return arg or original  # never return an empty string


def format_args_for_log(args: Sequence[str]) -> str:
    """Render a subprocess ``args`` list for safe logging.

    The executable basename is preserved (so support can see which tool
    was launched), the count of arguments is preserved, and every
    argument is run through :func:`redact_command_arg`. The output
    format is stable and easy to test::

        piper --model en_US-amy-medium.onnx --output_file out.wav — 4 args
    """

    if not args:
        return "(no args)"
    exe = args[0]
    # Use only the basename, never a full path, to avoid leaking the
    # install location.
    exe_base = exe.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    rest = list(args[1:])
    # A secret is frequently passed as a value in the argv element that
    # *follows* a flag (``--password hunter2``, ``--token …``, ``-w …``
    # for the macOS ``security`` CLI). The flag itself carries the
    # secret-shaped keyword but the value does not, so it slips past
    # redact_command_arg's per-arg token regexes. Redact the element after
    # any secret-shaped flag -- for every executable, not just ``security``
    # -- before the generic per-arg pass so the value can never appear.
    for i, a in enumerate(rest):
        if i + 1 >= len(rest):
            break
        # Only an actual flag (leading dash) redacts the element after it --
        # a bare value that merely equals a keyword must not shift redaction
        # onto its neighbour.
        if not a.startswith("-"):
            continue
        flag = a.lstrip("-").lower()
        if a == "-w" or flag in _SECRET_VALUE_FLAGS:
            rest[i + 1] = "[REDACTED]"
    rest = [redact_command_arg(a) for a in rest]
    if not rest:
        return f"{exe_base} — 0 args"
    return f"{exe_base} {' '.join(rest)} — {len(rest)} args"


def redact_user_name(text: str, name: str | None = None) -> str:
    """Replace the signed-in user's name with ``<user>``, as a whole word only.

    Paths are already cut at the user folder; this catches the name on its
    own ("signed in as jeff"). Whole words only, so a user called "Al" does
    not turn "Alt" into "<user>t". The rule and its test are from Kelly
    Ford's Quick Describe, whose bug reports do the same.
    """
    if name is None:
        name = os.environ.get("USERNAME") or os.environ.get("USER") or ""
    name = name.strip()
    if len(name) < 2:
        return text
    pattern = rf"(?<![\w]){re.escape(name)}(?![\w])"
    return re.sub(pattern, "<user>", text, flags=re.IGNORECASE)


def home_folder_name() -> str:
    """The home folder's own name when it holds a space, else ``""``.

    A home folder named "Jane Doe" is cut as a path, but the sign-in name the
    bare-name pass knows (``USERNAME``) is usually a different, single word, so
    "Jane Doe" written on its own -- "profile of Jane Doe", a OneDrive folder
    named after the person -- stayed in a report (review #2497). Only a name
    with a space is returned: a one-word folder is either the sign-in name,
    which is already cut, or a word such as "admin" whose removal would damage
    every line that uses it.
    """
    try:
        home = os.path.expanduser("~")
    except Exception:  # noqa: BLE001 - no home folder is nothing to redact
        return ""
    if not home or home == "~":
        return ""
    name = re.split(r"[\\/]+", home.rstrip("\\/"))[-1].strip()
    return name if " " in name else ""


def redact_text_for_bundle(
    text: str,
    *,
    line_cap: int = _MAX_LINE_BYTES,
) -> str:
    """Redact every line of ``text`` for inclusion in a crash bundle.

    The bundle redaction contract (H-2) says that before any text
    file is added to the diagnostic zip, every line must be
    passed through this helper. The redaction rules are:

    - apply :func:`redact_command_arg` to the line as a whole (so
      command-style "args=…" log lines are sanitized);
    - drop the line entirely if it matches a known-secret regex;
    - truncate the line to ``line_cap`` bytes with a tail marker.

    Returns the redacted text and a count of dropped/truncated lines
    in a side channel via the :class:`BundleRedactionStats` returned
    alongside (use :func:`redact_text_for_bundle_with_stats`).
    """

    redacted, _stats = redact_text_for_bundle_with_stats(text, line_cap=line_cap)
    return redacted


def redact_outbound_line(text: str, *, keep_prefix: str = "") -> str:
    """One line of outbound text -- an email subject, a support fact -- redacted.

    :func:`redact_text_for_bundle` *drops* a line that is all secret, which
    is right for a log and wrong for a subject: the line would vanish and
    leave nothing to say what happened. Here the secret goes and a marker
    stays, so a crash subject still reads ``RuntimeError: [REDACTED]``
    (*keep_prefix*). Whitespace is collapsed first: a subject has one line.
    Added 2026-11, when a credential in an exception's text was found in the
    crash email's subject although the preview and body were clean.
    """
    single = re.sub(r"\s+", " ", text or "").strip()
    if not single:
        return ""
    redacted = redact_text_for_bundle(single).strip()
    if redacted:
        return redacted
    if keep_prefix and single.startswith(keep_prefix):
        return keep_prefix + "[REDACTED]"
    return "[REDACTED]"


class BundleRedactionStats:
    """Tally of redaction actions taken by :func:`redact_text_for_bundle_with_stats`."""

    __slots__ = ("lines_in", "lines_dropped", "lines_truncated", "tokens_dropped")

    def __init__(self) -> None:
        self.lines_in = 0
        self.lines_dropped = 0
        self.lines_truncated = 0
        self.tokens_dropped = 0

    def as_dict(self) -> dict[str, int]:
        return {
            "lines_in": self.lines_in,
            "lines_dropped": self.lines_dropped,
            "lines_truncated": self.lines_truncated,
            "tokens_dropped": self.tokens_dropped,
        }


def _line_is_pure_secret(line: str) -> bool:
    """A line is "pure secret" if it is, or contains, a secret value
    that should be dropped entirely. The check is intentionally
    conservative: false positives are fine (the user can run
    "redaction_receipt" to see what was dropped), false negatives
    are not (we promised to drop secrets)."""

    stripped = line.strip()
    if not stripped:
        return False
    # A snapshot: remember_secret can add from another thread while a bundle is
    # being built, and iterating the live set then raises "Set changed size
    # during iteration" from inside the crash reporter (review #2365).
    if any(secret in stripped for secret in tuple(_KNOWN_SECRETS)):
        return True
    if _SECRET_NAME_RE.search(stripped):
        return True
    if _JWT_RE.search(stripped):
        return True
    if _COOKIE_NAME_RE.search(stripped) or _NETSCAPE_COOKIE_RE.search(line):
        return True
    # A whole-line base64 token with a known-secret header.
    if stripped.startswith(("Bearer ", "Basic ", "Authorization:", "X-API-Key:")):
        return True
    return False


def redact_text_for_bundle_with_stats(
    text: str,
    *,
    line_cap: int = _MAX_LINE_BYTES,
) -> tuple[str, BundleRedactionStats]:
    """Redact ``text`` line-by-line and return (text, stats)."""

    stats = BundleRedactionStats()
    folder_name = home_folder_name()
    out: list[str] = []
    for line in text.splitlines():
        stats.lines_in += 1
        if _line_is_pure_secret(line):
            stats.lines_dropped += 1
            stats.tokens_dropped += 1
            continue
        redacted = redact_user_name(redact_command_arg(line))
        if folder_name:
            redacted = redact_user_name(redacted, folder_name)
        if redacted != line:
            stats.tokens_dropped += 1
        if len(redacted) > line_cap:
            stats.lines_truncated += 1
            redacted = redacted[:line_cap] + "…[truncated]"
        out.append(redacted)
    return ("\n".join(out) + ("\n" if text.endswith("\n") else ""), stats)


# Command-id grammar used by the crash-bundle contract (H-3):
# "Only well-formed command ids (e.g. "open_file", "save", "find") are
# stored in recent_commands. Drop anything that doesn't match."
_COMMAND_ID_RE = re.compile(r"^[a-z][a-z0-9_.\-]{0,63}$")


def filter_recent_commands(commands: Sequence[str] | None) -> list[str]:
    """Validate ``recent_commands`` for inclusion in the crash bundle.

    Any string that does not match the command-id grammar is dropped.
    The caller is expected to use the return value as the bundle's
    ``recent_commands`` list, and to log the dropped count if it
    matters.
    """

    if not commands:
        return []
    return [c for c in commands if isinstance(c, str) and _COMMAND_ID_RE.match(c)]


_PRESENTING_HIDDEN = "a key, hidden"
_PRIVATE_KEY_BEGIN = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----", re.I)
_PRIVATE_KEY_END = re.compile(r"-----END [A-Z ]*PRIVATE KEY-----", re.I)


def redact_presenting_text(text: str) -> str:
    """Mask secrets without logging's line caps or path/email removal.

    Use existing remembered/token/name/flag rules. When a line contains a
    credential assignment or secret flag, hide the entire line rather than
    risk leaving a quoted password's remainder. PEM bodies are hidden until
    their end, including unfinished blocks. This is a presentation helper,
    not a guarantee that arbitrary unrecognized private prose is safe.
    """
    known = redact_known_secrets(text)
    rows = []
    in_private_key = False
    for raw in known.splitlines(keepends=True):
        line = raw.rstrip("\r\n")
        ending = raw[len(line) :]
        if _PRIVATE_KEY_BEGIN.search(line):
            in_private_key = not bool(_PRIVATE_KEY_END.search(line))
            rows.append(_PRESENTING_HIDDEN + ending)
            continue
        if in_private_key:
            in_private_key = not bool(_PRIVATE_KEY_END.search(line))
            rows.append(_PRESENTING_HIDDEN + ending)
            continue
        flags = re.findall(r"(?<!\w)--?([a-zA-Z_-]+)(?=\s|=|$)", line)
        has_flag = any(flag.lower() in _SECRET_VALUE_FLAGS or flag == "w" for flag in flags)
        if _SECRET_NAME_RE.search(line) or has_flag:
            rows.append(_PRESENTING_HIDDEN + ending)
            continue
        clean = redact_source_tokens(line)
        for marker in ("[SECRET]", "[TOKEN]", "[JWT]", "[REDACTED]"):
            clean = clean.replace(marker, _PRESENTING_HIDDEN)
        rows.append(clean + ending)
    return "".join(rows)
