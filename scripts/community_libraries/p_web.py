from framework import Pack

markdown = Pack(
    key="markdown-extras",
    name="Markdown extras",
    description="Task lists, footnotes, alerts, collapsed sections, front matter and more, beyond the built-in Markdown library.",
    who="People writing on GitHub, in documentation, or in any Markdown editor.",
    convention="`;md` and a short word: `;mdtask`, `;mdalertnote`.",
    intro=(
        "This pack adds to Inkwell's built-in Markdown library (links, headings 1 to 4, bold, "
        "italic, code, lists, tables and quotations) and repeats none of it. GitHub alerts and "
        "task lists are GitHub Flavored Markdown; most other Markdown programs show them too."
    ),
    groups=[
        (
            "Lists and text",
            [
                (";mdtask", "- [ ] ${cursor}", "An unchecked task-list item."),
                (";mddone", "- [x] ${cursor}", "A checked task-list item."),
                (";mdstrike", "~~${cursor}~~", "Strikethrough."),
                (";mdh5", "##### ${field:Heading}", "Heading, level 5."),
                (";mdh6", "###### ${field:Heading}", "Heading, level 6."),
                (";mdkbd", "<kbd>${cursor}</kbd>", "A key name, such as Ctrl+C, on GitHub."),
                (";mdcomment", "<!-- ${cursor} -->", "A comment that does not show."),
                (";mdmath", "$${cursor}$", "Inline math on GitHub."),
            ],
        ),
        (
            "Links and notes",
            [
                (";mdauto", "<${field:Address=https://}>", "A bare link."),
                (
                    ";mdlinkref",
                    "[${field:Link text}][${field:Reference name}]",
                    "A reference-style link.",
                ),
                (
                    ";mdlinkdef",
                    "[${field:Reference name}]: ${field:Address=https://}",
                    "The address for a reference-style link.",
                ),
                (
                    ";mdanchor",
                    "[${field:Link text}](#${field:Heading anchor, such as getting-started})",
                    "A link to a heading on the same page.",
                ),
                (";mdnoteref", "[^${field:Note number=1}]", "A footnote marker."),
                (
                    ";mdnotetext",
                    "[^${field:Note number=1}]: ${field:Footnote text}",
                    "The footnote itself.",
                ),
            ],
        ),
        (
            "Blocks",
            [
                (
                    ";mddetails",
                    "<details>\n<summary>${field:Summary}</summary>\n\n${cursor}\n\n</details>",
                    "A collapsed section.",
                ),
                (
                    ";mdtable2",
                    "| ${field:First column} | ${field:Second column} |\n| --- | --- |\n| ${cursor} |  |",
                    "A two-column table.",
                ),
                (
                    ";mdfront",
                    "---\ntitle: ${field:Title}\ndate: ${date:yyyy-MM-dd}\n---\n\n",
                    "Front matter with today's date.",
                ),
            ],
        ),
        (
            "GitHub alerts",
            [
                (";mdalertnote", "> [!NOTE]\n> ${cursor}", "Note alert."),
                (";mdalerttip", "> [!TIP]\n> ${cursor}", "Tip alert."),
                (";mdalertimportant", "> [!IMPORTANT]\n> ${cursor}", "Important alert."),
                (";mdalertwarning", "> [!WARNING]\n> ${cursor}", "Warning alert."),
                (";mdalertcaution", "> [!CAUTION]\n> ${cursor}", "Caution alert."),
            ],
        ),
    ],
)

