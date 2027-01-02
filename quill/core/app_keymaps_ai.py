"""The AI keys of the small QuillVille apps (codex.md Phase 3), merged into APP_KEYMAPS.

Split out of :mod:`quill.core.app_keymaps` under GATE-11 when Quill Weather,
Quill Converter, QUILL Player, Quill Inkwell and QuillBeacon joined Choose
Your AI. :data:`quill.core.app_keymaps.APP_KEYMAPS` merges these rows in at
import, so everything that reads that table sees them. Every key that differs
from the editors' has its comment here and a row in
:data:`quill.core.app_ai_keys.APP_AI_DIVERGENCES` (rule 11). wx-free.
"""

from __future__ import annotations

__all__ = ["AGENT_TASK_KEYMAPS", "AGENT_TASK_TITLES", "SMALL_APP_AI_KEYMAPS", "with_agent_tasks"]

SMALL_APP_AI_KEYMAPS: dict[str, dict[str, str]] = {
    "weather": {
        # The family's AI (codex.md Phase 3). Ctrl+1 to Ctrl+9 are this app's
        # Window menu keys (quill/ui/window_menu.py), so the editors' Ctrl+4,
        # Ctrl+6 and Ctrl+8 would each be claimed twice: it takes Quill Radio's,
        # QUILL Cast's and QUILL Transcribe's set -- Ask Ctrl+Shift+8, Which AI
        # Ctrl+F8, Choose Your AI Ctrl+Shift+F8 (rule 2). Each divergence is
        # this comment and an app_ai_keys row (rule 11); the rest are the
        # editors' keys, written out so the AI menu shows them.
        "tools.hosted_ai_chat_key": "Ctrl+Shift+8",
        "tools.hosted_ai_which": "Ctrl+F8",
        "tools.hosted_ai_choose": "Ctrl+Shift+F8",
        "tools.hosted_ai_chatgpt": "Alt+F5",
        "tools.hosted_ai_own_key": "Alt+F2",
        "tools.hosted_ai_usage": "Ctrl+Alt+Shift+F2",
        "tools.hosted_ai_privacy": "Ctrl+Alt+Shift+K",
        # Should I Go Out? (codex.md 6.9): G for go, free in this bar.
        "weather.ai_go_out": "Ctrl+Shift+G",
    },
    # Quill Converter's AI rows (codex.md Phase 3); its other keys are literal
    # labels in converter_menu.py.
    "converter": {
        # The family's AI (codex.md Phase 3). Ctrl+1 to Ctrl+9 are this app's
        # Window menu keys (quill/ui/window_menu.py), so the editors' Ctrl+4,
        # Ctrl+6 and Ctrl+8 would each be claimed twice: it takes Quill Radio's,
        # QUILL Cast's and QUILL Transcribe's set -- Ask Ctrl+Shift+8, Which AI
        # Ctrl+F8, Choose Your AI Ctrl+Shift+F8 (rule 2). Each divergence is
        # this comment and an app_ai_keys row (rule 11); the rest are the
        # editors' keys, written out so the AI menu shows them.
        "tools.hosted_ai_chat_key": "Ctrl+Shift+8",
        "tools.hosted_ai_which": "Ctrl+F8",
        "tools.hosted_ai_choose": "Ctrl+Shift+F8",
        "tools.hosted_ai_chatgpt": "Alt+F5",
        "tools.hosted_ai_own_key": "Alt+F2",
        "tools.hosted_ai_usage": "Ctrl+Alt+Shift+F2",
        "tools.hosted_ai_privacy": "Ctrl+Alt+Shift+K",
        # Will This Play on My Device? (codex.md 10E.7): D for device, free here.
        "converter.ai_will_play": "Ctrl+Shift+D",
        # Inspect Compared Frames in Studio (#4154), not an AI row: this is the
        # app's one keymap table. Studio's Open Picture in Inspector key, for
        # the same verb (rule 2), and free on Converter's bar.
        "converter.frames_to_studio": "Ctrl+Alt+Shift+O",
    },
    # QUILL Player's AI rows (codex.md Phase 3); its other keys are
    # literal labels in player_menus.py.
    "player": {
        # The family's AI (codex.md Phase 3). Ctrl+1 to Ctrl+9 are this app's
        # Window menu keys (quill/ui/window_menu.py), so the editors' Ctrl+4,
        # Ctrl+6 and Ctrl+8 would each be claimed twice: it takes Quill Radio's,
        # QUILL Cast's and QUILL Transcribe's set -- Ask Ctrl+Shift+8, Which AI
        # Ctrl+F8, Choose Your AI Ctrl+Shift+F8 (rule 2). Each divergence is
        # this comment and an app_ai_keys row (rule 11); the rest are the
        # editors' keys, written out so the AI menu shows them.
        "tools.hosted_ai_chat_key": "Ctrl+Shift+8",
        "tools.hosted_ai_which": "Ctrl+F8",
        "tools.hosted_ai_choose": "Ctrl+Shift+F8",
        "tools.hosted_ai_chatgpt": "Alt+F5",
        "tools.hosted_ai_own_key": "Alt+F2",
        "tools.hosted_ai_usage": "Ctrl+Alt+Shift+F2",
        "tools.hosted_ai_privacy": "Ctrl+Alt+Shift+K",
        # The two recaps keep the keys their menu rows always showed (rule 5);
        # they have command ids now and use the AI in use (codex.md 10E.8).
        "player.ai_chapter_summary": "Ctrl+Alt+C",
        "player.ai_recap": "Ctrl+Alt+R",
    },
    # Quill Inkwell's AI rows (codex.md Phase 3); its other keys are literal
    # labels in inkwell.py. Privacy Agreement takes Radio's and Cast's
    # Alt+Shift+F2: Ctrl+Alt+Shift+K is Inkwell's Quick Insert Key (rule 11).
    "inkwell": {
        # The family's AI (codex.md Phase 3). Ctrl+1 to Ctrl+9 are this app's
        # Window menu keys (quill/ui/window_menu.py), so the editors' Ctrl+4,
        # Ctrl+6 and Ctrl+8 would each be claimed twice: it takes Quill Radio's,
        # QUILL Cast's and QUILL Transcribe's set -- Ask Ctrl+Shift+8, Which AI
        # Ctrl+F8, Choose Your AI Ctrl+Shift+F8 (rule 2). Each divergence is
        # this comment and an app_ai_keys row (rule 11); the rest are the
        # editors' keys, written out so the AI menu shows them.
        "tools.hosted_ai_chat_key": "Ctrl+Shift+8",
        "tools.hosted_ai_which": "Ctrl+F8",
        "tools.hosted_ai_choose": "Ctrl+Shift+F8",
        "tools.hosted_ai_chatgpt": "Alt+F5",
        "tools.hosted_ai_own_key": "Alt+F2",
        "tools.hosted_ai_usage": "Ctrl+Alt+Shift+F2",
        "tools.hosted_ai_privacy": "Alt+Shift+F2",
        # Suggest Abbreviations from a Document (codex.md 6.12): free here.
        "inkwell.ai_suggest": "Ctrl+Shift+A",
        # AI on the selection in any program, and saved prompts (IW-WRITE-2/3):
        # free here; managing them is rare, so it takes the longer key (rule 9).
        "inkwell.ai_selection": "Ctrl+Shift+W",
        "inkwell.ai_prompt": "Ctrl+Shift+Y",
        "inkwell.ai_prompts": "Ctrl+Alt+Shift+Y",
    },
    # QUILL Transcribe's AI rows (codex.md Phase 3), moved here from
    # app_keymaps.py under GATE-11; its other keys are in transcribe_menus.py.
    # Ctrl+1 to Ctrl+9 are its Window menu keys, so the
    # editors' Ctrl+4, Ctrl+6 and Ctrl+8 would each be claimed twice: it takes
    # Radio's and Cast's set -- Ask Ctrl+Shift+8, Which AI Ctrl+F8, Choose
    # Your AI Ctrl+Shift+F8 (rule 2) -- and their Alt+Shift+F2 for Privacy
    # Agreement, Ctrl+Alt+Shift+K being its Command Key. Each divergence is
    # this comment and an app_ai_keys row (rule 11); the rest are the editors'.
    "transcribe": {
        "tools.hosted_ai_chat_key": "Ctrl+Shift+8",
        "tools.hosted_ai_which": "Ctrl+F8",
        "tools.hosted_ai_choose": "Ctrl+Shift+F8",
        "tools.hosted_ai_chatgpt": "Alt+F5",
        "tools.hosted_ai_own_key": "Alt+F2",
        "tools.hosted_ai_usage": "Ctrl+Alt+Shift+F2",
        "tools.hosted_ai_privacy": "Alt+Shift+F2",
    },
    # QuillBeacon's AI rows (codex.md Phase 3), in its Assist menu after the
    # three local helpers. Beacon has no Window menu and no Ctrl+digit key, so
    # decision 14's Ctrl+6, Ctrl+8 and Ctrl+4 hold, as in DEFAULT_KEYMAP; the
    # rows are written out because Beacon's menu reads its keys from here.
    "beacon": {
        "tools.hosted_ai_chat_key": "Ctrl+6",
        "tools.hosted_ai_which": "Ctrl+8",
        "tools.hosted_ai_choose": "Ctrl+4",
        "tools.hosted_ai_chatgpt": "Alt+F5",
        "tools.hosted_ai_own_key": "Alt+F2",
        "tools.hosted_ai_usage": "Ctrl+Alt+Shift+F2",
        "tools.hosted_ai_privacy": "Ctrl+Alt+Shift+K",
        # Describe a Saved Picture: the family's Describe key (codex.md 10B.6).
        "beacon.describe_picture": "Ctrl+F5",
        # Describe from Camera (issue #2285): C for camera, the same key as in
        # QUILL Studio (rule 2), free in both bars; Studio's camera framing
        # check is Ctrl+Alt+Shift+C beside it.
        "beacon.describe_camera": "Ctrl+Alt+C",
    },
    # QUILL Scan's AI rows, in its AI menu. Like Beacon, Scan has no Window menu
    # and no Ctrl+digit key, so the editors' Ctrl+6, Ctrl+8 and Ctrl+4 hold, as
    # in DEFAULT_KEYMAP; the rows are written out because Scan's AI menu reads
    # its keys from here. Scan's other keys are literal labels in its menu table.
    "scan": {
        "tools.hosted_ai_chat_key": "Ctrl+6",
        "tools.hosted_ai_which": "Ctrl+8",
        "tools.hosted_ai_choose": "Ctrl+4",
        "tools.hosted_ai_chatgpt": "Alt+F5",
        "tools.hosted_ai_own_key": "Alt+F2",
        "tools.hosted_ai_usage": "Ctrl+Alt+Shift+F2",
        "tools.hosted_ai_privacy": "Ctrl+Alt+Shift+K",
        # Ask About This Page: a question about a picture, so the family's
        # Describe key (rule 2). F5 and Shift+F5 scan; Ctrl+F5 was free here.
        "scan.ask_about_this_page": "Ctrl+F5",
        # Picture Maker: Studio's Make a picture with AI chord (rule 2), free here.
        "scan.picture_maker": "Ctrl+Alt+Shift+J",
    },
    # QUILL Capture's AI rows. Like Scan, Capture has no Window menu and no
    # Ctrl+digit key, so the editors' Ctrl+6, Ctrl+8 and Ctrl+4 hold.
    "capture": {
        "tools.hosted_ai_chat_key": "Ctrl+6",
        "tools.hosted_ai_which": "Ctrl+8",
        "tools.hosted_ai_choose": "Ctrl+4",
        "tools.hosted_ai_chatgpt": "Alt+F5",
        "tools.hosted_ai_own_key": "Alt+F2",
        "tools.hosted_ai_usage": "Ctrl+Alt+Shift+F2",
        "tools.hosted_ai_privacy": "Ctrl+Alt+Shift+K",
        # Ask About a Moment: a question about a picture, so the family's
        # Describe key (rule 2), as Scan's Ask About This Page.
        "capture.ask_about_a_moment": "Ctrl+F5",
        # Check Last Recording, beside it: what the saved file holds, read here.
        "capture.check_last_recording": "Ctrl+Shift+F5",
        # Broadcast (2026-12-10), on Studio's shared commands, so Studio's keys
        # (rule 2): G to go live, Z to mute everything public, E to end. All
        # three were free here; Capture's global hotkeys have no defaults.
        "capture.broadcast": "Ctrl+Alt+Shift+G",
        "capture.broadcast_mute": "Ctrl+Alt+Shift+Z",
        "capture.broadcast_stop": "Ctrl+Alt+Shift+E",
        # Who is listening and Hear the broadcast (drop.md G10 and G3): Studio's
        # keys for the same shared commands (rule 2). A for audience, the one
        # Ctrl+Alt+Shift letter Studio has left; H for hear, as Alt+Shift so it
        # stays clear of Studio's Ctrl+Alt+Shift+H (its capture hotkeys).
        "capture.broadcast_listeners": "Ctrl+Alt+Shift+A",
        "capture.broadcast_hear": "Alt+Shift+H",
        # Mark this moment (drop.md G5): Studio's Add a recording marker key
        # (rule 2, studio.record_marker), free here. Also an opt-in global key.
        "capture.mark": "Ctrl+Alt+Shift+B",
        # What's Being Recorded? (Capture PRD, Audio Sources) answers the
        # question Where Is the Sound? answers in every media app (FUX-03), so
        # it takes that command's Alt+Shift+A (rule 2), free here.
        "capture.whats_recorded": "Alt+Shift+A",
        # Mute every app (the PRD's Mute All App Audio): M for mute. Free in Capture; the
        # editor's Alt+Shift+M (its own sounds) is an editor key (rule 7).
        "capture.mute_apps": "Alt+Shift+M",
        # File > Save recording and Save recording as (2026-12-14): the editors'
        # Save and Save As keys for the same verbs (rules 1 and 2), free here.
        # F12, Word's own Save As key, is an alias beside Ctrl+Shift+S, as in
        # the editors (rule 5); capture_save_as.py binds it.
        "capture.save": "Ctrl+S",
        "capture.save_as": "Ctrl+Shift+S",
    },
}

