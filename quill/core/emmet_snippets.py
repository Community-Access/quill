"""Canned accessibility / boilerplate snippets for Emmet expansion.

Checked before grammar parsing by :mod:`quill.core.emmet` (``!``, ``!a11y``,
``skiplink``, ``form:a11y``, ``table:a11y``). Pure data, kept apart so the
parser module stays under its size budget.
"""

from __future__ import annotations

SNIPPETS: dict[str, str] = {
    "!": (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '  <meta charset="UTF-8">\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        "  <title></title>\n"
        "</head>\n"
        "<body>\n\n"
        "</body>\n"
        "</html>"
    ),
    "!a11y": (
        "<!DOCTYPE html>\n"
        '<html lang="en">\n'
        "<head>\n"
        '  <meta charset="UTF-8">\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        "  <title></title>\n"
        "</head>\n"
        "<body>\n"
        '  <a class="skip-link" href="#main-content">Skip to main content</a>\n'
        "  <header>\n"
        "  </header>\n"
        '  <main id="main-content">\n'
        "  </main>\n"
        "  <footer>\n"
        "  </footer>\n"
        "</body>\n"
        "</html>"
    ),
    "skiplink": (
        '<a class="skip-link" href="#main-content">Skip to main content</a>\n'
        '<main id="main-content">\n'
        "</main>"
    ),
    "form:a11y": (
        "<form>\n"
        "  <fieldset>\n"
        "    <legend></legend>\n"
        '    <label for="field1"></label>\n'
        '    <input type="text" id="field1" name="field1">\n'
        "  </fieldset>\n"
        '  <button type="submit">Submit</button>\n'
        "</form>"
    ),
    "table:a11y": (
        "<table>\n"
        "  <caption></caption>\n"
        "  <thead>\n"
        "    <tr>\n"
        '      <th scope="col"></th>\n'
        '      <th scope="col"></th>\n'
        "    </tr>\n"
        "  </thead>\n"
        "  <tbody>\n"
        "    <tr>\n"
        "      <td></td>\n"
        "      <td></td>\n"
        "    </tr>\n"
        "  </tbody>\n"
        "</table>"
    ),
}
