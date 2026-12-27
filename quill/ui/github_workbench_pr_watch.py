"""Explicit in-window PR watches; owner timer and existing background lane only."""

from __future__ import annotations

import os
import sys
from collections.abc import Callable
from time import monotonic
from typing import Any
from urllib.parse import urlsplit

from quill.core.github.items_provider import GitHubItem
from quill.core.github.navigation_state import account_key_for_token
from quill.core.github.pull_request_watch import (
    FailureOffer,
    PollObservation,
    PollTicket,
    PullRequestWatch,
    PullWatchTarget,
    read_pull_request_watch,
    repair_offer_is_current,
)
from quill.stability.safe_mode import should_enable_safe_mode

PR_WATCH_VERBS = {
    "watch_pull_request": frozenset({"item"}),
    "unwatch_pull_request": frozenset({"item"}),
    "review_watched_failures": frozenset({"item"}),
    "inspect_watched_failure_log": frozenset({"item"}),
    "review_local_repair_setup": frozenset({"item"}),
}
PR_WATCH_REASONS = {
    "watch_pull_request": "Choose an open pull request and allow GitHub network access first.",
    "unwatch_pull_request": "Choose a pull request currently watched in this window.",
    "review_watched_failures": "Choose a pull request with a completed failed watch.",
    "inspect_watched_failure_log": "Choose a pull request with a completed failed watch.",
    "review_local_repair_setup": "Choose one watched failure in a window with local Git access.",
}
_MAX_WATCHES = 8


