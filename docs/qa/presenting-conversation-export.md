# Conversation export privacy

Full and Lite hosted conversations use their actual local owner announcement
service and current conversation model for each Save As opening. Legacy Ask
uses its explicit Full editor owner. Open a fresh export in an ordinary,
unprotected conversation. Entering and exiting Presenting, replacing the owner,
model or settings, editing the conversation, or closing it while Save As is
open invalidates that opening; choosing an existing file will not overwrite it.
Cancel is silent. An unverified owner refuses export rather than guessing a
service. No document insertion or provider calls are involved.

Synthetic tests use the actual local writer and announcement epoch. Native
Save As and legacy/hosted owner lifecycle still require Windows verification.
The global Presenting toggle remains disabled: physical speech/braille drain,
hidden/raw readers and Lite's future owner-wide service transaction are separate
requirements. In particular, each Lite binding's real service must be advanced
by any future global transaction. This lease is not a global privacy guarantee.

Standalone app Ask (such as Radio or Cast) retains ordinary export and checks
direct Presenting both before and after Save As, along with its exact model
and content. It has no authoritative announcement epoch today, so an entry
and exit entirely inside that dialog is not covered. The future global
transaction must explicitly bind this route too, rather than treating its
current direct-policy check as complete protection.
