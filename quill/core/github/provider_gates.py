"""The two checks every GitHub provider makes before it reaches GitHub (#4689 rows 3, 5, 7).

* :func:`require_sign_in` is for a **read** that needs an account (your
  notifications, your reactions, pending deployments): it asks only for a
  token, so Dry Run and Safe Mode, which stop writes, never stop a read.
* :func:`require_write` is for a **write**: a token, then the Dry Run and
  Safe Mode door (:func:`~quill.core.github.dry_run.stop_if_dry`), so every
  provider refuses the same way at the start of the write, not only the
  windows that check the account's Workbench level first.

:class:`GitHubProviderGatesMixin` gives a provider holding ``_token`` both as
methods. wx-free and strict-typed.
"""

from __future__ import annotations

from quill.core.github.dry_run import stop_if_dry
from quill.core.github.items_errors import GitHubItemsError

__all__ = ["GitHubProviderGatesMixin", "require_sign_in", "require_write"]


def require_sign_in(token: str | None, action: str) -> None:
    """Raise :class:`GitHubItemsError` when there is no signed-in account to *action* with."""
    if not token:
        raise GitHubItemsError(
            f"To {action} you need a signed-in GitHub account; the anonymous viewer is read-only."
        )


def require_write(token: str | None, action: str) -> None:
    """A signed-in account, and neither Dry Run nor Safe Mode, before *action* is sent."""
    require_sign_in(token, action)
    stop_if_dry(action)


class GitHubProviderGatesMixin:
    """``_require_sign_in`` for reads and ``_require_write_access`` for writes."""

    _token: str | None

    def _require_sign_in(self, action: str) -> None:
        require_sign_in(self._token, action)

    def _require_write_access(self, action: str) -> None:
        require_write(self._token, action)