#: The agent tasks (codex.md Phase 4c), merged into each app's row by
#: :func:`with_agent_tasks`. Each app's task is the family's Do a Task command
#: (``tools.hosted_ai_task``, Ctrl+3 in the editors), so it keeps the editors'
#: chord where it is free (rule 2): in QUILL Studio and QuillBeacon, which have
#: no Window menu. Where Ctrl+1 to Ctrl+9 are the Window menu's it moves to the
#: F-row the way Which AI did (Ctrl+8 to Ctrl+F8): Ctrl+F3, the same in every
#: such app. Each divergence is this comment and an app_ai_keys row (rule 11).
#: Tell Me When This Changes (decision 25) is Ctrl+F9 to start and
#: Ctrl+Shift+F9 to stop, the same in Studio and Radio, both free there.
#: Studio's second task, Narrate a Recording, takes Ctrl+Shift+3, beside Ctrl+3.
AGENT_TASK_KEYMAPS: dict[str, dict[str, str]] = {
    **{
        app: {"tools.hosted_ai_task": "Ctrl+F3"}
        for app in ("radio", "cast", "transcribe", "converter", "player", "inkwell")
    },
    "studio": {
        "tools.hosted_ai_task": "Ctrl+3",
        "studio.ai_narrative": "Ctrl+Shift+3",
        "studio.ai_watch_start": "Ctrl+F9",
        "studio.ai_watch_stop": "Ctrl+Shift+F9",
    },
    "beacon": {"tools.hosted_ai_task": "Ctrl+3"},
}
AGENT_TASK_KEYMAPS["radio"].update({
    "radio.ai_watch_start": "Ctrl+F9",
    "radio.ai_watch_stop": "Ctrl+Shift+F9",
})
#: QUILL Studio's picture batch (the Image Description Toolkit proposal), beside
#: Describe a Picture on Ctrl+F5, the family's Describe key: Describe a Folder
#: Ctrl+Shift+F5, Stop Describing the Folder Alt+Shift+F5, Describe Again
#: Ctrl+Alt+F5 and Save Described Copies Ctrl+Alt+F6. All four were free on
#: Studio's bar; Ctrl+Alt+Shift+F5 is its Screenshot Active Window, and
#: Ctrl+Alt+Shift+F12 is Quill Cast's show/hide key. Studio-only
#: commands, so no other app's chord moves.
AGENT_TASK_KEYMAPS["studio"].update({
    "studio.describe_folder": "Ctrl+Shift+F5",
    "studio.describe_folder_stop": "Alt+Shift+F5",
    "studio.describe_again": "Ctrl+Alt+F5",
    "studio.save_described_copies": "Ctrl+Alt+F6",
    # Describe from Camera (issue #2285): QuillBeacon's key too (rule 2), C for
    # camera beside Check Camera Framing's Ctrl+Alt+Shift+C.
    "studio.describe_camera": "Ctrl+Alt+C",
})
#: Check AI Description (#2284), one command shared by the three apps that
#: describe pictures, on one key in all three (rule 2): Alt+Shift+F3. It was
#: free in QUILL Studio, QUILL Scan and Quill Converter and in every small app's
#: shared rows; Ctrl+Alt+F4 stays the show/hide picker's spare, and the free
#: Ctrl+Alt+Shift F-keys stay clear of Studio's system-wide capture keys. A
#: once-in-a-while check, so it earns *a* key rather than a short one (rule 9).
#: The editors have no such command; their Alt+Shift+F3 is Undo and Say.
for _app in ("studio", "scan", "converter"):
    AGENT_TASK_KEYMAPS.setdefault(_app, {})["ai.check_description"] = "Alt+Shift+F3"
