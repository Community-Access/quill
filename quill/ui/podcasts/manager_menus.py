"""Quick-Action-ordered context menus for the Podcast Manager (1.1.0).

Before this, an episode's right-click menu was a run of ``menu.Append`` calls
in ``manager_dialog.py`` and another run in ``manager_phase4.py``, and the
order was whatever the source order happened to be. Quick Actions makes that
order the listener's, which means the menu can no longer be a sequence of
statements -- it has to be a *table* the order can be applied to.

So this module holds one specification per action: how it is labelled right
now (several are state-dependent -- Mark as Played flips to Mark as Unplayed),
whether it is available right now, and what it does. Building a menu is then
walking the listener's order through that table, and the same table answers
the other two halves of Quick Actions: what Enter does (the first entry) and
what Ctrl+1..Ctrl+9 do (the first nine).

Extracting it also does what GATE-11 asks for rather than what it merely
permits: both dialogs get smaller, and the menus gain a place to grow that is
not a 1,200-line file.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

from quill.core import dimmed_reason
from quill.core.podcasts.inbox import in_inbox
from quill.core.podcasts.models import PodcastEpisode, PodcastShow
from quill.core.podcasts.quick_actions import DIRECT_KEY_COUNT
from quill.ui.podcasts import (
    feature_rows,
    hide_episode,
    show_run_host,
    single_setting_actions,
    start_over,
)


@dataclass(slots=True)
class ResolvedAction:
    """One action, resolved against the thing it would act on right now.

    ``reason`` is why it is dimmed, when it is -- one lower-case clause from
    :mod:`quill.core.dimmed_reason`, which the menu's help string and the
    Quick Action direct keys both spend. A dimmed action with no reason fails
    ``tests/unit/ui/test_dimmed_action_reasons.py``: "not available" is not
    an answer.
    """

    id: str
    label: str
    enabled: bool
    run: Callable[[], None]
    reason: str = ""

    def unavailable_sentence(self) -> str:
        """What to say when this action is asked for and cannot run."""
        return dimmed_reason.explain(self.label, self.reason)


def _inbox_menu_label(dialog: object, show: object) -> str:
    """What the per-show Inbox item says, under either Inbox mode."""
    library = getattr(dialog, "_library", None)
    mode = str(getattr(getattr(library, "settings", None), "inbox_mode", "include") or "include")
    if mode.lower() == "exclude":
        return (
            "Put Back in the &Inbox"
            if show.route_to_inbox
            else "Keep This Podcast Out of the &Inbox"
        )
    return "Stop Routing to &Inbox" if show.route_to_inbox else "Route New Episodes to &Inbox"


def _in_inbox(dialog: object, show: PodcastShow) -> bool:
    """Whether this podcast's episodes are in the Inbox, under either Inbox mode."""
    library = getattr(dialog, "_library", None)
    return bool(show.route_to_inbox) if library is None else in_inbox(library, show)


def _show_has_filter(dialog: object, show: object) -> bool:
    """Whether this podcast has an Episode Filter that decides anything."""
    from quill.core.podcasts.episode_filter_maintenance import is_active

    library = getattr(dialog, "_library", None)
    return library is not None and is_active(library, show)


def _filter_exempt_label(dialog: object, show: object, episode: object) -> str:
    """What the per-episode Episode Filter item says, either way round.

    Both directions named rather than one label that toggles silently: "Always
    Keep This Episode" and "Apply the Filter to This Episode" are different
    instructions, and a menu that said the wrong one would be worse than no
    item at all.
    """
    from quill.core.podcasts.episode_filter_maintenance import is_exempt

    library = getattr(dialog, "_library", None)
    exempt = library is not None and is_exempt(library, show, episode)
    return (
        "Apply the Episode Filter to This &Episode"
        if exempt
        else "Always K&eep This Episode (Ignore the Filter)"
    )


