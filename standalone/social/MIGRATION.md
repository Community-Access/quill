# QUILL Social package location

Run `python -m quill.apps.social` from the repository root with the Social
dependencies installed. The standalone launcher, installer and build scripts
remain here. Both launchers use the same application code under
`quill/apps/social`. The regression suite lives under `tests/unit/social`.

Keep the existing portable data directory, QUILLSOCIAL_DATA override and
credential identifiers. No account export or database conversion is needed.
Verify startup, saved accounts, keyboard navigation, speech and braille on
Windows before shipping.
