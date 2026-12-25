"""Every person's application passwords, read a batch of people at a time (#4702 C111).

WordPress lists application passwords one person at a time
(``wp/v2/users/{id}/application-passwords``), so an administrator's view of
the whole site is one request for each account. Read in one go, a site with
six hundred members was six hundred requests with nothing to stop them, and
one refusal among them lost the whole list.

Here the people are read :data:`BATCH` at a time. The list opens after the
first batch and says how many people it covers; the rest are read only when
asked for, so stopping is not asking. A person the site will not answer for
is named, never dropped, and the passwords already read stay.

Wx-free; :func:`read_more` runs off the UI thread.
"""

from __future__ import annotations

from dataclasses import dataclass, field

from quill.core.counted import plural
from quill.core.wordpress.api import WordPressApi, WordPressApiError
from quill.core.wordpress.site_admin import AppPassword, User, list_app_passwords

__all__ = ["BATCH", "PasswordInventory", "read_more"]

BATCH = 50
"""People asked about in one read: fifty requests, a few seconds on most sites."""


@dataclass
class PasswordInventory:
    """What has been read so far, and what has not."""

    found: list[AppPassword] = field(default_factory=list)
    #: The other people with accounts, in the order they are read.
    people: list[User] = field(default_factory=list)
    #: How many of :attr:`people` have been asked about.
    checked: int = 0
    #: The people whose passwords the site would not list.
    unread: list[str] = field(default_factory=list)
    #: Why the list of people itself could not be read ("" when it was).
    people_unread: str = ""

    @property
    def remaining(self) -> int:
        return max(0, len(self.people) - self.checked)

    @property
    def partial(self) -> bool:
        return bool(self.remaining or self.unread or self.people_unread)

    def summary(self) -> str:
        """What this list does not cover, in a sentence or two ("" when it covers everyone)."""
        said: list[str] = []
        if self.people_unread:
            said.append(
                "The list of people could not be read, so only your own passwords are here: "
                f"{self.people_unread}"
            )
        if self.remaining:
            others = plural(len(self.people), "other person", "other people")
            said.append(
                f"Checked {self.checked} of {others}; "
                f"{self.remaining} not checked yet. Check More People reads the next "
                f"{min(BATCH, self.remaining)}."
            )
        if self.unread:
            said.append(
                f"The site would not list the passwords of {', '.join(self.unread)}, "
                "so theirs are unknown, not none."
            )
        return " ".join(said)


def read_more(
    api: WordPressApi, inventory: PasswordInventory, *, batch: int = BATCH
) -> list[AppPassword]:
    """Read the next *batch* of people into *inventory*; the passwords this read found.

    One person's refusal is recorded against that person and the read goes on.
    """
    new: list[AppPassword] = []
    for user in inventory.people[inventory.checked : inventory.checked + max(1, batch)]:
        try:
            new.extend(list_app_passwords(api, str(user.id), user.name))
        except WordPressApiError:
            inventory.unread.append(user.name or f"person {user.id}")
        inventory.checked += 1
    inventory.found.extend(new)
    return new