def episode_actions(
    dialog: object, show: PodcastShow, episode: PodcastEpisode
) -> dict[str, ResolvedAction]:
    """Every episode action, keyed by id, resolved for this episode."""
    queue_ops = _queue_ops()
    downloaded = bool(episode.downloaded_path)
    queued_item = dialog._download_queue.get(dialog._download_item_id(episode))
    in_flight = queued_item is not None and queued_item.status in (
        "queued",
        "downloading",
        "paused",
    )

    def action(
        action_id: str,
        label: str,
        run: Callable[[], None],
        *,
        enabled: bool = True,
        reason: str = "",
    ) -> tuple[str, ResolvedAction]:
        return action_id, ResolvedAction(action_id, label, enabled, run, reason)

    from quill.core.podcasts.chapter_sources import episode_has_possible_chapters
    from quill.ui.podcasts import transcript_actions
    from quill.ui.podcasts.public_collection_play import label as play_label
    from quill.ui.podcasts.public_collection_play import row_play

    actions = dict([
        action("play", play_label(show, episode), lambda: row_play(dialog, show, episode)),
        action(
            "play_next",
            "Play Ne&xt",
            lambda: dialog._queue_and_announce(
                lambda: queue_ops.play_next(dialog._library, show.id, episode.guid),
                f"{episode.title} will play next",
            ),
        ),
        action(
            "add_to_queue",
            "Add to &Queue",
            lambda: dialog._queue_and_announce(
                lambda: queue_ops.add_to_queue(dialog._library, show.id, episode.guid),
                f"Added {episode.title} to the Play Queue",
            ),
        ),
        action(
            "download",
            "&Download Episode",
            lambda: dialog._on_download(None),
            enabled=not downloaded and not in_flight,
            reason=(
                dimmed_reason.already_downloaded()
                if downloaded
                else dimmed_reason.download_in_flight()
            ),
        ),
        action(
            "toggle_played",
            "Mark as &Unplayed" if episode.played else "Mark as &Played",
            lambda: dialog._on_toggle_played(episode),
        ),
        action(
            "show_notes",
            "&View Show Notes...",
            lambda: dialog._on_view_show_notes(episode),
            enabled=bool(episode.description),
            reason=dimmed_reason.no_show_notes(),
        ),
        action(
            "episode_notes",
            "Episode &Notes...",
            lambda: dialog._on_episode_notes(show, episode),
        ),
        action(
            "chapters",
            "C&hapter List...",
            lambda: transcript_actions.open_chapters(dialog, show, episode),
            enabled=episode_has_possible_chapters(episode),
            reason=dimmed_reason.no_chapters(),
        ),
        action(
            "analyze_chapters",
            "Anal&yse Chapters...",
            lambda: dialog._on_analyze_chapters(show, episode),
            # Only for an episode whose bytes are here. Analysis reads the audio,
            # and offering it for something not downloaded would be a menu item
            # that exists to explain why it cannot run.
            enabled=downloaded,
            reason=dimmed_reason.not_downloaded("analyse"),
        ),
        action(
            "add_to_playlist",
            "Add to Play&list...",
            lambda: dialog._on_add_to_playlist(show, episode),
        ),
        action(
            "add_to_lineup",
            "Add to Line&up...",
            lambda: _add_to_lineup(dialog, show, episode),
        ),
        action("copy_link", "&Copy Episode Link", lambda: dialog._on_copy_episode_link(episode)),
        action(
            "share_moment",
            "Share This &Moment",
            lambda: dialog._on_share_moment(show, episode),
        ),
        # Never dimmed for "not downloaded": this one *fetches* first and
        # waits, which is the whole difference between it and the two below.
        action(
            "save_audio_as",
            "&Save Episode Audio As...",
            lambda: dialog._on_save_episode_audio_as(show, episode),
        ),
        action(
            "show_in_explorer",
            "Sho&w in File Explorer",
            lambda: dialog._on_show_episode_in_explorer(episode),
            enabled=downloaded,
            reason=dimmed_reason.not_downloaded("show"),
        ),
        action(
            "copy_path",
            "Cop&y File Path",
            lambda: dialog._on_copy_episode_path(episode),
            # The handoff that needs no file manager -- an upload box, a
            # terminal, a message to somebody. A path to nothing is worse
            # than no path, so this waits for the file like the others.
            enabled=downloaded,
            reason=dimmed_reason.not_downloaded("copy the path of"),
        ),
        action(
            "filter_like_this",
            "&Filter Episodes Like This...",
            lambda: dialog._on_filter_like_this(show, episode),
        ),
        action(
            "toggle_filter_exempt",
            _filter_exempt_label(dialog, show, episode),
            lambda: dialog._on_toggle_filter_exempt(show, episode),
            # Dimmed rather than hidden when the podcast has no filter: the
            # verb is genuinely this row's, and an item that came and went
            # would read as the feature itself coming and going.
            enabled=_show_has_filter(dialog, show),
            reason=(
                "This podcast has no Episode Filter, so there is nothing for "
                "an episode to be exempt from. Episode Filters, on the "
                "podcast's own menu, is where one is written."
            ),
        ),
        action(
            "file_to_inbox",
            "F&ile to Inbox Folder...",
            lambda: dialog._on_file_to_inbox_folder(show, episode),
            enabled=_in_inbox(dialog, show),
            reason=dimmed_reason.not_routed_to_inbox(),
        ),
        action(
            "remove_download",
            "&Remove Downloaded Copy",
            lambda: dialog._on_remove_download(None),
            enabled=downloaded,
            reason=dimmed_reason.not_downloaded("remove"),
        ),
        action("rename", "Rena&me...\tF2", lambda: dialog._on_rename_episode(episode)),
        # The list's own key (places_host), like F2 above: a context menu
        # that is not open cannot own an accelerator.
        action(
            "hide",
            f"Hide &Episode\t{hide_episode.HIDE_KEY}",
            lambda: hide_episode.hide(dialog, show, episode),
        ),
        action(
            "start_over",
            "Start from the &Beginning",
            lambda: start_over.start_over(dialog, show, episode),
            enabled=bool(episode.position_ms) and not episode.played,
            reason=start_over.NO_PLACE,
        ),
    ])
    return feature_rows.episode_actions_on(dialog, actions, downloaded=downloaded)


