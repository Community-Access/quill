"""The account a GitHub write is made as (#4691 row 4).

Two questions every repository-lifecycle command in
:mod:`quill.ui.main_frame_github_admin` has to answer, kept here so the answers
are the same for all of them:

* **Is anyone signed in, and if not, what happens to the command?** A missing
  token offers Sign In with GitHub. That sign-in is checked and saved *after*
  its window closes, so reading the token store straight away finds nothing:
  the command used to stop there without a word, having just walked the person
  through signing in for it. Now the command is run again, from the start, once
  the account is in place -- as that account.
* **Is it still the same account when the write is finally made?** A command
  asks its questions and looks things up first, and the person can sign out or
  switch account in between. The write is made only as the account the command
  started with; otherwise nothing runs and the status says why.

No wx here: the frame's own helpers ask and speak.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

NOT_SIGNED_IN = "You are not signed in to GitHub, so nothing was done."
CHECKING_THEN_CONTINUE = "Checking your GitHub sign-in. This continues when the account is added."
CHECKING_CHOOSE_AGAIN = (
    "Checking your GitHub sign-in. Choose the command again when QUILL says the account was added."
)
ACCOUNT_CHANGED = (
    "The GitHub account changed while this was open, so nothing was done. Choose the command again."
)


def signed_in_token(
    frame: Any,
    load_token: Callable[[], str | None],
    resume: Callable[[], None] | None,
) -> str | None:
    """The current account's token, or None with the reason already said.

    *resume* is the command that asked. When the person signs in here, None is
    returned now and *resume* is called once the new account is verified and
    saved.
    """
    token = load_token()
    if token:
        return token
    if not frame._gh_admin_confirm(
        "This action needs a signed-in GitHub account. Sign in now?", "GitHub Sign In"
    ):
        frame._set_status(NOT_SIGNED_IN)
        return None
    waiting = {"on": False}

    def signed_in() -> None:
        # Only a sign-in this command is still waiting on resumes it: one that
        # finished at once has already been answered with the token below.
        if waiting["on"] and resume is not None:
            waiting["on"] = False
            resume()

    started = frame._github_sign_in(then=signed_in)
    token = load_token()
    if token:
        return token
    if not started:
        frame._set_status(NOT_SIGNED_IN)
    elif resume is None:
        frame._set_status(CHECKING_CHOOSE_AGAIN)
    else:
        waiting["on"] = True
        frame._set_status(CHECKING_THEN_CONTINUE)
    return None


def still_the_same_account(
    frame: Any, load_token: Callable[[], str | None], token: str | None
) -> bool:
    """Whether a write started as *token* may still be made; says why when not."""
    if token is None or load_token() == token:
        return True
    frame._set_status(ACCOUNT_CHANGED)
    return False
