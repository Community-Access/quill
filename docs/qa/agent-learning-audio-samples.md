# Explicit learning preset samples

In the native Agent window, View / Agent learning presets opens six illustrative
cards: Terminal, VS Code style, Answer list, Document, Talk and listen, and
Guided. The existing Play sample and Stop sample buttons play only a selected
card's fixed example using an installed local voice. Nothing starts as you
arrow through cards or open the chooser. Unavailable cards have an
illustration but cannot be applied; their audible sample explicitly says
they are unavailable.

If no installed local voice exists, Play sample requests the ordinary
accessibility announcement of the selected fixed example. The readable sample
text is present in the Description and illustrative sample reading field; this
does not promise an audible screen reader if one isn't running. A local
playback failure is reported honestly. No provider, microphone, wake word,
model download or live agent request is involved.

Test a disposable native Full and Lite agent window with all six cards, local
voice available/unavailable, Stop, changed card while playing, replaced
owner/settings/model/look, closed/deleted view, and enabled Presenting policy.
Stale playback is stopped and callbacks invalidated. Stale modal results cannot
apply preferences. No draft, selection, runner or permission changes occur
during preview; explicit Apply selected changes remains an independent action.
Use fake local playback for automation; verify screen-reader speech and Stop
with the supported actual screen readers during manual acceptance.

The existing current-scheme agent cue roster is not a standalone preview
service. The VS Code Signals pack is not installed by this workflow. The
sample is an illustrative spoken/text example, not a sound-pack audition.
No listening cue or false task-completion sound is played.