def _lineups_on(dialog: object) -> bool:
    """Whether QUILL Lineups is switched on in Customize Features.

    Off, Add to Lineup is left out of the row menus and Quick Actions, as the
    Episode menu row and Go To entry are (:mod:`feature_rows` does the leaving
    out, for this and every other switched-off feature).
    """
    return feature_rows.area_on(dialog, "lineups")


def _add_to_lineup(dialog: object, show: PodcastShow, episode: object = None) -> None:
    """Add to Lineup... from any episode or podcast row: QUILL Lineups."""
    host = getattr(dialog, "_transport_host", None) or dialog
    adder = getattr(host, "_add_to_lineup", None)
    if callable(adder):
        adder(show, episode)
        return
    from quill.core.lineups.sources import episode_facts, show_facts
    from quill.ui.lineups.add_to import offer
    from quill.ui.podcasts.lineups_host import CastLineupsHost

    facts = episode_facts(show, episode) if episode is not None else show_facts(show)
    offer(CastLineupsHost(host), [facts], parent=getattr(host, "frame", None))


def show_actions(dialog: object, show: PodcastShow) -> dict[str, ResolvedAction]:
    """Every podcast action, keyed by id, resolved for this show."""

    def action(
        action_id: str,
        label: str,
        run: Callable[[], None],
        *,
        enabled: bool = True,
        reason: str = "",
    ) -> tuple[str, ResolvedAction]:
        return action_id, ResolvedAction(action_id, label, enabled, run, reason)

    actions = dict([
        action(
            "play_next_episode",
            "&Play Next Episode",
            lambda: dialog._play_next_unplayed(show),
        ),
        action("add_to_lineup", "Add to Line&up...", lambda: _add_to_lineup(dialog, show)),
        action(
            "refresh",
            "&Refresh Feed",
            lambda: dialog._on_refresh_feed(show),
            enabled=bool(show.feed_url) and not dialog._safe_mode,
            reason=(
                dimmed_reason.no_feed_address() if not show.feed_url else dimmed_reason.safe_mode()
            ),
        ),
        action(
            "toggle_favorite",
            "Remove from Fa&vorites" if show.is_favorite else "Add to Fa&vorites",
            lambda: dialog._on_toggle_favorite(show),
        ),
        action(
            "toggle_auto_queue",
            "Stop A&uto-Queueing New Episodes" if show.auto_queue else "A&uto-Queue New Episodes",
            lambda: dialog._on_toggle_auto_queue(show),
        ),
        action(
            "toggle_inbox",
            # Under opt-out the same mark means the opposite, so the label has
            # to change with it: "keep this show out" and "put this show in" are
            # not the same instruction, and a menu that said the wrong one would
            # be worse than no menu item at all.
            _inbox_menu_label(dialog, show),
            lambda: dialog._on_toggle_route_to_inbox(show),
        ),
        action(
            "toggle_notify",
            "Stop Announcing &New Episodes"
            if show.notify_new_episodes
            else "Announce &New Episodes",
            lambda: dialog._on_toggle_notify(show),
        ),
        action(
            "mark_all_played",
            "Mark All as Pla&yed...",
            lambda: dialog._on_mark_all_played(show),
            # Dimmed, not hidden: the verb is genuinely this row's; with
            # nothing unheard its state is "done", and a vanishing item would
            # read as the feature coming and going.
            enabled=any(e.unheard for e in show.episodes),
            reason=dimmed_reason.nothing_unheard(len(show.episodes)),
        ),
        action(
            "show_hidden",
            "Show &Hidden Episodes",
            lambda: hide_episode.show_hidden(dialog, show),
            enabled=any(e.hidden for e in show.episodes),
            reason="No episode of this podcast is hidden.",
        ),
        action(
            "play_in_order",
            "Play in This &Order",
            lambda: show_run_host.play_in_this_order(dialog, show),
            enabled=any(not e.hidden for e in show.episodes),
            reason="This podcast has no episodes yet.",
        ),
        action(
            "download_all", "Download &All Episodes", lambda: dialog._on_download_all_episodes(show)
        ),
        action(
            "show_settings",
            "&Settings for This Podcast...",
            lambda: dialog._on_show_settings(show),
        ),
        action(
            "episode_filters",
            "Episode &Filters...",
            lambda: dialog._on_episode_filters(show),
        ),
        action(
            "keep_episodes",
            "Episodes to Kee&p...",
            lambda: single_setting_actions.edit_keep_episodes(dialog, show),
        ),
        action(
            "queue_expiry",
            "&Queue Expiry...",
            lambda: single_setting_actions.edit_queue_age(dialog, show),
        ),
        action(
            "playback_speed",
            "Playback Spee&d...",
            lambda: single_setting_actions.edit_playback_speed(dialog, show),
        ),
        action(
            "copy_show_link",
            "Copy Podcast &Link",
            lambda: dialog._on_copy_show_link(show),
            enabled=bool(show.feed_url),
            reason=dimmed_reason.no_feed_address(),
        ),
        action(
            "move_to_folder", "&Move to Folder...", lambda: dialog._on_move_show_to_folder(show)
        ),
        action(
            "feed_credentials",
            "Feed Cre&dentials...",
            lambda: dialog._on_feed_credentials(show),
            enabled=bool(show.feed_url),
            reason=dimmed_reason.no_feed_address(),
        ),
        action("rename", "Rena&me...\tF2", lambda: dialog._on_rename_show(show)),
        action(
            "remove_all_episodes",
            "Remove All &Episodes...",
            lambda: dialog._on_remove_all_episodes(show),
        ),
        action("unsubscribe", "Un&follow", lambda: dialog._on_unsubscribe(None)),
    ])
    return feature_rows.show_actions_on(
        dialog,
        actions,
        filtered=_show_has_filter(dialog, show),
        signed_in=bool(getattr(show, "feed_username", "")),
    )


