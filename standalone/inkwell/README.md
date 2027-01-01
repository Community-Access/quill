# Quill Inkwell

Type a short word and a space, and Quill Inkwell types what you saved: an address,
a signature, a whole paragraph. It works in every Windows program, it is free, and
it is made for people who use a screen reader.

- Type `btw` and a space to try it. Press **Backspace** straight away to take an
  expansion back.
- QUILL's editor uses the same abbreviations. Add one in either app.
- Templates can ask you questions and fill in dates.
- Tools spell check, count or change the case of text you select in any program.
- A clipboard history and AI help are there if you want them. Both start off.
- It never expands in password managers or Windows sign-in prompts.

Version 1.0.0 is the first release and has not been published yet. When it is, get
it from the [QUILL download page](https://www.quillforall.org). There is an
installer and a portable zip, and nothing downloads on first use.

- [User guide](docs/userguide.md)
- [What's new](docs/whats-new-1.0.0.md)
- [Release notes](docs/release-notes-1.0.md)
- [Community libraries](docs/inkwell-community-libraries.md)
- [Key card](docs/key-card.md)
- [Changelog](docs/CHANGELOG.md)

For help, write to **support@community-access.org**.

## Keys in Inkwell's window

| Action | Keys |
| --- | --- |
| Manage abbreviations | Ctrl+M |
| Quick Insert | Ctrl+K |
| New abbreviation from the clipboard | Ctrl+Shift+N |
| Turn expansion on or off | Ctrl+Shift+E |
| Test expansion in the field you were in | Ctrl+T |
| Preferences | Ctrl+, |
| Minimize to the tray | Ctrl+W |

Keys that work from any program are yours to choose, on the Keys page of
Preferences. There are none at first.

## Privacy

Inkwell watches typing so that it can recognise an abbreviation. What that means
exactly, and what it refuses to do, is written out in full in
[docs/userguide.md](docs/userguide.md#privacy) and enforced in code:

- At most 64 characters are held, in memory only.
- Expansion writes nothing to disk, logs nothing and sends nothing. The optional
  Suggestions feature, off at first, keeps what it learns encrypted on your computer.
- The buffer is cleared on every expansion, on Escape, on any navigation or
  editing key, whenever focus moves to another window, and whenever expansion is
  paused.
- Nothing is ever decided from the *content* of what you typed. The check that
  suppresses expansion looks only at which window has focus.
- `QUILL_SAFE_MODE=1` disables the keyboard hook entirely.

## Building

From the QUILL checkout root, with its virtual environment active:

```
pwsh standalone/inkwell/scripts/build_release.ps1
```

Artifacts land in `standalone/inkwell/dist/`: the app folder, the portable zip,
and the setup installer.

## Licence

MIT. Free, for everyone, permanently.
