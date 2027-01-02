"""QUILL Cast, track 3: listening well -- five of its seven lessons.

The hour itself. The keys that work while something plays; speed, silences
and the sleep timer; chapters and skipping what you did not come for; shaping
the sound; and keeping a moment. Reading what the publisher sent is in
:mod:`.show_notes`.

The track's seventh lesson, listening statistics, lives in
:mod:`.making_it_yours` beside the other lessons about your own data; the
catalogue orders by track, so it still comes last in this one.
"""

from __future__ import annotations

from quill.core.tutorials.model import Step, Tutorial

TUTORIALS: tuple[Tutorial, ...] = (
    Tutorial(
        slug="keys",
        title="Keys",
        track="listening",
        minutes=7,
        surfaces=("QUILL Cast",),
        summary=(
            "Learn the menus by their letters and the keys that work while "
            "something plays. Then find one sheet of every key, move a key that "
            "does not suit you, and reach Cast from any program."
        ),
        steps=(
            Step(
                title="Learn the menus by their letters",
                body=(
                    "The menus are Podcasts, Edit, View, Episode, Playback, "
                    "Transcript, Downloads, Tools, AI, Window and Help. Every menu row "
                    "tells you its key, so opening a menu is a gentle way to learn keys "
                    "as you go. Three to watch for: Edit is Alt+I, because Episode has "
                    "Alt+E; Playback is Alt+B, because Podcasts has Alt+P; and Tools "
                    "is Alt+O, because Transcript has Alt+T."
                ),
                # One Alt letter per menu, in bar order.
                keys=tuple(f"Alt+{letter}" for letter in "PIVEBTDOAWH"),
                hear="Each menu, then its first row with its key.",
            ),
            Step(
                title="Play, stop, skip and move by chapter",
                body=(
                    "These work from anywhere in Cast: play or pause, stop, skip "
                    "forward and back, and next and previous chapter. Each one tells "
                    "you what it did, so you never have to guess."
                ),
                keys=(
                    "Ctrl+P",
                    "Ctrl+.",
                    "Ctrl+Right",
                    "Ctrl+Left",
                    "Ctrl+Alt+Right",
                    "Ctrl+Alt+Left",
                ),
                hear="The new position, or the chapter's name.",
                check="playing",
            ),
            Step(
                title="Go to a time",
                body=(
                    "A friend says the good bit starts an hour and two minutes in. Go "
                    "to Position takes 1:02:00, or 62:00, or a number of seconds, and "
                    "you are there when you press Enter."
                ),
                command="podcasts.go_to_position",
                keys=("Ctrl+Alt+J",),
                hear="The new position.",
            ),
            Step(
                title="Scan past an advert",
                body=(
                    "Hold Shift+Right while an episode plays and it races along at "
                    "four times speed. You can still just about follow the words. Let "
                    "go when you hear the part you want, and Cast drops back to the "
                    "speed you were listening at."
                ),
                keys=("Shift+Right",),
                hear="Scanning forward, 4 times speed; then your own speed when you let go.",
            ),
            Step(
                title="Use the Winamp letters in Now Playing",
                body=(
                    "While an episode plays, choose Episode > Now Playing. Tab to a "
                    "button and press C to pause. Press C again to resume. X plays, "
                    "V stops, Z goes back an episode and B goes forward one."
                ),
                keys=("Ctrl+Alt+2", "Tab", "C"),
                hear="Paused, then Playing.",
                note=(
                    "In the main library and episode lists, letters find matching "
                    "rows. If C does nothing in Now Playing, move out of any text "
                    "box and check Winamp playback keys in Preferences > Playing."
                ),
            ),
            Step(
                title="See every key on one sheet",
                body=(
                    "The Keyboard Shortcuts Sheet lists every key Cast answers to, "
                    "including any you changed. Try typing download in its filter, "
                    "and you hear only the keys about downloading. Copy All puts the "
                    "list on the clipboard."
                ),
                keys=("Ctrl+Alt+Shift+K",),
                hear="The sheet, then only the keys that match what you type.",
            ),
            Step(
                title="Move a key that does not suit you",
                body=(
                    "Keyboard Shortcuts, on the Help menu, lets you give any command a "
                    "new key, and warns you if it is already taken. Keys are shared "
                    "with QUILL and Quill Radio. Once you change a key, these lessons "
                    "tell you your key, not the one Cast came with."
                ),
                keys=("Ctrl+Alt+Shift+W",),
                hear="The command you chose, then its new key.",
            ),
            Step(
                title="Reach Cast from any program",
                body=(
                    "Ctrl+Alt+Shift+F12 shows or hides Cast from whatever window you "
                    "are in, and the episode keeps playing. Global Hotkeys gives a "
                    "few more commands keys that work everywhere, such as Play/Pause "
                    "and Time Remaining. Media keys work too."
                ),
                keys=("Ctrl+Alt+Shift+F12", "Ctrl+Alt+Shift+H"),
                hear="Cast saying it is hidden in the tray, or shown.",
            ),
        ),
        closing=(
            "Nobody learns these all at once, so be kind to yourself. Use the menus "
            "for a week, and the keys you reach for most will stick on their own."
        ),
        then=("sleep-and-speed",),
    ),
    Tutorial(
        slug="sleep-and-speed",
        title="Sleep and speed",
        track="listening",
        minutes=6,
        surfaces=("QUILL Cast", "Now Playing"),
        summary=(
            "Give each podcast its own speed, shorten the silences, and fall asleep "
            "to a podcast without it playing all night. Your place is still saved "
            "in the morning."
        ),
        steps=(
            Step(
                title="Speed up the podcast that is playing",
                body=(
                    "Each press moves a tenth, anywhere from half speed to five "
                    "times. Cast tells you the new speed and that it belongs to this "
                    "podcast, and remembers it. So the fast talker stays slow and the "
                    "rambling one stays quick, and you never have to touch it again."
                ),
                command="podcasts.speed_up",
                keys=("Ctrl+Shift+Up", "Ctrl+Shift+Down"),
                hear="The new speed, and the podcast it belongs to.",
            ),
            Step(
                title="Put it back to normal",
                body=(
                    "Normal speed puts this podcast back to normal. If you press the "
                    "speed keys with nothing playing, you set the speed for every "
                    "podcast that does not have its own. Cast tells you which one you "
                    "changed."
                ),
                command="podcasts.speed_reset",
                keys=("Ctrl+Shift+0",),
                hear="Normal speed, and whose it is.",
            ),
            Step(
                title="Shorten the silences",
                body=(
                    "Long pauses add up over an hour. Skip Silence shortens them, so "
                    "an episode takes less time without anyone sounding rushed. Like "
                    "speed, it belongs to the podcast that is playing. Press it again "
                    "to turn it off."
                ),
                keys=("Ctrl+Shift+9",),
                hear="Skip Silence on.",
            ),
            Step(
                title="Set a sleep timer",
                body=(
                    "Off to bed? Sleep Timer offers a number of minutes, End of this "
                    "episode, or Custom for your own number. Press Start. A minute "
                    "before it stops, Cast warns you, and then the sound fades gently "
                    "away."
                ),
                keys=("Ctrl+Alt+T",),
                hear="The timer started, and how long it will run.",
            ),
            Step(
                title="Sleep at the end of this episode",
                body=(
                    "This sets the timer straight to the end of the episode. If you "
                    "skip ahead, the timer moves with you. The Sleep timer cell in the "
                    "status bar tells you how long is left at any time."
                ),
                keys=("Ctrl+Alt+Shift+T",),
                hear="Cast saying it will stop at the end of this episode.",
            ),
            Step(
                title="Ask for five more minutes",
                body=(
                    "Not quite asleep? This adds five minutes, even once the sound has "
                    "started to fade. To turn the timer off, open the Sleep Timer "
                    "again and press Cancel Sleep Timer."
                ),
                keys=("Ctrl+Alt+X",),
                hear="Five more minutes, and when it will now stop.",
            ),
            Step(
                title="Stop after this one, tonight only",
                body=(
                    "Stop After This Episode stops at the end of this episode instead "
                    "of moving on, and then turns itself off, so tomorrow the queue "
                    "carries on as usual. Press it again before then to cancel it."
                ),
                command="podcasts.stop_after_episode",
                keys=("Ctrl+Alt+Shift+A",),
                hear="Stopping after this episode.",
            ),
        ),
        closing=(
            "Sleep well. However playback stops, Cast remembers your place, and "
            "tomorrow picks up exactly where tonight left off."
        ),
        then=("chapters-and-skipping",),
    ),
    Tutorial(
        slug="chapters-and-skipping",
        title="Chapters, and skipping what you did not come for",
        track="listening",
        minutes=7,
        surfaces=("QUILL Cast", "Settings for"),
        summary=(
            "Move by chapter, skip a chapter you never want, and skip the same "
            "intro and outro every week. Cast can even work out chapters for an "
            "episode that came without any."
        ),
        steps=(
            Step(
                title="Move by chapter",
                body=(
                    "Many episodes are split into chapters: the news, the interview, "
                    "the listener questions. Next and Previous Chapter hop straight "
                    "between them, and Cast says each chapter's name as you arrive."
                ),
                keys=("Ctrl+Alt+Right", "Ctrl+Alt+Left"),
                hear="The chapter's name as you arrive.",
            ),
            Step(
                title="Finish from the last chapter",
                body=(
                    "On the last chapter, Next Chapter finishes the episode. Use it "
                    "when only the credits are left. Cast marks the episode played "
                    "and goes on to whatever is next. While the episode is paused, "
                    "nothing changes."
                ),
                keys=("Ctrl+Alt+Right",),
                hear=(
                    "Up next and the next episode's name, or Finished and this one's. "
                    "While paused, This is the last chapter."
                ),
            ),
            Step(
                title="Open the Chapter List",
                body=(
                    "Start an episode. In the main window, choose Episode > Chapter "
                    "List. Arrow to a chapter and press Enter to play from there. "
                    "The list stays open and keeps your selection as you listen."
                ),
                keys=("Enter",),
                hear="The chapter title first, then the start time.",
                note=(
                    "If Cast says this episode has no chapters, try another. If the "
                    "command is missing, check Transcripts and chapters under "
                    "View > Customize Features."
                ),
            ),
            Step(
                title="Skip a chapter while you listen",
                body=(
                    "On a chapter in the playing episode's Chapter List, press "
                    "Shift+F10 and choose Skip > Skip While Playing. Repeat that "
                    "command to remove the mark. Skip > Stop Skipping Any clears "
                    "all the temporary marks."
                ),
                keys=("Shift+F10",),
                hear="Skipping and the title, or No longer skipping and the title.",
                note=(
                    "Changing episodes clears these marks. To leave the chapter "
                    "you are in just once, select it and choose Skip > Skip This "
                    "Chapter Now."
                ),
            ),
            Step(
                title="Play only the chapters you check",
                body=(
                    "On a downloaded episode with chapters, choose Episode > Play "
                    "Checked Chapters. Nothing is checked to start with, and Space "
                    "checks a chapter. Then choose Finish Current Chapter or Start "
                    "Checked Chapters Now. Cast pauses after the last checked chapter."
                ),
                keys=("Ctrl+Alt+Shift+F5", "Space"),
                hear="How many chapters are checked, then that they are playing.",
                note=(
                    "Open the window again and choose End Checked Playback to go back "
                    "to normal. Sound Enhancements must be off."
                ),
            ),
            Step(
                title="Keep a short passage as a clip",
                body=(
                    "In Now Playing, move out of text boxes. Press the left bracket "
                    "at the start of a passage and the right bracket at the end. "
                    "Return to the main window and choose Episode > Clips > Make Clip. "
                    "Review Start and End in the Clip Editor. Press Enter to save."
                ),
                keys=("[", "]", "Ctrl+1", "Enter"),
                hear="Clip start and the time, then Clip end and the time and length.",
                note=(
                    "Choose Episode > Clips > Clips (Alt+Shift+C) to find the result by title, "
                    "then time. "
                    "If the clip commands are missing, check Transcripts and chapters "
                    "under View > Customize Features."
                ),
            ),
            Step(
                title="Skip the intro and outro every time",
                body=(
                    "Tired of the same long intro every week? In Settings for This "
                    "Podcast, Skip the first jumps over it, and Stop this far before "
                    "the end leaves off the credits. The intro skip only happens when "
                    "an episode starts from the beginning."
                ),
                keys=("Ctrl+Alt+,",),
                hear="Your settings saved for that podcast.",
                check="settings-changed",
            ),
            Step(
                title="Let Cast work out chapters",
                body=(
                    "Most episodes come without chapters, and Cast can find some for "
                    "you. In Preferences, under Chapters, How long to spend looking "
                    "offers not long, a while, or as long as it takes. The longest "
                    "listens to the whole episode on your own computer, without the "
                    "internet."
                ),
                keys=("Ctrl+,",),
                hear="The Chapters section, and its first choice.",
            ),
            Step(
                title="Ask for chapters on one episode now",
                body=(
                    "Analyse Chapters, on a downloaded episode's menu, works them out "
                    "while you wait, then opens Review Chapters. Preview This Mark "
                    "plays a few seconds either side. If one is in the wrong place, "
                    "Nudge Earlier and Nudge Later fix it. Save Chapters keeps them."
                ),
                keys=("Shift+F10", "Alt+P"),
                hear="How Cast is getting on, then the chapters it found.",
            ),
        ),
        closing=(
            "Chapters Cast worked out say so in the list, along with how sure Cast "
            "is, so you always know which ones came from the podcast itself."
        ),
        then=("shape-the-sound",),
    ),
    Tutorial(
        slug="shape-the-sound",
        title="Shape the sound",
        track="listening",
        minutes=5,
        surfaces=("QUILL Cast", "Settings for"),
        summary=(
            "Clear up a muddy recording, even out the quiet and loud parts, boost "
            "one quiet podcast without touching the rest, and choose which ear and "
            "which speakers you hear it in."
        ),
        steps=(
            Step(
                title="Open Sound Enhancements",
                body=(
                    "Play an episode first, then open Sound Enhancements to change "
                    "how it sounds. Like speed, what you choose belongs to the podcast "
                    "that is playing, or to every podcast when nothing is."
                ),
                keys=("Ctrl+E",),
                hear="Sound Enhancements, then the Quick preset.",
            ),
            Step(
                title="Try a preset",
                body=(
                    "Quick preset offers Flat, Bass Boost, Voice Clarity and Podcast. "
                    "Voice Clarity is a good first try for a muddy recording. The "
                    "Bass, Mid and Treble sliders are there for finer control."
                ),
                keys=("Down Arrow",),
                hear="Each preset as you arrow to it.",
            ),
            Step(
                title="Even out loud and quiet",
                body=(
                    "Even Out Volume brings quiet and loud parts closer together. It "
                    "is lovely for a loud guest and a softly spoken host. Press OK and "
                    "playback picks up at the same spot with the new sound."
                ),
                keys=("Tab", "Space", "Enter"),
                hear="The episode carrying on from the same spot.",
            ),
            Step(
                title="Boost one quiet podcast",
                body=(
                    "One podcast always sounds recorded in a cupboard. In its Settings "
                    "for This Podcast, set Volume Boost to Low, Medium or High. Cast "
                    "applies it every time that podcast plays, and leaves everything "
                    "else alone."
                ),
                keys=("Ctrl+Alt+,",),
                hear="Your settings saved for that podcast.",
                check="settings-changed",
            ),
            Step(
                title="Choose which ear",
                body=(
                    "Audio Output Mode moves through stereo, mono, left ear only and "
                    "right ear only. Many people like one ear for the podcast and the "
                    "other for their screen reader."
                ),
                keys=("Ctrl+Shift+M",),
                hear="The new output mode.",
            ),
            Step(
                title="Choose which speakers",
                body=(
                    "Audio Output Device chooses the speakers or headphones Cast plays "
                    "through. If Cast cannot switch itself, it says so and offers the "
                    "Windows sound settings, which remember your choice."
                ),
                keys=("Ctrl+Shift+K",),
                hear="The devices you can play through.",
            ),
        ),
        closing=(
            "Play with these until the sound suits your ears. Sound Enhancements "
            "uses FFmpeg, a tool that comes with Cast. If it is ever missing, the "
            "episode still plays, and Cast tells you why."
        ),
        then=("keep-a-moment",),
    ),
    Tutorial(
        slug="keep-a-moment",
        title="Keep a moment",
        track="listening",
        minutes=6,
        surfaces=("Bookmarks", "QUILL Cast"),
        summary=(
            "Bookmark a moment with one key, add a note to say why, and find your "
            "bookmarks again later. You will also write a longer note and share a "
            "moment with a friend."
        ),
        steps=(
            Step(
                title="Bookmark this moment",
                body=(
                    "A guest recommends a book and you want to remember where. One "
                    "key marks that spot. There is no window and nothing to type, and "
                    "the episode keeps playing."
                ),
                command="app.bookmark_moment",
                keys=("Ctrl+Alt+A",),
                hear="Cast saying the bookmark is saved.",
            ),
            Step(
                title="Bookmark with a note",
                body=(
                    "Sometimes you want to say why, right then. Bookmark with a Note "
                    "opens a small box. Type a few words, such as the book the guest "
                    "recommends, and press Enter. The note is up to you. Enter on an "
                    "empty box still makes the bookmark."
                ),
                keys=("Ctrl+Shift+D",),
                hear="Cast saying the bookmark is saved, with your note.",
            ),
            Step(
                title="See this episode's bookmarks",
                body=(
                    "Bookmarks in This Episode shows only the bookmarks in the episode "
                    "that is playing, or the one you are on. The same list is a button "
                    "away in Now Playing, and About This Episode has a Bookmarks tab."
                ),
                keys=("Ctrl+Shift+J",),
                hear="The bookmarks in this episode, each with where it is.",
            ),
            Step(
                title="See every bookmark",
                body=(
                    "The Bookmarks window lists them all. Go There plays that episode "
                    "from that moment. Edit Note, Share, Delete and Export are beside "
                    "it. If you use Quill Radio, its bookmarks are in the same list."
                ),
                command="app.bookmarks",
                keys=("Ctrl+Alt+Shift+J",),
                hear="Bookmarks, then each one with what it is in and where.",
            ),
            Step(
                title="Write a note at this point",
                body=(
                    "Add Episode Note keeps your words and the time together, for "
                    "when a bookmark is not enough. Episode Notes, on any episode's "
                    "menu, shows that episode's notes, and selecting one takes you to "
                    "that moment."
                ),
                keys=("Ctrl+Alt+N",),
                hear="Cast saying the note is saved.",
            ),
            Step(
                title="Share a moment",
                body=(
                    "Want a friend to hear something? Share This Moment, on the playing "
                    "episode's menu, copies a sentence with the podcast, the episode "
                    "and the time, such as 41 minutes 12 seconds, with a link. It "
                    "makes sense to anyone, even read out over the phone."
                ),
                keys=("Shift+F10",),
                hear="Cast saying the moment is copied.",
            ),
            Step(
                title="Post what is playing to Mastodon",
                body=(
                    "While an episode is in the player, press Alt+Shift+X. A post opens "
                    "with the episode, the podcast and how far in you are. Change "
                    "anything you like, then press Post. Escape closes it and sends "
                    "nothing."
                ),
                keys=("Alt+Shift+X",),
                hear="Post to Mastodon, with the words already written.",
                note=(
                    "The first time, you sign in to your Mastodon server. If you do not "
                    "use Mastodon, skip this step."
                ),
            ),
        ),
        closing=(
            "Your bookmarks and notes stay on your computer, go with you in a "
            "backup, and are shared with Quill Radio."
        ),
        then=("what-the-feed-published",),
    ),
)
