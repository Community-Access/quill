"""Release boundary for public-collection subscriptions in the shared library.

Legacy Radio/Cast builds share podcasts_library.json, but can silently discard
the collection-only provenance and then use ordinary network playback and
refresh. A newer format ledger cannot stop already-installed older readers.
Keep guarded subscription enrollment off until storage itself isolates those
addresses from every legacy reader/writer (including portable copies).
Following an OPML collection and restricted read-only preview remain safe.
"""

# Deliberately not a preference, environment flag, or inferred app version.
PUBLIC_COLLECTION_FOLLOW_ENABLED = False


def follow_enabled() -> bool:
    return PUBLIC_COLLECTION_FOLLOW_ENABLED


def may_enroll(show: object) -> bool:
    """Ordinary subscriptions remain independent of this release boundary."""
    return follow_enabled() or not (
        bool(getattr(show, "public_collection_only", False))
        or bool(getattr(show, "public_collection_source_url", ""))
    )


SHARED_LIBRARY_MESSAGE = (
    "This podcast library contains guarded collection records which cannot safely be written "
    "to the shared library. Keep the original copy; guarded storage is not enabled."
)


def contains_guarded_shared_records(value: object) -> bool:
    """Recognize restricted records even in detached payloads and raw backup JSON."""
    if not isinstance(value, dict):
        return False
    extras = value.get("extra_settings", {})
    groups = [value.get("shows", [])]
    if isinstance(extras, dict):
        groups.append(extras.get("browse_episode_records", []))
    return any(
        isinstance(row, dict)
        and (
            bool(row.get("public_collection_only")) or bool(row.get("public_collection_source_url"))
        )
        for group in groups
        if isinstance(group, list)
        for row in group
    )


def require_shared_payload(value: object) -> None:
    """Never write restricted addresses to storage visible to old Radio/Cast builds."""
    if not follow_enabled() and contains_guarded_shared_records(value):
        raise ValueError(SHARED_LIBRARY_MESSAGE)
