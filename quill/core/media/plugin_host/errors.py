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


class PluginInstallError(PluginHostError):
    """A plugin could not be downloaded, verified or unpacked."""

    code = "QUILL-MEDIA-PLUGINHOST-INSTALL"


class PluginDirectoryError(PluginHostError):
    """The plugin directory is damaged, or its signature does not verify."""

    code = "QUILL-MEDIA-PLUGINHOST-DIRECTORY"


def plain(error: BaseException) -> str:
    """*error*'s sentence without its ``[QUILL-...]`` code, for speaking aloud."""
    return BaseException.__str__(error) or type(error).__name__


__all__ = [
    "plain",
    "PluginBundleError",
    "PluginDirectoryError",
    "PluginHostError",
    "PluginInstallError",
    "PluginPresetError",
    "ProtocolError",
]
