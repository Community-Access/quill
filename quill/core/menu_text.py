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