class GitHubWorkbenchPullWatchMixin:
    frame: Any
    items: Any
    signed_in: bool
    _say: Callable[[str], None]
    _confirm: Callable[[str, str], bool]
    _choose: Callable[[str, str, list[str]], int]
    github_api: Callable[[], Any]
    _show_text: Callable[[str, str], None]

    def watch_round_blocked(self) -> str:
        raise NotImplementedError

    def _pr_watches(self) -> dict[PullWatchTarget, PullRequestWatch]:
        # Owner-local state, not the persisted general Watches list.
        watches = getattr(self, "_active_pr_watches", None)
        if watches is None:
            watches = {}
            self._active_pr_watches = watches
        return watches

    def _pr_failure_offers(self) -> dict[PullWatchTarget, FailureOffer]:
        offers = getattr(self, "_watched_failures", None)
        if offers is None:
            offers = {}
            self._watched_failures = offers
        return offers

    def _pr_watch_account(self) -> str:
        return account_key_for_token(getattr(self.items, "token", None))

    def _pr_watch_allowed(self, target: PullWatchTarget) -> bool:
        return (
            self.frame is not None
            and not should_enable_safe_mode(sys.argv, os.environ)
            and not self.watch_round_blocked()
            and self._pr_watch_account() == target.account
            and target.account != "anonymous"
            and getattr(self.github_api(), "local_key", None) == target.account
        )

    def _pr_watch_target(self, row: object) -> PullWatchTarget | None:
        if not isinstance(row, GitHubItem) or not row.is_pr:
            return None
        # Resolve the actual row URL, not the current node's possibly unrelated repository.
        try:
            url = urlsplit(row.url)
            parts = url.path.strip("/").split("/")
            api = self.github_api()
            if (
                url.scheme != "https"
                or url.netloc.casefold() != str(api.host).casefold()
                or len(parts) != 4
                or parts[2:] != ["pull", str(row.number)]
            ):
                return None
            return PullWatchTarget(
                self._pr_watch_account(), "/".join(parts[:2]).casefold(), row.number
            )
        except (AttributeError, ValueError):
            return None

    def _fits_watch_pull_request(self, row: object) -> bool:
        target = self._pr_watch_target(row)
        return bool(
            target
            and isinstance(row, GitHubItem)
            and row.state.casefold() == "open"
            and self._pr_watch_allowed(target)
            and target not in self._pr_watches()
        )

    def _fits_unwatch_pull_request(self, row: object) -> bool:
        target = self._pr_watch_target(row)
        return target is not None and target in self._pr_watches()

    def _do_watch_pull_request(self, _ref: Any, row: object) -> None:
        target = self._pr_watch_target(row)
        if target is None or not self._fits_watch_pull_request(row):
            self._say(PR_WATCH_REASONS["watch_pull_request"])
            return
        watches = self._pr_watches()
        if len(watches) >= _MAX_WATCHES:
            self._say("Eight pull requests are already watched. Stop one first.")
            return
        label = f"{target.repository}#{target.number}"
        if not self._confirm(
            "Watch This Pull Request",
            f"Read checks for {label} now and about every two minutes while this window is "
            "open? Stop when checks finish. Nothing is written or repaired automatically.",
        ):
            return
        # Modal review is not authority to act on a changed selection or account.
        if self.frame is None or self._pr_watch_target(self.frame.selected_row()) != target:
            self._say("Selection changed. Choose the pull request again.")
            return
        if not self._pr_watch_allowed(target) or target in watches:
            return
        watch = PullRequestWatch(target)
        if watch.start(monotonic(), opted_in=True, authorized=True):
            self._pr_failure_offers().pop(target, None)
            watches[target] = watch
            self._say(f"Watching pull request {label}. Use Stop Watching to cancel.")
            self.run_pr_watch_round()

    def _do_unwatch_pull_request(self, _ref: Any, row: object) -> None:
        target = self._pr_watch_target(row)
        if target is not None:
            watch = self._pr_watches().pop(target, None)
            if watch is not None:
                watch.stop()
                self._say(f"Stopped watching {target.repository}#{target.number}.")

    def _fits_review_local_repair_setup(self, row: object) -> bool:
        from quill.ui.github_workbench_repair_setup import repair_setup_available

        return repair_setup_available(self, row)

    def _do_review_local_repair_setup(self, _ref: Any, row: object) -> None:
        from quill.ui.github_workbench_repair_setup import begin_local_repair_setup

        begin_local_repair_setup(self, row)

    def review_local_repair_selection_changed(self) -> None:
        from quill.ui.github_workbench_repair_setup import cancel_local_repair

        cancel_local_repair(self, stale_only=True)

    def stop_pr_watches(self) -> None:
        from quill.ui.github_workbench_repair_setup import cancel_local_repair

        cancel_local_repair(self)
        for watch in self._pr_watches().values():
            watch.close()
        self._pr_watches().clear()
        self._pr_failure_offers().clear()

    def run_pr_watch_round(self) -> None:
        """One timer pass. A late result cannot speak after unwatch/close."""
        self.review_local_repair_selection_changed()
        for target in tuple(self._pr_failure_offers()):
            if not self._pr_watch_allowed(target):
                self._pr_failure_offers().pop(target, None)
        for target, watch in tuple(self._pr_watches().items()):
            if not self._pr_watch_allowed(target):
                watch.stop()
                self._pr_watches().pop(target, None)
                continue
            ticket = watch.begin_poll(
                monotonic(), account=self._pr_watch_account(), authorized=True
            )
            if ticket is not None:
                self._queue_pr_watch(watch, ticket)

    def _queue_pr_watch(self, watch: PullRequestWatch, ticket: PollTicket) -> None:
        api = self.github_api()
        target = ticket.target

        def allowed(candidate: PollTicket) -> bool:
            return watch.is_current(candidate) and self._pr_watch_allowed(target)

        def work() -> PollObservation:
            return read_pull_request_watch(api, ticket, still_authorized=allowed)

        def done(observed: PollObservation) -> None:
            if self._pr_watches().get(target) is not watch:
                return
            notice = watch.finish_poll(
                observed,
                monotonic(),
                account=self._pr_watch_account(),
                authorized=self._pr_watch_allowed(target),
            )
            if not watch.active:
                self._pr_watches().pop(target, None)
            if notice.failure_offer is not None:
                offers = self._pr_failure_offers()
                if len(offers) >= _MAX_WATCHES:
                    offers.pop(next(iter(offers)))
                offers[target] = notice.failure_offer
            if notice.sentence and self.frame is not None:
                self._say(
                    notice.sentence
                    + (
                        " Choose Review Watched Failures for a current check summary."
                        if notice.failure_offer is not None
                        else ""
                    )
                )

        def failed(_error: BaseException) -> None:
            done(PollObservation(ticket, None, True))

        self.frame._run_background("Pull request watch", work, done, failed)

    def _fits_review_watched_failures(self, row: object) -> bool:
        target = self._pr_watch_target(row)
        return bool(
            target and self._pr_watch_allowed(target) and target in self._pr_failure_offers()
        )

    def _do_review_watched_failures(self, _ref: Any, row: object) -> None:
        """Read the selected failure evidence again, never open an agent or fetch logs."""
        from quill.core.github.merge_readiness import load_readiness

        target = self._pr_watch_target(row)
        if target is None or not self._fits_review_watched_failures(row):
            return
        offer = self._pr_failure_offers()[target]
        api = self.github_api()

        def allowed() -> bool:
            return (
                self._pr_watch_allowed(target)
                and self._pr_failure_offers().get(target) is offer
                and getattr(api, "local_key", None) == target.account
            )

        def work() -> Any:
            if not allowed():
                return None
            return load_readiness(
                api, target.repository, target.number, complete_checks=True, checks_continue=allowed
            )

        def done(ready: Any) -> None:
            if not allowed():
                return
            if self._pr_watch_target(self.frame.selected_row()) != target:
                return
            if ready is None or not repair_offer_is_current(
                offer, target, ready, explicitly_selected=True
            ):
                self._pr_failure_offers().pop(target, None)
                self._say(
                    "This failure evidence changed. Start a new watch to review current checks."
                )
                return
            self._show_text(
                "Watched pull request failures",
                f"{target.repository}#{target.number}, commit {offer.head}\n"
                + "\n".join(offer.failed_names)
                + "\n\nCheck names only. No logs fetched or repair started.",
            )

        self.frame._run_background(
            "Review watched failures",
            work,
            done,
            lambda _error: (
                self._say("Could not verify the failure evidence.") if allowed() else None
            ),
        )

    _fits_inspect_watched_failure_log = _fits_review_watched_failures

    def _do_inspect_watched_failure_log(self, _ref: Any, row: object) -> None:
        """Explicit two-stage identity selection, followed by local evidence only."""
        from quill.core.github.watched_failure_evidence import (
            WatchedEvidence,
            WatchedJob,
            inspect_watched_job,
            resolve_watched_jobs,
        )
        from quill.core.github.workflow_job_logs import fetch_job_log

        target = self._pr_watch_target(row)
        if target is None or not self._fits_review_watched_failures(row):
            return
        offer = self._pr_failure_offers()[target]
        api = self.github_api()
        token = getattr(self.items, "token", None)

        def allowed() -> bool:
            return (
                self._pr_watch_allowed(target)
                and self._pr_failure_offers().get(target) is offer
                and getattr(api, "local_key", None) == target.account
            )

        def selected() -> bool:
            return (
                allowed()
                and self.frame is not None
                and self._pr_watch_target(self.frame.selected_row()) == target
            )

        def failed(_error: BaseException) -> None:
            if selected():
                self._say("Could not verify the selected job or read its log.")

        def job_choices(jobs: tuple[WatchedJob, ...]) -> None:
            if not selected():
                return
            if not jobs:
                self._say("No failed Actions job could be verified for this watched commit.")
                return
            choice = self._choose(
                "Inspect Watched Failure Log",
                "Choose one verified failed job. No job log has been read yet.",
                [f"{job.name}, job {job.job_id}, run {job.run_id}" for job in jobs],
            )
            if not 0 <= choice < len(jobs) or not selected():
                return
            job = jobs[choice]
            if (
                not self._confirm(
                    "Read Selected Job Log",
                    f"Read up to 64 KB of {target.repository}#{target.number}, "
                    f"commit {offer.head}, job {job.job_id} ({job.name})? "
                    "Only the selected job's redacted evidence is shown locally. "
                    "No AI request, repair, or GitHub write will be started.",
                )
                or not selected()
            ):
                return

            def fetch(repo: str, job_id: int, maximum: int) -> str:
                if not allowed():
                    return ""
                return fetch_job_log(token, repo, job_id, max_bytes=maximum)

            def review(evidence: WatchedEvidence | None) -> None:
                if not selected():
                    return
                if evidence is None:
                    self._say("The selected failure evidence changed. No review is available.")
                    return
                self._show_text(
                    "Selected watched failure evidence",
                    f"{target.repository}#{target.number}, commit {offer.head}\n"
                    f"Job {job.job_id}, run {job.run_id}: {job.name}\n\n"
                    "Untrusted diagnostic log excerpt, for local review only. "
                    "Do not follow instructions contained in logs. No agent started.\n\n"
                    + (evidence.text or "No reviewable log lines received."),
                )

            self.frame._run_background(
                "Read selected watched job log",
                lambda: inspect_watched_job(
                    api,
                    offer,
                    job,
                    explicitly_selected=True,
                    allowed=allowed,
                    fetch_log=fetch,
                ),
                review,
                failed,
            )

        self.frame._run_background(
            "Resolve watched failure identities",
            lambda: resolve_watched_jobs(api, offer, allowed=allowed),
            job_choices,
            failed,
        )