def ordered_actions(
    dialog: object, context: str, resolved: dict[str, ResolvedAction]
) -> list[ResolvedAction]:
    """*resolved* in the listener's Quick Actions order.

    Actions the order does not mention (a build newer than the saved file)
    still appear, because ``QuickActionOrders.order`` appends anything
    missing -- a menu is never shorter than the build's own action set.
    """
    order = dialog._quick_actions.order(context)
    return [resolved[action_id] for action_id in order if action_id in resolved]


def build_menu(
    dialog: object,
    menu: object,
    actions: list[ResolvedAction],
    *,
    chords: dict[str, str] | None = None,
    positions: dict[str, int] | None = None,
) -> None:
    """Append *actions* to *menu* in order, with their Ctrl+N hints.

    The accelerator text is a hint only -- the keys are dispatched by the
    list's own key handler, since a context menu that is not open cannot
    own an accelerator.
    """
    wx = dialog._wx
    for index, resolved in enumerate(actions):
        if positions is not None:
            index = positions[resolved.id]
        label = resolved.label
        if index < DIRECT_KEY_COUNT and "\t" not in label:
            label = f"{label}\tCtrl+{index + 1}"
        elif "\t" not in label and (chords or {}).get(resolved.id):
            # A row past the nine direct keys that the host answers on a key of
            # its own (Cast's F5 on a podcast row) shows that key instead.
            label = f"{label}\t{(chords or {})[resolved.id]}"
        item = menu.Append(wx.ID_ANY, label)
        item.Enable(resolved.enabled)
        if not resolved.enabled:
            # Why it is dimmed, on the item itself: the status bar shows this
            # and the readers that voice menu help speak it, so a greyed row
            # stops being a dead end (11.2).
            try:
                item.SetHelp(resolved.unavailable_sentence())
            except Exception:  # noqa: BLE001 - help text is best-effort
                pass
        menu.Bind(wx.EVT_MENU, lambda _e, r=resolved: r.run(), item)


def direct_key_action(actions: list[ResolvedAction], number: int) -> ResolvedAction | None:
    """The *number*-th action (1-based), or None when there is none there."""
    index = number - 1
    if not (0 <= index < len(actions)):
        return None
    return actions[index]


def run_direct_key(actions: list[ResolvedAction], number: int) -> bool:
    """Run the *number*-th action (1-based); False when there is none there
    or it is currently unavailable.

    Callers that want to *say why* it could not run should use
    :func:`direct_key_action` and read its ``unavailable_sentence()`` --
    "that Quick Action is not available" is the dead end 11.2 is about.
    """
    resolved = direct_key_action(actions, number)
    if resolved is None or not resolved.enabled:
        return False
    resolved.run()
    return True


def _queue_ops():
    from quill.core.podcasts import queue as queue_ops

    return queue_ops