html = Pack(
    key="accessible-html",
    name="Accessible HTML snippets",
    description="Accessible patterns for web pages: a page skeleton, skip link, labelled fields, fieldsets, dialogs, live regions and captions.",
    who="Web developers, content authors and accessibility trainers.",
    convention="`;ht` and a short word: `;htdoc`, `;htlabel`.",
    intro=(
        "These add to the built-in HTML library (links, headings, lists, tables, emphasis) and do "
        "not repeat it. Each snippet uses native elements first, and ARIA only where HTML has no "
        "element for the job. Where a snippet asks for an id twice, the same answer fills both, "
        "so the label and its field always match."
    ),
    groups=[
        (
            "Page structure",
            [
                (
                    ";htdoc",
                    '<!DOCTYPE html>\n<html lang="${field:Language=en}">\n<head>\n  <meta charset="utf-8">\n  <meta name="viewport" content="width=device-width, initial-scale=1">\n  <title>${field:Page title}</title>\n</head>\n<body>\n  <a class="skip-link" href="#main-content">Skip to main content</a>\n  <main id="main-content" tabindex="-1">\n    <h1>${field:Page title}</h1>\n    ${cursor}\n  </main>\n</body>\n</html>',
                    "A whole page: language, title, skip link and main.",
                ),
                (
                    ";htskip",
                    '<a class="skip-link" href="#main-content">Skip to main content</a>',
                    "Skip link; pair it with ;htmain, which focus can land on.",
                ),
                (
                    ";htmain",
                    '<main id="main-content" tabindex="-1">\n${cursor}\n</main>',
                    'Main landmark and skip-link target; tabindex="-1" lets focus land without adding a tab stop.',
                ),
                (
                    ";htnav",
                    '<nav aria-label="${field:Navigation name=Main}">\n  <ul>\n    <li><a href="${field:First address}">${field:First link}</a></li>\n    ${cursor}\n  </ul>\n</nav>',
                    "Named navigation landmark.",
                ),
                (
                    ";htlang",
                    '<span lang="${field:Language code, such as fr}">${cursor}</span>',
                    "A phrase in another language.",
                ),
            ],
        ),
        (
            "Controls",
            [
                (
                    ";htbutton",
                    '<button type="button">${field:Button text}</button>',
                    "A real button.",
                ),
                (
                    ";hticonbtn",
                    '<button type="button" aria-label="${field:What it does}">\n  <svg aria-hidden="true" focusable="false">${cursor}</svg>\n</button>',
                    "Icon-only button with an accessible name.",
                ),
                (
                    ";htexpand",
                    '<button type="button" aria-expanded="false" aria-controls="${field:Panel id}">${field:Button text}</button>\n<div id="${field:Panel id}" hidden>\n  ${cursor}\n</div>',
                    "Show and hide; script toggles aria-expanded and hidden.",
                ),
                (
                    ";htdetails",
                    "<details>\n  <summary>${field:Summary}</summary>\n  ${cursor}\n</details>",
                    "Native disclosure, no script needed.",
                ),
                (
                    ";htdialog",
                    '<dialog aria-labelledby="${field:Heading id=dialog-title}">\n  <h2 id="${field:Heading id=dialog-title}">${field:Dialog title}</h2>\n  ${cursor}\n  <form method="dialog"><button>Close</button></form>\n</dialog>',
                    "Native dialog; open it with showModal().",
                ),
                (
                    ";htnewtab",
                    '<a href="${field:Address=https://}" target="_blank" rel="noopener">${field:Link text} (opens in a new tab)</a>',
                    "A link that warns it opens a new tab.",
                ),
            ],
        ),
        (
            "Forms",
            [
                (
                    ";htlabel",
                    '<label for="${field:Field id}">${field:Label}</label>\n<input id="${field:Field id}" type="${choice:Type|text|email|tel|number|password|search|url|date}" autocomplete="${field:Autocomplete=off}">',
                    "Labelled input.",
                ),
                (
                    ";htrequired",
                    '<label for="${field:Field id}">${field:Label} (required)</label>\n<input id="${field:Field id}" required aria-describedby="${field:Field id}-hint">\n<p id="${field:Field id}-hint">${field:Hint}</p>',
                    "Required field with a hint.",
                ),
                (
                    ";hterror",
                    '<input id="${field:Field id}" aria-invalid="true" aria-describedby="${field:Field id}-error">\n<p id="${field:Field id}-error">${field:Error message}</p>',
                    "A field in error, with its message connected.",
                ),
                (
                    ";htfieldset",
                    '<fieldset>\n  <legend>${field:Question}</legend>\n  <input type="radio" id="${field:First id}" name="${field:Group name}" value="${field:First value}">\n  <label for="${field:First id}">${field:First label}</label>\n  ${cursor}\n</fieldset>',
                    "Radio group with a legend.",
                ),
                (
                    ";htcheckbox",
                    '<input type="checkbox" id="${field:Id}">\n<label for="${field:Id}">${field:Label}</label>',
                    "Labelled check box.",
                ),
                (
                    ";htselect",
                    '<label for="${field:Id}">${field:Label}</label>\n<select id="${field:Id}">\n  <option value="">${field:First option}</option>\n  ${cursor}\n</select>',
                    "Labelled select.",
                ),
                (
                    ";httextarea",
                    '<label for="${field:Id}">${field:Label}</label>\n<textarea id="${field:Id}" rows="${field:Rows=4}"></textarea>',
                    "Labelled text area.",
                ),
            ],
        ),
        (
            "Images, media and tables",
            [
                (
                    ";htfigure",
                    '<figure>\n  <img src="${field:Picture address}" alt="${field:Alt text}">\n  <figcaption>${field:Caption}</figcaption>\n</figure>',
                    "Picture with a caption.",
                ),
                (
                    ";htdecor",
                    '<img src="${field:Picture address}" alt="">',
                    "Decorative picture: empty alt.",
                ),
                (
                    ";htiframe",
                    '<iframe src="${field:Address=https://}" title="${field:What it shows}"></iframe>',
                    "Frame with a title.",
                ),
                (
                    ";htvideo",
                    '<video controls>\n  <source src="${field:Video address}" type="video/mp4">\n  <track kind="captions" src="${field:Captions address}" srclang="${field:Language=en}" label="${field:Caption label=English}" default>\n</video>',
                    "Video with a captions track.",
                ),
                (";htthcol", '<th scope="col">${cursor}</th>', "Column header cell."),
                (";htthrow", '<th scope="row">${cursor}</th>', "Row header cell."),
            ],
        ),
        (
            "Announcements and text",
            [
                (
                    ";htstatus",
                    '<div role="status">${cursor}</div>',
                    "Polite live region for status messages.",
                ),
                (
                    ";htalert",
                    '<div role="alert">${cursor}</div>',
                    "Assertive live region, for errors only.",
                ),
                (
                    ";htsronly",
                    '<span class="visually-hidden">${cursor}</span>',
                    "Text for screen readers only (needs the CSS below).",
                ),
                (
                    ";htabbr",
                    '<abbr title="${field:Full form}">${field:Abbreviation}</abbr>',
                    "An abbreviation with its full form.",
                ),
                (
                    ";httime",
                    '<time datetime="${date:yyyy-MM-dd}">${date}</time>',
                    "Today's date, machine-readable.",
                ),
            ],
        ),
        (
            "CSS",
            [
                (
                    ";htsrcss",
                    ".visually-hidden {\n  position: absolute;\n  width: 1px;\n  height: 1px;\n  padding: 0;\n  margin: -1px;\n  overflow: hidden;\n  clip: rect(0, 0, 0, 0);\n  white-space: nowrap;\n  border: 0;\n}",
                    "Hide text visually but keep it for screen readers.",
                ),
                (
                    ";htfocuscss",
                    ":focus-visible {\n  outline: 3px solid ${field:Color=#1a5fb4};\n  outline-offset: 2px;\n}",
                    "A clear focus outline.",
                ),
                (
                    ";htmotioncss",
                    "@media (prefers-reduced-motion: reduce) {\n  *, *::before, *::after {\n    animation-duration: 0.01ms !important;\n    animation-iteration-count: 1 !important;\n    transition-duration: 0.01ms !important;\n    scroll-behavior: auto !important;\n  }\n}",
                    "Respect the reduce-motion setting.",
                ),
            ],
        ),
    ],
    notes=(
        '- `;htalert` is for errors only: role="alert" interrupts, so ordinary updates belong in `;htstatus`.\n'
        "- `;htexpand` needs a few lines of script to toggle aria-expanded and hidden; `;htdetails` needs none and is usually the better choice."
    ),
)

