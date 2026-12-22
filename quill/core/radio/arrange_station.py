"""Stable, private presentation identities for station directory results."""

from __future__ import annotations

import hashlib
from dataclasses import replace

from quill.core.arrange_presentation import NamedView, project_items
from quill.core.radio.browse_nodes import BrowseNode
from quill.core.radio.models import RadioStation


def station_view_key(station: RadioStation) -> str:
    # The URL may carry user credentials: it must never appear in a view record.
    value = station.station_uuid or station.stream_url
    return hashlib.sha256(value.encode("utf-8")).hexdigest() if value else ""


def _node_key(node: BrowseNode) -> str:
    """A node's view key; "" for a node with no station, which no view can hold."""
    return station_view_key(node.station) if node.station is not None else ""


def arrangeable_station_children(children: list[BrowseNode]) -> bool:
    """Only loaded leaf-only buckets can be safely rebuilt without losing subtrees."""
    if not children or any(not node.is_leaf or node.station is None for node in children):
        return False
    keys = [_node_key(node) for node in children]
    return all(keys) and len(set(keys)) == len(keys)


def arranged_station_children(children: list[BrowseNode], view: NamedView) -> list[BrowseNode]:
    if not arrangeable_station_children(children):
        return children
    result = project_items(children, view, _node_key)
    return [replace(node, label=view.label(_node_key(node), node.label)) for node in result]
