"""Reading, creating and updating Auphonic presets (#2200 PR 5).

Local-only deletion policy (Jeff, 2026-12-21): **this module has no delete.**
A preset or a production is never removed from the account by Quill; the only
writes are the two a person asks for by name through Save as Preset -- create a
new preset, or update the one chosen -- each behind its own consent screen. A
test asserts that no delete function ever appears here.

Every call is one request through the shared client's single reviewed egress
site (``auphonic._json`` -> ``_request``): HTTPS only, verified TLS, a bounded
timeout, the token from the credential store. Nothing here runs on its own;
each function is reached from a button press.

UNVERIFIED against a live account (no account was used): the shape of a preset
read (``data`` holding ``preset_name``, ``algorithms``, ``output_files`` and,
for a multitrack one, ``is_multitrack`` and ``multi_input_files``), and that an
update is a ``POST`` to ``preset/{uuid}.json`` (Auphonic may want ``PATCH``,
which the shared client does not send). See
:data:`quill.core.publish.auphonic_preset_model.PRESET_FIELD_STATUS`.
"""

from __future__ import annotations

import json

from quill.core.publish import auphonic_options as options
from quill.core.publish.auphonic import API_BASE, AuphonicError, Preset, _check_uuid, _json

#: The settings a single-track preset saves; programme info and art never are.
_SINGLE_KEYS = ("algorithms", "output_files")


def get_preset(token: str, preset_uuid: str) -> dict[str, object]:
    """One preset's saved settings (``data`` of its GET), as Auphonic sent them."""
    data = _json(f"{API_BASE}/preset/{_check_uuid(preset_uuid)}.json", token)
    detail = data.get("data")
    if not isinstance(detail, dict):
        raise AuphonicError("Auphonic returned an unexpected response.")
    return detail


def preset_algorithms(detail: dict[str, object]) -> dict[str, object]:
    """A preset's own settings as one ``algorithms`` dict, for "the preset says ...".

    A multitrack preset keeps its per-track settings on its tracks; the first
    track's are folded in under the mix's, since the words only ever say
    "the preset's setting", not which track.
    """
    merged: dict[str, object] = {}
    tracks = detail.get("multi_input_files")
    if isinstance(tracks, list):
        for entry in tracks:
            algorithms = entry.get("algorithms") if isinstance(entry, dict) else None
            if isinstance(algorithms, dict):
                merged.update(algorithms)
                break
    own = detail.get("algorithms")
    if isinstance(own, dict):
        merged.update(own)
    return merged


def create_preset(token: str, body: dict[str, object]) -> Preset:
    """Create a preset on the account from *body*; returns it (uuid and name).

    Only ever called from Save as Preset, after its consent screen.
    """
    data = _json(
        f"{API_BASE}/presets.json",
        token,
        data=json.dumps(body).encode("utf-8"),
        content_type="application/json",
    )
    created = data.get("data")
    if not isinstance(created, dict) or not created.get("uuid"):
        raise AuphonicError("Auphonic did not create the preset.")
    return Preset(
        uuid=_check_uuid(str(created["uuid"])),
        name=str(created.get("preset_name", "") or body.get("preset_name", "")),
    )


def update_preset(token: str, preset_uuid: str, body: dict[str, object]) -> None:
    """Replace the saved settings of preset *preset_uuid* with *body*'s.

    Only ever called from Save as Preset, after its consent screen.
    """
    _json(
        f"{API_BASE}/preset/{_check_uuid(preset_uuid)}.json",
        token,
        data=json.dumps(body).encode("utf-8"),
        content_type="application/json",
    )


def single_body(
    name: str,
    algorithms: dict[str, object],
    output_format: str,
    *,
    base: dict[str, object] | None = None,
) -> dict[str, object]:
    """A single-track preset body: the chosen settings laid over *base*.

    *base* is the preset the person started from, when it was read: its own
    ``algorithms`` stay, and only the fields the person took over change, so
    saving "my loudness" does not quietly drop the rest of the preset. With no
    *base* only what was chosen is saved, and the consent screen says so.
    Programme info, cover art and chapters are never saved in a preset.
    """
    merged = {**(base or {}), **algorithms}
    body: dict[str, object] = {"preset_name": name.strip()}
    if merged:
        body["algorithms"] = merged
    if output_format:
        body["output_files"] = options.outputs(output_format, "", False)
    return body
