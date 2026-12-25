"""Running the Site: Users, Application Passwords and Sign Out This Site."""

from __future__ import annotations

from quill.core.wordpress import sites as st

API = "/wp-json/wp/v2"

ADMIN = {
    "id": 1,
    "name": "Jeff",
    "roles": ["administrator"],
    "capabilities": {
        "list_users": True,
        "create_users": True,
        "edit_users": True,
        "delete_users": True,
        "promote_users": True,
    },
}
EDITOR = {"id": 3, "name": "Eve", "roles": ["editor"], "capabilities": {"list_users": True}}
AUTHOR = {"id": 9, "name": "Ann", "roles": ["author"], "capabilities": {"edit_posts": True}}

USERS = [
    {
        "id": 1,
        "name": "Jeff",
        "username": "jeff",
        "email": "jeff@radio.example",
        "roles": ["administrator"],
    },
    {"id": 9, "name": "Ann", "username": "ann", "email": "ann@radio.example", "roles": ["author"]},
]


def _site(wp_site, account=ADMIN):
    wp_site.on("GET", f"{API}/users/me", account)
    wp_site.on("GET", f"{API}/users", USERS)


def test_users_list_and_role_aware_buttons(wp, wp_site, wp_dialogs):
    _site(wp_site)
    wp.cmd_users()
    assert wp_dialogs.window["rows"] == [
        "Jeff, jeff, Administrator, jeff@radio.example, you",
        "Ann, ann, Author, ann@radio.example",
    ]
    labels = [a.label for a in wp_dialogs.window["actions"]]
    assert labels == [
        "&Add User...",
        "&Edit...",
        "Change &Role...",
        "De&lete...",
        "Application &Passwords...",
        "&My Profile...",
    ]


def test_an_editor_sees_users_but_no_buttons_it_would_be_refused(wp, wp_site, wp_dialogs):
    _site(wp_site, account=EDITOR)
    wp.cmd_users()
    labels = [a.label for a in wp_dialogs.window["actions"]]
    assert labels == ["&My Profile..."]


def test_an_author_is_told_and_offered_their_profile(wp, wp_site, wp_dialogs):
    _site(wp_site, account=AUTHOR)
    wp_site.on("POST", f"{API}/users/me", {"id": 9, "name": "Ann B"})
    wp_dialogs.answer("ask_text", "Ann B", "", "")
    wp.cmd_users()
    assert wp.host.announced[0].startswith(
        "Your account on Community Radio is an Author, which cannot manage users."
    )
    assert wp_site.body(wp_site.sent("POST", f"{API}/users/me")[0]) == {"name": "Ann B"}
    assert wp.host.announced[-1] == "Your profile on Community Radio is saved."


def test_my_profile_cancel_or_no_change_sends_nothing(wp, wp_site, wp_dialogs):
    _site(wp_site)
    wp.cmd_users()
    wp_dialogs.press("My Profile...", None)
    wp_dialogs.answer("ask_text", "Jeff", "", "")
    wp_dialogs.press("My Profile...", None)
    assert wp_site.sent("POST", f"{API}/users/me") == []


def test_add_user_never_shows_the_password(wp, wp_site, wp_dialogs):
    _site(wp_site)
    wp_site.on(
        "POST",
        f"{API}/users",
        {"id": 12, "name": "Bo", "username": "bo", "email": "bo@x.example", "roles": ["editor"]},
    )
    wp.cmd_users()
    wp_dialogs.answer("ask_text", "bo", "bo@x.example", "Bo").answer("ask_choice", 3)
    wp_dialogs.press("Add User...", None)  # cancelled at the confirmation
    assert wp_site.sent("POST", f"{API}/users") == []
    wp_dialogs.answer("ask_text", "bo", "bo@x.example", "Bo").answer("ask_choice", 3)
    wp_dialogs.answer("confirm", True)
    wp_dialogs.press("Add User...", None)
    body = wp_site.body(wp_site.sent("POST", f"{API}/users")[0])
    assert body["username"] == "bo" and body["roles"] == ["editor"]
    assert len(body["password"]) == 24
    assert body["password"] not in wp.host.said
    assert wp.host.announced[-1].startswith("Bo added to Community Radio as Editor.")


def test_edit_and_change_role(wp, wp_site, wp_dialogs):
    _site(wp_site)
    wp_site.on("POST", f"{API}/users/9", USERS[1])
    wp_site.on("GET", f"{API}/users/9", USERS[1])  # read again before a role changes (A03)
    wp.cmd_users()
    wp_dialogs.answer("ask_text", "Ann Lee", "ann@radio.example")
    wp_dialogs.press("Edit...", 1)
    rows = wp_dialogs.window["rows"]
    assert wp_site.body(wp_site.sent("POST", f"{API}/users/9")[0]) == {"name": "Ann Lee"}
    assert rows[1].startswith("Ann Lee")
    wp_dialogs.answer("ask_choice", 3).answer("confirm", True)
    wp_dialogs.press("Change Role...", 1)
    assert wp_site.body(wp_site.sent("POST", f"{API}/users/9")[1]) == {"roles": ["editor"]}
    assert wp.host.announced[-1] == "Ann Lee is now Editor on Community Radio."
    assert wp_dialogs.press("Change Role...", 0) is None
    assert "your own role" in wp.host.announced[-1]


