"""Text that goes into a menu label or a control label without being misread.

wx treats a single ``&`` in a label as "the next letter is the access key" and
swallows it from the displayed text. A *user's* words -- a file called
``R&D.txt``, a document titled "Smith & Sons", a station, a feed -- therefore
display wrongly ("RD.txt"), are spoken wrongly by a screen reader, and can steal
a mnemonic from a sibling. The cure is one rule, in one place: double the
ampersand. ``&&`` is a literal ampersand to wx and to the Alt-path pass in
``quill.ui.menu_routes`` (which leaves ``&&`` alone), so an escaped name also
carries exactly the mnemonic its row was given and no other.

Every label built from a name the person (or the network) supplied goes
through :func:`escape_mnemonic`. Never escape a whole label that also carries
the app's own ``&`` mnemonic: escape the name, then compose.
"""

from __future__ import annotations


def escape_mnemonic(text: str) -> str:
    """Double every ampersand so *text* shows literally and claims no access key."""
    return text.replace("&", "&&")


def _plain_letter(label: str) -> str:
    """The access-key letter one label claims (``&&`` is not one), upper-cased."""
    index = 0
    while True:
        index = label.find("&", index)
        if index < 0 or index + 1 >= len(label):
            return ""
        if label[index + 1] == "&":
            index += 2
            continue
        return label[index + 1].upper()


def _drop_key(label: str) -> str:
    """Remove the single-ampersand access key from *label*, keeping ``&&``."""
    out: list[str] = []
    index = 0
    while index < len(label):
        if label[index] == "&":
            if index + 1 < len(label) and label[index + 1] == "&":
                out.append("&&")
                index += 2
                continue
            index += 1
            continue
        out.append(label[index])
        index += 1
    return "".join(out)


def _rekey(plain: str, taken: set[str]) -> str:
    """Put an access key on a free letter of *plain*, preferring word initials."""
    initials = [
        i for i, c in enumerate(plain) if c.isalnum() and (i == 0 or not plain[i - 1].isalnum())
    ]
    others = [i for i, c in enumerate(plain) if c.isalnum() and i not in initials]
    for i in [*initials, *others]:
        if plain[i].upper() not in taken:
            return plain[:i] + "&" + plain[i:]
    return plain


def unique_access_keys(labels: list[str]) -> list[str]:
    """Return *labels* with no access key claimed twice, in one menu.

    The first claimant keeps its key. A later one moves to a free letter of its
    own text (a word initial before any other letter) and gives its key up
    altogether when it has none -- a duplicate advertises a key that may not
    work, silence only costs the arrow keys. Separators (empty labels) and a
    trailing ``\\tAccelerator`` are left alone.
    """
    taken = {_plain_letter(label.partition("\t")[0]) for label in labels}
    taken.discard("")
    seen: set[str] = set()
    out: list[str] = []
    for label in labels:
        title, tab, accel = label.partition("\t")
        letter = _plain_letter(title)
        if letter and letter in seen:
            title = _rekey(_drop_key(title), taken)
            letter = _plain_letter(title)
            taken.add(letter)
        if letter:
            seen.add(letter)
        out.append(title + tab + accel)
    return out


def literal_keyed_labels(names: list[str]) -> list[str]:
    """Menu labels for user/data-supplied *names*: literal text, one unique key each.

    A name is shown exactly as written (``&`` doubled), and gets an access key on
    its first letter, moving to a free letter when an earlier name took it.
    """
    keyed = [
        "&" + escape_mnemonic(name) if name[:1].isalnum() else escape_mnemonic(name)
        for name in names
    ]
    return unique_access_keys(keyed)
