"""#4717 A03: changing a person's role never takes away a role QUILL does not show."""

from __future__ import annotations

from typing import Any

import pytest

from quill.core.wordpress import site_admin as sa


def test_roles_with_changes_the_first_role_and_keeps_the_rest() -> None:
    assert sa.roles_with(["author"], "editor") == ["editor"]
    assert sa.roles_with(["author", "shop_manager"], "editor") == ["editor", "shop_manager"]
    assert sa.roles_with(["author", "editor"], "editor") == ["editor"]  # never listed twice
    assert sa.roles_with([], "subscriber") == ["subscriber"]


class Api:
    def __init__(self, roles: list[str]) -> None:
        self.roles = roles
        self.posts: list[Any] = []

    def get(self, route: str, **_p: Any) -> Any:
        assert route == "wp/v2/users/9"
        return {"id": 9, "name": "Ann", "roles": list(self.roles)}

    def post(self, route: str, body: Any = None, **_p: Any) -> Any:
        self.posts.append((route, body))
        return {"id": 9, "name": "Ann", "roles": body["roles"]}


def test_change_role_sends_every_role_the_person_keeps() -> None:
    api = Api(["author", "shop_manager"])
    user = sa.change_role(api, 9, ["author", "shop_manager"], "editor")  # type: ignore[arg-type]
    assert api.posts == [("wp/v2/users/9", {"roles": ["editor", "shop_manager"]})]
    assert user.roles == ("editor", "shop_manager")


def test_change_role_sends_nothing_when_the_roles_are_not_the_ones_shown() -> None:
    api = Api(["subscriber"])
    with pytest.raises(sa.RolesChanged) as caught:
        sa.change_role(api, 9, ["author"], "editor")  # type: ignore[arg-type]
    assert api.posts == []
    assert "had author in the list, but has subscriber on the site now" in caught.value.plain
