"""The scope-matrix cells of slice H: Pages and your personal lists (BN).

Kept apart from :mod:`quill.core.github.across_scope_matrix` so that module stays under
its size budget; it turns each ``(verb, reason)`` here into a supported
:class:`~quill.core.github.across_scope_matrix.Support`. wx-free.
"""

from __future__ import annotations

__all__ = ["cells_h"]

_SAME = "Each value, with the repositories that have it."


def cells_h() -> dict[str, dict[str, tuple[str, str]]]:
    """Kind -> operation -> (the Workbench verb, the reason in words)."""
    return {
        "personal_lists": {
            "list": (
                "across_variants",
                "Your Lists by Name: for each repository in the set, whether you starred it "
                "and how you watch it. Saved replies belong to no repository, and favorites "
                "live on this computer; Repositories > Favorites, Saved Searches and Watches "
                "list everything you have.",
            ),
            "variants": ("across_variants", "Each state, with the repositories that have it."),
            "make_same": (
                "across_make_same",
                "Star or unstar every repository, or give them all one watch level, after the "
                "preview; a star is public, and Releases only cannot be set through GitHub's "
                "API.",
            ),
        },
        "pages": {
            "list": (
                "across_variants",
                "Pages by Name: each Pages setting (Build, Branch and folder, Custom domain, "
                "Enforce HTTPS, Status) and how many sites have each value.",
            ),
            "variants": ("across_variants", _SAME),
            "missing_from": ("across_variants", "The repositories with no Pages site."),
            "make_same": (
                "across_make_same",
                "Build, branch and folder, or HTTPS take the winner's in each site, with admin "
                "access; a custom domain belongs to one site, and Status is only read.",
            ),
            "copy_missing": (
                "across_add_missing",
                "Pages turned on in the repositories you choose, built the way most of the "
                "set's sites are; a repository without that branch is refused, and says so.",
            ),
        },
    }
