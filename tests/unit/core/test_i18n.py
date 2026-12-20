"""Tests for the i18n helpers behind the display-language switcher."""

from __future__ import annotations

from pathlib import Path

import quill.core.i18n as i18n


def test_language_display_name_exact_base_and_fallback() -> None:
    assert i18n.language_display_name("en") == "English"
    # Base-language fallback: a regional variant uses the base language name.
    assert i18n.language_display_name("fr_CA").startswith("French")
    assert i18n.language_display_name("fr-CA").startswith("French")
    # Unknown tag falls back to the tag itself.
    assert i18n.language_display_name("xx") == "xx"


def test_available_languages_lists_only_compiled(tmp_path: Path, monkeypatch) -> None:
    locale_dir = tmp_path / "locale"
    # A language with a compiled .mo is listed.
    (locale_dir / "fr" / "LC_MESSAGES").mkdir(parents=True)
    (locale_dir / "fr" / "LC_MESSAGES" / "quill.mo").write_bytes(b"")
    # A language with only a .po (no .mo) is not yet switchable.
    (locale_dir / "de" / "LC_MESSAGES").mkdir(parents=True)
    (locale_dir / "de" / "LC_MESSAGES" / "quill.po").write_text("", encoding="utf-8")
    monkeypatch.setattr(i18n, "_LOCALE_DIR", locale_dir)
    assert i18n.available_languages() == ["fr"]


def test_available_languages_empty_when_only_template(monkeypatch) -> None:
    monkeypatch.setattr(i18n, "_LOCALE_DIR", Path("/does/not/exist"))
    assert i18n.available_languages() == []


def test_windows_locale_names_map_to_gettext_tags() -> None:
    assert i18n._to_gettext_tag("French_France") == "fr_FR"
    assert i18n._to_gettext_tag("Portuguese_Brazil") == "pt_BR"
    assert i18n._to_gettext_tag("German_Germany.1252") == "de_DE"
    # No alias for the full name: fall back to the language alone.
    assert i18n._to_gettext_tag("English_United States") == "en"
    assert i18n._to_gettext_tag("Spanish_Mexico") == "es"
    # POSIX and BCP 47 names pass through with gettext's underscore.
    assert i18n._to_gettext_tag("fr_CA.UTF-8") == "fr_CA"
    assert i18n._to_gettext_tag("pt-BR") == "pt_BR"
    assert i18n._to_gettext_tag("C") is None
    assert i18n._to_gettext_tag("") is None


def test_detect_os_language_prefers_the_windows_ui_language(monkeypatch) -> None:
    monkeypatch.setattr(i18n, "_windows_ui_language", lambda: "fr_FR")
    monkeypatch.setattr(i18n.locale, "getlocale", lambda: ("German_Germany", "1252"))
    assert i18n._detect_os_language() == "fr_FR"


def test_detect_os_language_maps_a_windows_getlocale_name(monkeypatch) -> None:
    monkeypatch.setattr(i18n, "_windows_ui_language", lambda: None)
    monkeypatch.setattr(i18n.locale, "getlocale", lambda: ("French_France", "1252"))
    assert i18n._detect_os_language() == "fr_FR"
    monkeypatch.setattr(i18n.locale, "getlocale", lambda: ("Klingon_Qo'noS", "1252"))
    assert i18n._detect_os_language() == "en"


def test_windows_ui_language_uses_the_lcid_table(monkeypatch) -> None:
    import ctypes
    import types

    kernel32 = types.SimpleNamespace(GetUserDefaultUILanguage=lambda: 0x040C)
    monkeypatch.setattr(i18n.os, "name", "nt")
    monkeypatch.setattr(ctypes, "windll", types.SimpleNamespace(kernel32=kernel32), raising=False)
    assert i18n._windows_ui_language() == "fr_FR"


def test_init_locale_detects_and_loads_a_windows_language(tmp_path: Path, monkeypatch) -> None:
    import gettext

    locale_dir = tmp_path / "locale"
    messages = locale_dir / "fr_FR" / "LC_MESSAGES"
    messages.mkdir(parents=True)
    _write_mo(messages / "quill.mo", {"Open file": "Ouvrir le fichier"})
    monkeypatch.setattr(i18n, "_LOCALE_DIR", locale_dir)
    monkeypatch.setattr(i18n, "_windows_ui_language", lambda: None)
    monkeypatch.setattr(i18n.locale, "getlocale", lambda: ("French_France", "1252"))
    try:
        assert i18n.init_locale() == "fr_FR"
        assert i18n._("Open file") == "Ouvrir le fichier"
    finally:
        i18n._translation = gettext.NullTranslations()


def test_init_locale_survives_a_damaged_translation(tmp_path: Path, monkeypatch) -> None:
    locale_dir = tmp_path / "locale"
    messages = locale_dir / "fr" / "LC_MESSAGES"
    messages.mkdir(parents=True)
    (messages / "quill.mo").write_bytes(b"this is not a gettext catalogue")
    monkeypatch.setattr(i18n, "_LOCALE_DIR", locale_dir)

    assert i18n.init_locale("fr") == "fr"
    assert i18n._("Open file") == "Open file"


def _write_mo(path: Path, catalog: dict[str, str]) -> None:
    """A minimal little-endian GNU .mo file holding *catalog*."""
    import struct

    entries = sorted(catalog.items())
    ids = b"".join(k.encode("utf-8") + b"\0" for k, _ in entries)
    strs = b"".join(v.encode("utf-8") + b"\0" for _, v in entries)
    count = len(entries)
    keys_start = 7 * 4 + 16 * count
    values_start = keys_start + len(ids)
    offsets: list[int] = []
    key_offset = 0
    value_offsets: list[int] = []
    value_offset = 0
    for key, value in entries:
        offsets += [len(key.encode("utf-8")), keys_start + key_offset]
        key_offset += len(key.encode("utf-8")) + 1
        value_offsets += [len(value.encode("utf-8")), values_start + value_offset]
        value_offset += len(value.encode("utf-8")) + 1
    header = struct.pack("Iiiiiii", 0x950412DE, 0, count, 7 * 4, 7 * 4 + count * 8, 0, 0)
    path.write_bytes(
        header
        + struct.pack(f"{len(offsets)}i", *offsets)
        + struct.pack(f"{len(value_offsets)}i", *value_offsets)
        + ids
        + strs
    )