def test_delete_asks_who_gets_the_posts_and_refuses_yourself(wp, wp_site, wp_dialogs):
    _site(wp_site)
    wp_site.on("GET", f"{API}/posts", [{"id": 1}, {"id": 2}])
    wp_site.on("DELETE", f"{API}/users/9", {"deleted": True})
    wp.cmd_users()
    assert wp_dialogs.press("Delete...", 0) is None
    assert "your own account" in wp.host.announced[-1]
    wp_dialogs.answer("ask_choice", 0).answer("confirm", True)
    wp_dialogs.press("Delete...", 1)
    assert "Their 2 posts move to Jeff" in wp_dialogs.asked("confirm")[-1]["message"]
    request = wp_site.sent("DELETE", f"{API}/users/9")[0]
    assert "reassign=1" in request.full_url and "force=true" in request.full_url
    assert wp.host.announced[-1] == "Ann deleted; their posts are now Jeff's."


def test_users_passwords_button_lists_that_persons_passwords(wp, wp_site, wp_dialogs):
    _site(wp_site)
    wp_site.on("GET", f"{API}/users/me/application-passwords/introspect", {"uuid": "mine"})
    wp_site.on(
        "GET",
        f"{API}/users/9/application-passwords",
        [{"uuid": "u9", "name": "Phone", "created": "2026-01-01T10:00:00", "last_used": None}],
    )
    wp.cmd_users()
    wp_dialogs.press("Application Passwords...", 1)
    assert wp_dialogs.window["rows"] == ["Ann: Phone, made 1 January 2026, 10:00 AM, never used"]


# --------------------------------------------------------------------------- #
# Application Passwords


def _passwords(wp_site, account=ADMIN):
    wp_site.on("GET", f"{API}/users/me", account)
    wp_site.on("GET", f"{API}/users", USERS)
    wp_site.on("GET", f"{API}/users/me/application-passwords/introspect", {"uuid": "q1"})
    wp_site.on(
        "GET",
        f"{API}/users/me/application-passwords",
        [
            {
                "uuid": "q1",
                "name": "QUILL",
                "created": "2026-11-01T10:00:00",
                "last_used": "2026-11-04T09:00:00",
            },
            {"uuid": "o1", "name": "Old laptop", "created": "2025-01-01T10:00:00"},
        ],
    )
    wp_site.on("GET", f"{API}/users/9/application-passwords", [])


def test_app_passwords_mark_this_computers_and_revoke_others(wp, wp_site, wp_dialogs):
    _passwords(wp_site)
    wp_site.on("DELETE", f"{API}/users/me/application-passwords/o1", {"deleted": True})
    wp.cmd_app_passwords()
    rows = wp_dialogs.window["rows"]
    assert rows[0].startswith("Jeff: QUILL, this computer's QUILL")
    assert wp_dialogs.press("Revoke...", 0) is None
    assert "Sign Out This Site" in wp.host.announced[-1]
    wp_dialogs.press("Revoke...", 1)  # cancelled
    assert wp_site.sent("DELETE", f"{API}/users/me/application-passwords/o1") == []
    wp_dialogs.answer("confirm", True)
    assert wp_dialogs.press("Revoke...", 1) is None  # the list waits for the site
    assert len(wp_dialogs.window["rows"]) == 1
    assert wp.host.announced[-1] == "Old laptop revoked on Community Radio."


def test_an_author_sees_only_their_own_passwords(wp, wp_site, wp_dialogs):
    _passwords(wp_site, account=AUTHOR)
    wp.cmd_app_passwords()
    assert len(wp_dialogs.window["rows"]) == 2
    assert wp_site.sent("GET", f"{API}/users") == []


# --------------------------------------------------------------------------- #
# Sign Out This Site


def test_sign_out_revokes_forgets_and_removes(wp, wp_site, wp_dialogs, monkeypatch):
    forgot = []
    monkeypatch.setattr(st, "forget_secret", forgot.append)
    wp_site.on("GET", f"{API}/users/me/application-passwords/introspect", {"uuid": "q1"})
    wp_site.on("DELETE", f"{API}/users/me/application-passwords/q1", {"deleted": True})
    wp_dialogs.answer("ask_choice", 0)
    wp_dialogs.answer("confirm", True)
    wp.cmd_sign_out()
    assert len(wp_site.sent("DELETE", f"{API}/users/me/application-passwords/q1")) == 1
    assert forgot == ["radio"]
    assert wp.sites().sites == []
    assert wp.host.announced[-1] == (
        "Signed out of Community Radio: the password is revoked on the site and forgotten here, "
        "and the site is removed from QUILL."
    )