del _app

#: Copy Picture with Description (#2280) sits beside Save Described Copies, on
#: Ctrl+Shift+F6, free on Studio's bar. Studio-only, so no other app's chord
#: moves; QUILL Scan's Copy picture with description keeps its Ctrl+Shift+D.
AGENT_TASK_KEYMAPS["studio"]["studio.copy_described_picture"] = "Ctrl+Shift+F6"


#: What ``tools.hosted_ai_task`` is called in each app's menu, for the generated
#: keyboard reference (the editors call it Do a Document Task).
AGENT_TASK_TITLES: dict[str, str] = {
    "radio": "Find and Record...",
    "cast": "Find and Follow...",
    "transcribe": "Speakers, Sections and Summary...",
    "studio": "Recording Pre-flight Check...",
    "converter": "Make This Right for My Player...",
    "beacon": "Organize What I Saved...",
    "player": "Find the Part Where...",
    "inkwell": "Add Abbreviations from a Document...",
}


def with_agent_tasks(keymaps: dict[str, dict[str, str]]) -> dict[str, dict[str, str]]:
    """*keymaps* with :data:`AGENT_TASK_KEYMAPS`, then the family backup rows, merged in."""
    from quill.core.app_keymaps_family import with_family_backup

    for app, rows in AGENT_TASK_KEYMAPS.items():
        keymaps.setdefault(app, {}).update(rows)
    return with_family_backup(keymaps)
