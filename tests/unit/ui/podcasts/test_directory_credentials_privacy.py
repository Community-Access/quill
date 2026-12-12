"""Only synthetic values. The edit command must never disclose a secret."""

from types import SimpleNamespace

from quill.core.podcasts import podcast_index
from quill.ui.podcasts import directory_credentials_dialog as credentials


def test_credential_command_never_prefills_with_the_app_credentials(monkeypatch):
    monkeypatch.setattr(podcast_index, "stored_credentials", lambda: ("", ""))
    monkeypatch.setattr(podcast_index, "bundled_credentials", lambda: ("app-key", "app-value"))
    fields = []

    def dialog(parent, *, key, secret, announce_cb):
        fields.append((key, secret))
        return SimpleNamespace(show=lambda: None)

    monkeypatch.setattr(credentials, "DirectoryCredentialsDialog", dialog)
    credentials.open_directory_credentials(object())
    assert fields == [("", "")]


def test_check_announces_only_the_length_or_absence_of_a_secret():
    dialog = object.__new__(credentials.DirectoryCredentialsDialog)
    spoken = []
    dialog._announce = spoken.append
    dialog._secret = SimpleNamespace(GetValue=lambda: " sample42 ")
    dialog._review_length()
    dialog._secret = SimpleNamespace(GetValue=lambda: " ")
    dialog._review_length()
    assert spoken == ["Secret length is 8 characters.", "No secret entered."]


def test_save_cannot_remove_one_half_of_the_pair(monkeypatch):
    from quill.platform.windows import credential_manager

    writes = []
    monkeypatch.setattr(credential_manager, "save_generic_credential", lambda *a: writes.append(a))
    monkeypatch.setattr(
        credential_manager, "delete_generic_credential", lambda *a: writes.append(a)
    )
    monkeypatch.setattr(podcast_index, "stored_credentials", lambda: ("key", "sample"))
    monkeypatch.setattr(
        credentials,
        "DirectoryCredentialsDialog",
        lambda *args, **kwargs: SimpleNamespace(show=lambda: ("key", "")),
    )
    spoken = []
    credentials.open_directory_credentials(SimpleNamespace(_announce=spoken.append))
    assert writes == []
    assert spoken == ["Enter both the key and secret, or clear both. Credentials unchanged."]