def test_sign_out_can_keep_the_site_and_explains_an_unknown_password(
    wp, wp_site, wp_dialogs, monkeypatch
):
    forgot = []
    monkeypatch.setattr(st, "forget_secret", forgot.append)
    wp_dialogs.answer("ask_choice", 1)
    wp_dialogs.answer("confirm", True)
    wp.cmd_sign_out()  # no introspect route: an old WordPress
    assert forgot == ["radio"]
    assert wp.sites().get("radio") is not None
    assert "kept in your list" in wp.host.announced[-1]
    assert "did not say which password" in wp.host.announced[-1]


def test_sign_out_starts_on_keep_and_asks_before_anything_irreversible(
    wp, wp_site, wp_dialogs, monkeypatch
):
    """Enter, Enter must not sign out and forget a site (how.md review 7)."""
    forgot = []
    monkeypatch.setattr(st, "forget_secret", forgot.append)
    wp_dialogs.answer("ask_choice", lambda **kw: kw["initial"])  # Enter on what is selected
    wp.cmd_sign_out()  # ...and Enter on the confirmation, which is Cancel
    assert wp_dialogs.asked("ask_choice")[0]["initial"] == 1
    assert "Keep" in wp_dialogs.asked("ask_choice")[0]["rows"][1]
    assert "cannot be undone" in wp_dialogs.asked("confirm")[0]["message"]
    assert forgot == [] and wp_site.requests == []
    assert wp.sites().get("radio") is not None


def test_sign_out_cancelled_does_nothing(wp, wp_site, wp_dialogs, monkeypatch):
    forgot = []
    monkeypatch.setattr(st, "forget_secret", forgot.append)
    wp.cmd_sign_out()
    assert forgot == [] and wp_site.requests == []


# --------------------------------------------------------------------------- #
# The whole site's passwords, a batch of people at a time (#4702 C111)


def _crowd(wp_site, people: int, *, refuses: int = 0):
    """A site with *people* other accounts, each with one password; one may refuse."""
    import io
    from urllib.error import HTTPError

    others = [
        {"id": n, "name": f"Person {n}", "username": f"p{n}", "email": "", "roles": ["author"]}
        for n in range(10, 10 + people)
    ]
    everyone = [USERS[0], *others]

    def page(_request, query):
        at = int(query.get("page", ["1"])[0])
        size = int(query.get("per_page", ["100"])[0])
        return everyone[(at - 1) * size : at * size]

    _passwords(wp_site)
    wp_site.on("GET", f"{API}/users", page)
    for person in others:
        ident = person["id"]
        route = f"{API}/users/{ident}/application-passwords"
        if ident == refuses:
            wp_site.on(
                "GET",
                route,
                lambda request, _q: HTTPError(
                    request.full_url, 403, "no", {}, io.BytesIO(b'{"code":"rest_forbidden"}')
                ),
            )
        else:
            wp_site.on(
                "GET",
                route,
                [{"uuid": f"u{ident}", "name": "Phone", "created": "2026-01-01T10:00:00"}],
            )
    return others


def _password_reads(wp_site) -> int:
    return sum(
        1
        for r in wp_site.requests
        if r.full_url.endswith("/application-passwords") and "/users/me/" not in r.full_url
    )


def test_a_big_site_is_read_a_batch_of_people_at_a_time_and_says_so(wp, wp_site, wp_dialogs):
    _crowd(wp_site, 120)
    wp.cmd_app_passwords()
    rows = wp_dialogs.window["rows"]
    assert _password_reads(wp_site) == 50  # it was all 120 before the window opened
    assert rows[0] == (
        "Checked 50 of 120 other people; 70 not checked yet. Check More People reads the next 50."
    )
    assert len(rows) == 1 + 2 + 50
    # The note is not a password: Revoke on it explains itself and changes nothing.
    assert wp_dialogs.press("Revoke...", 0) is None
    assert wp.host.announced[-1] == "That line says who was not checked. Choose a password."
    assert wp_dialogs.press("Revoke...", 1) is None  # this computer's own, still row 1
    assert "Sign Out This Site" in wp.host.announced[-1]

    wp_dialogs.press("Check More People", None)
    assert _password_reads(wp_site) == 100
    assert wp.host.announced[-1].startswith("50 more passwords found. Checked 100 of 120")
    assert len(wp_dialogs.window["rows"]) == 1 + 2 + 100

    wp_dialogs.press("Check More People", None)
    assert wp.host.announced[-1] == (
        "20 more passwords found. Everyone on the site has been checked."
    )
    assert len(wp_dialogs.window["rows"]) == 2 + 120  # the note is gone with the gap
    wp_dialogs.press("Check More People", None)
    assert wp.host.announced[-1] == "Everyone on the site has been checked."
    assert _password_reads(wp_site) == 120


