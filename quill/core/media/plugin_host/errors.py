"""Coded errors for the plugin host (GATE-EC)."""

from __future__ import annotations

from quill.core.media.errors import MediaError


class PluginHostError(MediaError):
    """The plugin helper could not be started or stopped answering."""

    code = "QUILL-MEDIA-PLUGINHOST-FAILED"


class PluginBundleError(PluginHostError):
    """A path the user chose is not a loadable 64-bit VST3 plugin."""

    code = "QUILL-MEDIA-PLUGINHOST-BUNDLE"


class PluginPresetError(PluginHostError):
    """A saved plugin preset could not be read."""

    code = "QUILL-MEDIA-PLUGINHOST-PRESET"


class ProtocolError(PluginHostError):
    """A line on the helper pipe was not a message we understand."""

    code = "QUILL-MEDIA-PLUGINHOST-PROTOCOL"


__all__ = ["PluginBundleError", "PluginHostError", "PluginPresetError", "ProtocolError"]
