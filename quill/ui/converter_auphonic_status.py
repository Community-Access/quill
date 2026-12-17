"""The sentence the Auphonic dialog shows after an account check."""

from __future__ import annotations

__all__ = ["account_status"]


def account_status(user: str, credits: float, count: int, missing_preset: str = "") -> str:
    """Account, credit and preset count; names a remembered preset that has gone."""
    status = (
        f"Auphonic account {user}: {credits:g} credit hours left, "
        f"{count} saved preset{'s' if count != 1 else ''} loaded."
    )
    if missing_preset:
        status += (
            f" The saved preset {missing_preset} was not found; "
            "your account's default preset is selected."
        )
    return status