def test_one_person_the_site_refuses_is_named_and_the_rest_are_kept(wp, wp_site, wp_dialogs):
    _crowd(wp_site, 5, refuses=12)
    wp.cmd_app_passwords()
    rows = wp_dialogs.window["rows"]
    assert rows[0] == (
        "The site would not list the passwords of Person 12, so theirs are unknown, not none."
    )
    assert len(rows) == 1 + 2 + 4
    assert [a.label for a in wp_dialogs.window["actions"]] == ["&Revoke..."]


def test_a_small_site_has_no_note_and_no_more_button(wp, wp_site, wp_dialogs):
    _crowd(wp_site, 3)
    wp.cmd_app_passwords()
    assert len(wp_dialogs.window["rows"]) == 2 + 3
    assert [a.label for a in wp_dialogs.window["actions"]] == ["&Revoke..."]


def test_a_refused_user_change_leaves_the_row_as_the_site_has_it(wp, wp_site, wp_dialogs):
    """#4702 C110: edit, role, delete: nothing answers the write, so nothing changes here."""
    _site(wp_site)
    wp_site.on("GET", f"{API}/posts", [])
    wp.cmd_users()
    before = list(wp_dialogs.window["rows"])
    wp_dialogs.answer("ask_text", "Ann Lee", "ann@radio.example")
    assert wp_dialogs.press("Edit...", 1) is None
    assert wp_dialogs.window["rows"] == before
    wp_dialogs.answer("ask_choice", 3).answer("confirm", True)
    assert wp_dialogs.press("Change Role...", 1) is None
    assert wp_dialogs.window["rows"] == before
    assert "is now Editor" not in wp.host.said
    wp_dialogs.answer("ask_choice", 0).answer("confirm", True)
    wp_dialogs.press("Delete...", 1)
    assert wp_dialogs.window["rows"] == before
    assert "deleted" not in wp.host.said
    assert wp.host.announced[-1].endswith("The list still shows the site as it is.")


def test_a_refused_revoke_keeps_the_password_in_the_list(wp, wp_site, wp_dialogs):
    _passwords(wp_site)
    wp.cmd_app_passwords()
    before = list(wp_dialogs.window["rows"])
    wp_dialogs.answer("confirm", True)
    assert wp_dialogs.press("Revoke...", 1) is None
    assert wp_dialogs.window["rows"] == before and "revoked" not in wp.host.said
    assert wp.host.announced[-1].endswith("The list still shows the site as it is.")


# -- A03: a role change keeps the person's other roles and checks them first --------------

SHOP = {**USERS[1], "roles": ["author", "shop_manager"]}


def _two_roles(wp_site):
    wp_site.on("GET", f"{API}/users/me", ADMIN)
    wp_site.on("GET", f"{API}/users", [USERS[0], SHOP])
    wp_site.on("GET", f"{API}/users/9", SHOP)
    wp_site.on("POST", f"{API}/users/9", {**SHOP, "roles": ["editor", "shop_manager"]})


def test_changing_a_role_keeps_the_persons_other_roles_and_says_so(wp, wp_site, wp_dialogs):
    _two_roles(wp_site)
    wp.cmd_users()
    wp_dialogs.answer("ask_choice", 3).answer("confirm", True)
    wp_dialogs.press("Change Role...", 1)
    assert wp_dialogs.asked("confirm")[-1]["message"] == (
        "Make Ann Editor on Community Radio? Ann keeps shop_manager too."
    )
    assert wp_site.body(wp_site.sent("POST", f"{API}/users/9")[0]) == {
        "roles": ["editor", "shop_manager"]
    }
    assert wp.host.announced[-1] == (
        "Ann is now Editor on Community Radio. Ann keeps shop_manager too."
    )


def test_roles_somebody_else_changed_meanwhile_are_not_overwritten(wp, wp_site, wp_dialogs):
    _two_roles(wp_site)
    wp.cmd_users()
    before = list(wp_dialogs.window["rows"])
    wp_site.on("GET", f"{API}/users/9", {**SHOP, "roles": ["subscriber"]})
    wp_dialogs.answer("ask_choice", 3).answer("confirm", True)
    wp_dialogs.press("Change Role...", 1)
    assert wp_site.sent("POST", f"{API}/users/9") == []
    assert wp_dialogs.window["rows"] == before
    assert "has subscriber on the site now, so nothing was changed" in wp.host.announced[-1]
