"""Which Customize Features area owns each of Cast's commands (qc.md section 17).

Split out of :mod:`quill.core.podcasts.cast_features` under GATE-11; that module
re-exports :data:`COMMAND_AREAS` and :func:`area_for_command`. The menus build a
row only when its area is on, and the Command Palette answers "off in Customize
Features" for a command this table gives to an area that is off. wx-free.
"""

from __future__ import annotations

__all__ = ["COMMAND_AREAS", "area_for_command"]

#: Every command id Cast registers or binds, and the area that owns it. "" is
#: an id that belongs to the app itself and has no switch (Exit, Preferences,
#: the transport, and the doors to what somebody already has). The gate test asks
#: the running app for ids this table does not know.
COMMAND_AREAS: dict[str, str] = {
    # the app itself: always present
    "app.announcement_self_test": "",
    "app.repeat_last_announcement": "",
    "app.repeat_last_result": "",
    "app.activity": "",
    "app.undo_last": "",
    "app.recent_problems": "",
    "app.quiet_hours": "",
    "app.quiet_hours_toggle": "",
    "app.export_setup": "backups",
    "app.import_setup": "backups",
    "app.undo_history": "",
    "app.say_progress": "",
    "app.dictate_here": "",
    "app.media_tools": "",
    "app.shortcut_sheet": "",
    "view.toggle_window_to_tray": "tray",
    "app.go_to": "palette",
    "app.command_palette": "palette",
    "app.notifications": "notifications",
    # Every mark already made, in one list: never taken away with the notes.
    "app.bookmarks": "",
    "app.bookmark_moment": "notes",
    "app.backup": "backups",
    "app.restore": "backups",
    # playing
    "podcasts.play_pause": "",
    "podcasts.stop": "",
    "podcasts.mute": "",
    "podcasts.go_to_position": "",
    "podcasts.now_playing": "now_playing",
    "podcasts.lineups": "lineups",
    "podcasts.add_to_lineup": "lineups",
    "podcasts.say_now_playing": "",
    "podcasts.time_remaining": "",
    "podcasts.where_am_i": "",
    "podcasts.player_information": "",
    "podcasts.transport.go_to_player": "",
    "podcasts.transport.announce_position": "",
    "podcasts.transport.volume_up": "",
    "podcasts.transport.volume_down": "",
    "podcasts.speed_up": "speed",
    "podcasts.speed_down": "speed",
    "podcasts.speed_reset": "speed",
    "podcasts.set_speed": "speed",
    "podcasts.speed_steps": "speed",
    "podcasts.fastest_speed": "speed",
    "podcasts.skip_forward": "skipping",
    "podcasts.skip_back": "skipping",
    "podcasts.skip_settings": "skipping",
    "podcasts.skip_silence": "skipping",
    "podcasts.transport.skip_silence": "skipping",
    "podcasts.bookmark_note": "notes",
    "podcasts.episode_bookmarks": "notes",
    "podcasts.sound_enhancements": "sound",
    "podcasts.next_chapter": "transcripts",
    "podcasts.previous_chapter": "transcripts",
    "podcasts.find_chapters": "transcripts",
    "podcasts.analyze_chapters": "transcripts",
    "podcasts.chapter_list": "transcripts",
    "podcasts.make_clip": "transcripts",
    # The clips already made, like the bookmarks: always reachable by name.
    "podcasts.clips": "",
    # The Transcript menu (R-MENUS, apps/podcasts_menu_transcript.py).
    "podcasts.make_transcript": "transcripts",
    "podcasts.make_chapter_transcript": "transcripts",
    "podcasts.recording_outline": "ai_features",
    "podcasts.read_transcript": "transcripts",
    "podcasts.save_transcript": "transcripts",
    "podcasts.open_transcript": "transcripts",
    "podcasts.transcript_speakers": "transcripts",
    "podcasts.rename_speakers": "transcripts",
    "podcasts.time_none": "transcripts",
    "podcasts.time_headings": "transcripts",
    "podcasts.time_turn": "transcripts",
    "podcasts.time_paragraph": "transcripts",
    "podcasts.time_interval": "transcripts",
    "podcasts.episode_extras": "notes",
    "podcasts.episode_notes": "notes",
    "podcasts.add_note": "notes",
    "podcasts.stop_after_episode": "",
    "media.continue_listening": "recently_played",
    "media.sync_places": "sync",
    # queue
    "podcasts.open_queue": "queue",
    "podcasts.next_in_queue": "queue",
    "podcasts.previous_in_queue": "queue",
    "podcasts.mark_played_and_next": "queue",
    "podcasts.clear_queue": "queue",
    "podcasts.shuffle_queue": "queue",
    "podcasts.play_unheard": "",
    "podcasts.play_unheard_oldest": "",
    "podcasts.inbox": "inbox",
    "podcasts.inbox_folder": "inbox",
    "podcasts.clear_inbox": "inbox",
    "podcasts.add_checked": "inbox",
    "podcasts.add_checked_and_clear": "inbox",
    "podcasts.uncheck_all": "inbox",
    "podcasts.mark_all_played": "",
    # the episodes as files, and taking one out of its list
    "podcasts.copy_files": "downloads",
    "podcasts.copy_all_files": "downloads",
    "podcasts.copy_files_to_folder": "downloads",
    "podcasts.hide_episode": "",
    "podcasts.show_hidden_episodes": "",
    "podcasts.start_over": "",
    "podcasts.process_with_auphonic": "share",
    "podcasts.post_playing": "share",
    # downloads and keeping
    "podcasts.downloads": "downloads",
    "podcasts.pause_all_downloads": "downloads",
    "podcasts.resume_all_downloads": "downloads",
    "podcasts.free_space": "retention",
    "podcasts.run_maintenance": "retention",
    "podcasts.keep_episode": "keep_episode",
    "podcasts.export_data": "export_data",
    "podcasts.export_listening_queue": "export_data",
    "podcasts.export_listening_notes": "export_data",
    "podcasts.delete_all_data": "export_data",
    # getting podcasts
    "podcasts.add": "directory",
    "podcasts.browse": "directory",
    "podcasts.open_episode_link": "directory",
    "podcasts.add_local": "personal_audio",
    "podcasts.personal_audio": "personal_audio",
    "podcasts.scan_watched": "watched_folders",
    "podcasts.watched_folders": "watched_folders",
    "podcasts.acb_media": "acb_media",
    "podcasts.add_audiobook_collection": "directory",
    "podcasts.back_up": "backups",
    "podcasts.restore_backup": "backups",
    "podcasts.directory_credentials": "credentials",
    "podcasts.import_opml": "backups",
    "podcasts.export_opml": "backups",
    "spotify.connect": "spotify",
    "spotify.browse": "spotify",
    # library
    "podcasts.feed_check": "feed_check",
    "podcasts.feed_repairs": "feed_check",
    "podcasts.refresh_feed": "",
    "podcasts.check_all_feeds": "",
    "podcasts.stop_feed_checks": "",
    "podcasts.new_folder": "folders",
    "podcasts.move_to_folder": "folders",
    "podcasts.copy_to_folder": "folders",
    "podcasts.quick_actions": "customizing",
    "podcasts.choose_columns": "customizing",
    "podcasts.settings": "",
    "podcasts.open_manager": "",
    # listening data
    "podcasts.statistics": "statistics",
    # around the app
    "podcasts.tutorials": "tutorials",
    "podcasts.media_tools": "",
    "podcasts.get_ffmpeg": "",
    "podcasts.product_requirements": "",
    "podcasts.tidy": "ai_features",
    # Consent and signing out outlive the AI menu (podcasts_menu_tools.py).
    "tools.hosted_ai_sign_in": "",
    "tools.hosted_ai_privacy": "",
}

_PREFIX_AREAS: tuple[tuple[str, str], ...] = (
    ("tools.hosted_ai_", "ai_features"),
    ("podcasts.ai_", "ai_features"),
)


def area_for_command(command_id: str) -> str | None:
    """The area that owns *command_id*; "" for the app's own; None if unknown."""
    if command_id in COMMAND_AREAS:
        return COMMAND_AREAS[command_id]
    for prefix, area in _PREFIX_AREAS:
        if command_id.startswith(prefix):
            return area
    return None
