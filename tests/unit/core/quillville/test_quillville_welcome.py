"""The welcome's rules (qv.md 1a) and the edition choices it leaves behind."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path

from quillville_fakes import FakeComputer, app_row, catalogue_payload, entry, write_portable_zip

from quill.core.quillville.actions import (
    ActionEnvironment,
    install_app,
    release_edition_portable,
    uninstall_app,
)
from quill.core.quillville.catalog import parse_catalogue
from quill.core.quillville.fetch import AppRelease
from quill.core.quillville.local import LocalInstall, portable_home, portable_homes, resolve_all
from quill.core.quillville.settings import (
    SETTINGS_FILE,
    QuillVilleSettings,
    load_settings,
    save_settings,
)
from quill.core.quillville.welcome import (
    INTENTS,
    PAGE_TITLES,
    WelcomeChoices,
    apply_choices,
    default_portable_folder,
    environment_for,
    initial_choices,
    suggest_first_apps,
)
from quill.platform.windows.authenticode import VALID, SignatureCheck

# -- the pages ------------------------------------------------------------------------ #


def test_four_pages_each_titled_with_where_you_are() -> None:
    assert len(PAGE_TITLES) == 4
    for number, title in enumerate(PAGE_TITLES, start=1):
        assert title.endswith(f"({number} of 4)")


def test_every_page_title_has_an_f1_purpose() -> None:
    from quill.core.quillville.surface_help import PURPOSES

    for title in PAGE_TITLES:
        assert PURPOSES.get(title), title


def test_the_suggestion_access_keys_are_all_different() -> None:
    letters = [label[label.index("&") + 1].lower() for label, _question in INTENTS]
    assert len(letters) == len(set(letters))
    # Not Back, Next, Finish, Browse, a choice's letter or the folder's.
    assert not set(letters) & set("bnfoipdamse")


# -- the first suggestions ---------------------------------------------------------------- #


def _street() -> list:
    return list(
        parse_catalogue(
            catalogue_payload(
                app_row("radio", tasks=["listen to the radio"], summary="Internet radio."),
                app_row("weather", tasks=["know about the weather"], summary="Forecasts."),
                app_row("studio", tasks=["record or edit audio"], summary="Record audio."),
            )
        ).apps
    )


def test_each_task_is_answered_by_an_app_not_yet_installed() -> None:
    suggestions = suggest_first_apps(_street(), installed=["weather"])
    keys = [suggestion.app_key for suggestion in suggestions]
    assert "weather" not in keys
    assert keys == ["radio", "studio"]
    assert suggestions[0].checkbox_label == "Listen to the &radio: Quill Radio"


def test_no_app_is_offered_twice_and_nothing_installed_is_offered() -> None:
    assert suggest_first_apps(_street(), installed=["radio", "weather", "studio"]) == []
    one = [entry(key="radio", tasks=["listen to the radio", "know about the weather"])]
    assert [s.app_key for s in suggest_first_apps(one, installed=[])] == ["radio"]


# -- what is preselected ---------------------------------------------------------------- #


def test_the_edition_preselected_matches_how_quillville_started(computer: FakeComputer) -> None:
    settings = QuillVilleSettings()
    assert initial_choices(settings, computer.env()).portable is False
    computer.portable = True
    assert initial_choices(settings, computer.env()).portable is True


def test_an_earlier_answer_is_preselected_over_the_edition(computer: FakeComputer) -> None:
    settings = QuillVilleSettings(default_edition="portable", default_channel="beta")
    choices = initial_choices(settings, computer.env())
    assert choices.portable is True and choices.beta is True


def test_the_portable_folder_suggested(computer: FakeComputer, tmp_path: Path) -> None:
    # An installed QuillVille lives in Program Files, which a portable copy cannot write to.
    assert default_portable_folder(computer.env(), home=tmp_path) == tmp_path / "QUILL Apps"
    computer.portable = True
    assert computer.quillville_dir is not None
    assert default_portable_folder(computer.env()) == computer.quillville_dir.parent


# -- what Finish writes ------------------------------------------------------------------- #


def test_finish_writes_every_answer_and_they_survive_a_restart(tmp_path: Path) -> None:
    settings = QuillVilleSettings()
    apply_choices(
        settings,
        WelcomeChoices(
            portable=True,
            portable_folder=str(tmp_path / "stick"),
            install_automatically=True,
            beta=True,
        ),
    )
    save_settings(tmp_path, settings)
    again = load_settings(tmp_path)
    assert again.welcome_shown is True
    assert again.default_edition == "portable"
    assert again.portable_folder == str(tmp_path / "stick")
    assert again.install_automatically is True
    assert again.default_channel == "beta"


def test_choosing_installed_keeps_the_folder_chosen_before() -> None:
    settings = QuillVilleSettings(portable_folder="E:\\Apps")
    apply_choices(settings, WelcomeChoices(portable=False, portable_folder="F:\\Other"))
    assert settings.default_edition == "installed"
    assert settings.portable_folder == "E:\\Apps"
    assert settings.default_channel == "stable"


def test_unusable_saved_values_are_defaults(tmp_path: Path) -> None:
    (tmp_path / SETTINGS_FILE).write_text(
        json.dumps({
            "welcome_shown": "yes",
            "default_edition": "floppy",
            "portable_folder": 3,
            "app_editions": {"radio": "portable", "../x": "portable", "cast": "zip"},
            "default_channel": "nightly",
        }),
        encoding="utf-8",
    )
    settings = load_settings(tmp_path)
    assert settings.welcome_shown is False
    assert settings.default_edition == ""
    assert settings.portable_folder == ""
    assert settings.app_editions == {"radio": "portable"}
    assert settings.default_channel == "stable"


# -- which download each app takes ---------------------------------------------------------- #


def test_the_edition_order_on_the_computer_then_the_app_then_the_welcome(
    computer: FakeComputer,
) -> None:
    none = LocalInstall("radio", "none")
    env = computer.env()
    assert release_edition_portable(none, env) is False
    env = environment_for(QuillVilleSettings(default_edition="portable"), env)
    assert release_edition_portable(none, env) is True
    env = environment_for(
        QuillVilleSettings(default_edition="portable", app_editions={"radio": "installed"}), env
    )
    assert release_edition_portable(none, env) is False
    # The edition already here wins over every choice.
    assert release_edition_portable(LocalInstall("radio", "portable"), env) is True


def test_a_portable_default_from_an_installed_quillville_uses_its_own_folder(
    computer: FakeComputer, tmp_path: Path
) -> None:
    settings = QuillVilleSettings(default_edition="portable", portable_folder=str(tmp_path / "s"))
    env = environment_for(settings, computer.env())
    assert portable_home(env) == tmp_path / "s"
    assert computer.quillville_dir is not None
    assert portable_homes(env) == (tmp_path / "s", computer.quillville_dir.parent)


def test_a_portable_copy_in_the_chosen_folder_is_found(
    computer: FakeComputer, tmp_path: Path
) -> None:
    folder = tmp_path / "stick" / "QuillRadio"
    computer.add_file(folder / "QuillRadio.exe")
    settings = QuillVilleSettings(portable_folder=str(tmp_path / "stick"))
    env = environment_for(settings, computer.env())
    local = resolve_all([entry()], env)["radio"]
    assert local.kind == "portable" and local.folder == folder


def _portable_release() -> AppRelease:
    name = "Quill-Radio-Portable-3.1.0.zip"
    url = f"https://github.com/Community-Access/quill/releases/download/t/{name}"
    return AppRelease(
        "radio", "3.1.0", "quill-radio-v3.1.0", "", "", False, "portable", name, url, "c" * 64
    )


def test_a_portable_install_goes_in_the_chosen_folder_made_first(
    computer: FakeComputer, tmp_path: Path
) -> None:
    made: list[Path] = []
    extracted: list[Path] = []
    env = ActionEnvironment(
        download=lambda _url, dest, *_a: write_portable_zip(dest),
        extract=lambda _archive, dest: extracted.append(dest),
        make_dir=made.append,
        unlink=lambda _p: None,
        download_dir=tmp_path / "downloads",
        verify_signature=lambda _p: SignatureCheck(VALID, signer="Jeffrey Bishop"),
        publisher_for=lambda _key: "Jeffrey Bishop",
    )
    stick = tmp_path / "stick"
    local_env = environment_for(QuillVilleSettings(portable_folder=str(stick)), computer.env())
    result = install_app(entry(), _portable_release(), local_env=local_env, env=env)
    assert result.ok, result.message
    assert made == [stick] and extracted == [stick]
    assert result.installed_dir == str(stick / "QuillRadio")


def test_a_portable_app_in_the_chosen_folder_can_be_uninstalled(
    computer: FakeComputer, tmp_path: Path
) -> None:
    stick = tmp_path / "stick"
    folder = stick / "QuillRadio"
    folder.mkdir(parents=True)
    computer.add_file(folder / "QuillRadio.exe")
    removed: list[Path] = []
    env = ActionEnvironment(remove_tree=removed.append, download_dir=tmp_path / "d")
    local = LocalInstall("radio", "portable", folder, folder / "QuillRadio.exe", "3.0.4")
    local_env = environment_for(QuillVilleSettings(portable_folder=str(stick)), computer.env())
    done = uninstall_app(
        entry(), local, local_env=local_env, env=env, confirm_portable_folder=folder
    )
    assert done.ok, done.message
    assert removed == [folder]
    # Anywhere else is still refused.
    elsewhere = replace(local_env, portable_parent=None)
    refused = uninstall_app(
        entry(), local, local_env=elsewhere, env=env, confirm_portable_folder=folder
    )
    assert not refused.ok
