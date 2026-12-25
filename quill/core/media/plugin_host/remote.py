"""A :class:`~.params.ParameterSource` backed by one slot of the running helper."""

from __future__ import annotations

from quill.core.media.plugin_host.errors import ProtocolError
from quill.core.media.plugin_host.params import ParameterInfo, index_parameters
from quill.core.media.plugin_host.session import PluginHostSession


def _rows(message: dict[str, object]) -> list[ParameterInfo]:
    slots = message.get("slots")
    if not isinstance(slots, list) or not slots or not isinstance(slots[0], dict):
        raise ProtocolError("The helper sent parameters in a shape this Player does not read.")
    rows = slots[0].get("params")
    return (
        index_parameters(r for r in rows if isinstance(r, dict)) if isinstance(rows, list) else []
    )


class HelperParameterSource:
    """Reads and sets the parameters of plugin *slot* in the helper's chain."""

    def __init__(self, session: PluginHostSession, slot: int) -> None:
        self._session = session
        self._slot = slot

    def describe(self) -> list[ParameterInfo]:
        return _rows(self._session.request("describe", slot=self._slot))

    def set_normalized(self, key: str, value: float) -> ParameterInfo:
        # The helper applies the change at the next audio block and answers
        # with the plugin's own text for the value it settled on.
        rows = _rows(self._session.request("param", slot=self._slot, name=key, value=value))
        for row in rows:
            if row.key == key:
                return row
        raise ProtocolError(f"The helper did not report {key} after setting it.")

    def get_state(self) -> bytes:
        """The plugin's own state blob (what parameters cannot carry), for a preset."""
        import base64

        reply = self._session.request("state", slot=self._slot)
        state = reply.get("state")
        if not isinstance(state, str):
            raise ProtocolError("The helper sent no plugin state.")
        return base64.b64decode(state)

    def restore_state(self, state: bytes) -> list[ParameterInfo]:
        """Put a preset's state blob back; return every parameter as it now is."""
        import base64

        encoded = base64.b64encode(state).decode("ascii")
        return _rows(self._session.request("restore", slot=self._slot, state=encoded))


__all__ = ["HelperParameterSource"]