review = Pack(
    key="code-review",
    name="Code review and GitHub comments",
    description="Review comment labels, common review replies, closing keywords, trailers, and pull request and bug report templates.",
    who="Developers, reviewers, maintainers and accessibility testers who file issues.",
    convention="`;rv` and a short word: `;rvnit`, `;rvfixes`.",
    intro=(
        "The labels follow Conventional Comments (conventionalcomments.org): a bold label, an "
        'optional decoration in brackets, then the comment, such as "**nitpick '
        '(non-blocking):** ". The templates use Markdown, which GitHub shows formatted.'
    ),
    groups=[
        (
            "Comment labels",
            [
                (";rvpraise", "**praise:** ${cursor}", "Something done well."),
                (";rvnit", "**nitpick (non-blocking):** ${cursor}", "A small preference."),
                (";rvsuggest", "**suggestion:** ${cursor}", "A proposed change."),
                (";rvissue", "**issue:** ${cursor}", "A problem to fix."),
                (";rvblocking", "**issue (blocking):** ${cursor}", "Must be fixed before merging."),
                (";rvquestion", "**question:** ${cursor}", "Asking, not requesting."),
                (";rvthought", "**thought:** ${cursor}", "An idea, not a request."),
                (";rvtodo", "**todo:** ${cursor}", "A small necessary change."),
                (
                    ";rvchore",
                    "**chore:** ${cursor}",
                    "A task before merging, such as updating docs.",
                ),
                (";rvnote", "**note:** ${cursor}", "Information only."),
                (";rvtypo", "**typo:** ${cursor}", "A spelling mistake."),
            ],
        ),
        (
            "Replies",
            [
                (";rvlgtm", "Looks good to me.", "Approval."),
                (";rvthanks", "Thank you for the review.", "Thanks a reviewer."),
                (";rvaddressed", "Addressed in ${field:Commit}.", "Point to the fixing commit."),
                (
                    ";rvwhy",
                    "Could you say a little about why this approach? I want to make sure I understand it.",
                    "Ask for reasoning.",
                ),
                (";rvtest", "Could you add a test that covers this case?", "Ask for a test."),
                (
                    ";rvsplit",
                    "This pull request does several things. Could it be split, so each part can be reviewed on its own?",
                    "Ask to split.",
                ),
                (
                    ";rvfollow",
                    "Happy to take this as a follow-up issue, so it does not hold up this pull request.",
                    "Defer to later.",
                ),
                (
                    ";rvrebase",
                    "Could you rebase on the latest main? There are conflicts in ${field:Files}.",
                    "Ask for a rebase.",
                ),
                (
                    ";rvci",
                    "CI is failing on ${field:Job}. The log says: ${cursor}",
                    "Report a CI failure.",
                ),
                (";rvchange", "```suggestion\n${cursor}\n```", "A GitHub suggested-change block."),
            ],
        ),
        (
            "Accessibility review",
            [
                (
                    ";rvsr",
                    "Tested with a screen reader: ${field:Screen reader and version} on ${field:Browser or app and version}. ${cursor}",
                    "How you tested.",
                ),
                (
                    ";rvname",
                    "This control has no accessible name, so a screen reader announces only its role. Could it have a visible label, or an aria-label?",
                    "Missing accessible name.",
                ),
                (
                    ";rvkbd",
                    'I could not reach this with the keyboard alone. Could it be a native button, or have tabindex="0" and Enter and Space handlers?',
                    "Not keyboard reachable.",
                ),
                (
                    ";rvannounce",
                    'When this updates, nothing is announced to a screen reader. A role="status" region would announce it without moving focus.',
                    "Silent update.",
                ),
            ],
        ),
        (
            "Keywords and trailers",
            [
                (
                    ";rvfixes",
                    "Fixes #${field:Issue number}",
                    "Closes the issue when merged to the default branch.",
                ),
                (";rvcloses", "Closes #${field:Issue number}", "Same effect as Fixes."),
                (";rvrefs", "Refs #${field:Issue number}", "Mentions without closing."),
                (
                    ";rvcoauthor",
                    "Co-authored-by: ${field:Name} <${field:Email}>",
                    "Credit a co-author in a commit.",
                ),
                (
                    ";rvsignoff",
                    "Signed-off-by: ${field:Your name; remember} <${field:Your email; remember}>",
                    "Developer Certificate of Origin sign-off.",
                ),
            ],
        ),
        (
            "Templates",
            [
                (
                    ";rvprbody",
                    "## Summary\n\n${area:What this changes and why}\n\n## Testing\n\n${area:How it was tested}\n\n## Accessibility\n\n- [ ] Keyboard only\n- [ ] Screen reader: ${field:Screen reader and version}\n- [ ] Zoom to 200 percent\n\nFixes #${field:Issue number}\n",
                    "Pull request description.",
                ),
                (
                    ";rvbug",
                    "## What happens\n\n${area:What happens}\n\n## Steps to reproduce\n\n1. ${cursor}\n\n## What I expected\n\n\n## Environment\n\n- Operating system: \n- Version: \n- Assistive technology and version: \n",
                    "Bug report.",
                ),
                (
                    ";rvfeature",
                    "## The problem\n\n${area:What is hard or impossible today}\n\n## What would help\n\n${area:What you would like}\n\n## Who it helps\n\n${cursor}\n",
                    "Feature request.",
                ),
            ],
        ),
    ],
    notes=(
        "- GitHub's closing keywords (close, closes, closed, fix, fixes, fixed, resolve, resolves, resolved) work in a pull request description or a commit message; Refs is a convention, not a keyword.\n"
        "- The code is `;rv` rather than `;gh` because `;ghs` is the Ghanaian cedi in the Currency pack."
    ),
)

PACKS = [markdown, html, review]
