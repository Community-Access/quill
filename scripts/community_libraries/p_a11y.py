from framework import Pack

terms = Pack(
    key="accessibility-terms",
    name="Accessibility and assistive technology terms",
    description="Accessibility laws, standards, organizations and assistive technology terms, spelled out with their acronyms.",
    who="Accessibility professionals, assistive technology users and trainers, teachers, and anyone writing about disability.",
    convention="`;ax` and the acronym or a short word: `;axaria`, `;axvpat`.",
    intro=(
        "Most entries type the full name with the acronym after it in brackets, which is the "
        "usual style for the first time a term appears in a document."
    ),
    groups=[
        (
            "Standards and guidelines",
            [
                (";axa11y", "accessibility (a11y)", '"a11y" is a numeronym: a, 11 letters, y.'),
                (
                    ";axwcag",
                    "Web Content Accessibility Guidelines (WCAG) 2.2",
                    "Current W3C Recommendation (October 2023).",
                ),
                (";axaria", "Accessible Rich Internet Applications (ARIA)", "WAI-ARIA."),
                (";axwai", "Web Accessibility Initiative (WAI)", "Part of the W3C."),
                (";axw3c", "World Wide Web Consortium (W3C)", ""),
                (";axatag", "Authoring Tool Accessibility Guidelines (ATAG)", ""),
                (";axuaag", "User Agent Accessibility Guidelines (UAAG)", ""),
                (
                    ";axen549",
                    "EN 301 549",
                    "The European accessibility standard for ICT products and services.",
                ),
                (";axpdfua", "PDF/UA (ISO 14289)", "PDF/Universal Accessibility."),
                (
                    ";axdaisy",
                    "Digital Accessible Information System (DAISY)",
                    "Accessible talking-book format and consortium.",
                ),
                (";axacr", "Accessibility Conformance Report (ACR)", "The completed report."),
                (
                    ";axvpat",
                    "Voluntary Product Accessibility Template (VPAT)",
                    "The template an ACR is written on.",
                ),
            ],
        ),
        (
            "Laws and treaties",
            [
                (
                    ";ax508",
                    "Section 508 of the Rehabilitation Act",
                    "US federal ICT accessibility.",
                ),
                (
                    ";ax504",
                    "Section 504 of the Rehabilitation Act",
                    "US: programs receiving federal funds.",
                ),
                (";axada", "Americans with Disabilities Act (ADA)", "US."),
                (
                    ";axidea",
                    "Individuals with Disabilities Education Act (IDEA)",
                    "US special education law.",
                ),
                (";axeaa", "European Accessibility Act (EAA)", "EU; applies from June 28, 2025."),
                (
                    ";axaoda",
                    "Accessibility for Ontarians with Disabilities Act (AODA)",
                    "Ontario, Canada.",
                ),
                (
                    ";axcrpd",
                    "United Nations Convention on the Rights of Persons with Disabilities (CRPD)",
                    "",
                ),
                (
                    ";axmarrakesh",
                    "Marrakesh Treaty to Facilitate Access to Published Works for Persons Who Are Blind, Visually Impaired, or Otherwise Print Disabled",
                    "The full title of the Marrakesh Treaty (2013).",
                ),
            ],
        ),
        (
            "Organizations and services",
            [
                (
                    ";axnls",
                    "National Library Service for the Blind and Print Disabled (NLS)",
                    "Library of Congress, US. The name since 2019.",
                ),
                (";axbard", "Braille and Audio Reading Download (BARD)", "NLS download service."),
                (";axiep", "Individualized Education Program (IEP)", "US school plan under IDEA."),
                (
                    ";axcart",
                    "Communication Access Realtime Translation (CART)",
                    "Live captioning by a person.",
                ),
                (";axasl", "American Sign Language (ASL)", ""),
                (";axbsl", "British Sign Language (BSL)", ""),
                (";axudl", "Universal Design for Learning (UDL)", ""),
                (
                    ";axuniversal",
                    "universal design",
                    "Design usable by everyone without adaptation.",
                ),
            ],
        ),
        (
            "Assistive technology",
            [
                (";axassistive", "assistive technology (AT)", ""),
                (";axsr", "screen reader", ""),
                (";axmagnifier", "screen magnification software", ""),
                (";axbd", "refreshable braille display", ""),
                (
                    ";axvideomag",
                    "video magnifier (also called a CCTV)",
                    "Desktop or handheld camera magnifier.",
                ),
                (";axocr", "optical character recognition (OCR)", ""),
                (";axtts", "text-to-speech (TTS)", ""),
                (";axstt", "speech recognition (speech-to-text)", ""),
                (";axaac", "augmentative and alternative communication (AAC)", ""),
                (";axswitch", "switch access", "Control with one or two switches."),
                (";axeyegaze", "eye-gaze system", "Control by where the eyes look."),
            ],
        ),
        (
            "How assistive technology works",
            [
                (
                    ";axbrowse",
                    "browse mode (also called virtual cursor or reading mode)",
                    "Screen-reader mode for reading a page.",
                ),
                (
                    ";axformsmode",
                    "focus mode (also called forms mode)",
                    "Screen-reader mode for typing into controls.",
                ),
                (";axname", "accessible name", "What assistive technology calls a control."),
                (";axdesc", "accessible description", "Extra information after the name."),
                (
                    ";axtree",
                    "accessibility tree",
                    "What the browser or app exposes to assistive technology.",
                ),
                (";axuia", "Microsoft UI Automation (UIA)", "Windows accessibility API."),
                (
                    ";axmsaa",
                    "Microsoft Active Accessibility (MSAA)",
                    "Older Windows accessibility API.",
                ),
                (";axia2", "IAccessible2", "Accessibility API used by browsers on Windows."),
                (";axlandmark", "landmark region", "Main, navigation, banner and so on."),
                (";axlive", "live region", "Content a screen reader announces when it changes."),
                (";axfocusring", "visible focus indicator", ""),
                (";axskip", "skip link", '"Skip to main content".'),
                (";axalt", "alternative text (alt text)", ""),
                (";axcontrast", "contrast ratio", "Such as 4.5:1."),
                (";axtrap", "keyboard trap", ""),
                (
                    ";axthemes",
                    "contrast themes (formerly high contrast mode)",
                    "Windows 11 naming.",
                ),
            ],
        ),
        (
            "Language about disability",
            [
                (";axpwd", "people with disabilities", ""),
                (";axpfl", "person-first language", '"A person who is blind".'),
                (
                    ";axifl",
                    "identity-first language",
                    '"A blind person"; preferred by many blind people.',
                ),
                (";axblv", "blind and low vision (BLV)", ""),
                (
                    ";axdhh",
                    "Deaf and hard of hearing (DHH)",
                    "Capital D Deaf refers to Deaf culture.",
                ),
                (";axprintdis", "print disability", "Unable to read standard print."),
            ],
        ),
    ],
)
for _, rows in terms.groups:
    for i, (t, e, n) in enumerate(rows):
        if not n:
            rows[i] = (t, e, "Spelled out.")

WCAG = """1101|Non-text Content|A|Text alternatives for images and other non-text content.
1201|Audio-only and Video-only (Prerecorded)|A|A transcript or audio track.
1202|Captions (Prerecorded)|A|Captions for recorded video.
1203|Audio Description or Media Alternative (Prerecorded)|A|Description or full text alternative.
1204|Captions (Live)|AA|Captions for live video.
1205|Audio Description (Prerecorded)|AA|Audio description for recorded video.
1206|Sign Language (Prerecorded)|AAA|Sign language interpretation.
1207|Extended Audio Description (Prerecorded)|AAA|Video pauses for description.
1208|Media Alternative (Prerecorded)|AAA|A full text alternative for video.
1209|Audio-only (Live)|AAA|A text alternative for live audio.
1301|Info and Relationships|A|Structure in the code: headings, lists, tables, labels.
1302|Meaningful Sequence|A|Reading order makes sense.
1303|Sensory Characteristics|A|Instructions do not rely on shape, place or sound alone.
1304|Orientation|AA|Works in portrait and landscape.
1305|Identify Input Purpose|AA|Form fields about the user say what they are for (autocomplete).
1306|Identify Purpose|AAA|The purpose of regions and icons can be determined.
1401|Use of Color|A|Color is not the only way information is shown.
1402|Audio Control|A|Audio that plays over 3 seconds can be stopped.
1403|Contrast (Minimum)|AA|Text 4.5:1; large text 3:1.
1404|Resize Text|AA|Text resizes to 200 percent.
1405|Images of Text|AA|Real text, not pictures of it.
1406|Contrast (Enhanced)|AAA|Text 7:1; large text 4.5:1.
1407|Low or No Background Audio|AAA|Speech stands out from background sound.
1408|Visual Presentation|AAA|Control over text blocks: width, spacing, colors.
1409|Images of Text (No Exception)|AAA|Pictures of text only for decoration or logos.
1410|Reflow|AA|No two-way scrolling at 320 CSS pixels wide.
1411|Non-text Contrast|AA|Controls and graphics 3:1.
1412|Text Spacing|AA|Nothing lost when spacing is increased.
1413|Content on Hover or Focus|AA|Pop-ups can be dismissed, hovered and stay put.
2101|Keyboard|A|Everything works from the keyboard.
2102|No Keyboard Trap|A|Focus can always move away.
2103|Keyboard (No Exception)|AAA|Everything works from the keyboard, without exception.
2104|Character Key Shortcuts|A|Single-key shortcuts can be turned off or remapped.
2201|Timing Adjustable|A|Time limits can be turned off, adjusted or extended.
2202|Pause, Stop, Hide|A|Moving or updating content can be paused.
2203|No Timing|AAA|No time limits.
2204|Interruptions|AAA|Interruptions can be postponed.
2205|Re-authenticating|AAA|No data lost when a session expires.
2206|Timeouts|AAA|Users are warned of data-losing inactivity.
2301|Three Flashes or Below Threshold|A|Nothing flashes more than three times a second.
2302|Three Flashes|AAA|Nothing flashes more than three times a second, at all.
2303|Animation from Interactions|AAA|Motion animation can be turned off.
2401|Bypass Blocks|A|A way to skip repeated content.
2402|Page Titled|A|Pages have descriptive titles.
2403|Focus Order|A|Focus moves in a meaningful order.
2404|Link Purpose (In Context)|A|Link text, with its context, says where it goes.
2405|Multiple Ways|AA|More than one way to find a page.
2406|Headings and Labels|AA|Headings and labels describe their topic.
2407|Focus Visible|AA|The keyboard focus can be seen.
2408|Location|AAA|Users know where they are in a set of pages.
2409|Link Purpose (Link Only)|AAA|Link text alone says where it goes.
2410|Section Headings|AAA|Sections have headings.
2411|Focus Not Obscured (Minimum)|AA|The focused item is not entirely hidden. New in 2.2.
2412|Focus Not Obscured (Enhanced)|AAA|No part of the focused item is hidden. New in 2.2.
2413|Focus Appearance|AAA|The focus indicator is large and has contrast. New in 2.2.
2501|Pointer Gestures|A|Multipoint or path gestures have a single-pointer alternative.
2502|Pointer Cancellation|A|Actions fire on release, or can be undone.
2503|Label in Name|A|The accessible name contains the visible label.
2504|Motion Actuation|A|Shaking or tilting has an alternative and can be turned off.
2505|Target Size (Enhanced)|AAA|Targets at least 44 by 44 CSS pixels.
2506|Concurrent Input Mechanisms|AAA|Users can switch between input methods.
2507|Dragging Movements|AA|Dragging has a single-pointer alternative. New in 2.2.
2508|Target Size (Minimum)|AA|Targets at least 24 by 24 CSS pixels, or spaced. New in 2.2.
3101|Language of Page|A|The page's language is set.
3102|Language of Parts|AA|Changes of language are marked.
3103|Unusual Words|AAA|Definitions for jargon and idioms.
3104|Abbreviations|AAA|Abbreviations can be expanded.
3105|Reading Level|AAA|A simpler version when text is above lower secondary level.
3106|Pronunciation|AAA|Pronunciation given where meaning depends on it.
3201|On Focus|A|Focus alone does not change the context.
3202|On Input|A|Changing a setting does not change the context unexpectedly.
3203|Consistent Navigation|AA|Repeated navigation stays in the same order.
3204|Consistent Identification|AA|The same function has the same name.
3205|Change on Request|AAA|Context changes only when the user asks.
3206|Consistent Help|A|Help is in the same place on each page. New in 2.2.
3301|Error Identification|A|Errors are described in text.
3302|Labels or Instructions|A|Inputs have labels or instructions.
3303|Error Suggestion|AA|Suggestions for fixing errors are given.
3304|Error Prevention (Legal, Financial, Data)|AA|Submissions can be checked, corrected or reversed.
3305|Help|AAA|Context-sensitive help is available.
3306|Error Prevention (All)|AAA|Every submission can be checked, corrected or reversed.
3307|Redundant Entry|A|Information already given is not asked again. New in 2.2.
3308|Accessible Authentication (Minimum)|AA|No cognitive test to sign in, such as remembering a password without paste. New in 2.2.
3309|Accessible Authentication (Enhanced)|AAA|No cognitive test to sign in, with no object or image exceptions. New in 2.2.
4102|Name, Role, Value|A|Controls expose their name, role, state and value.
4103|Status Messages|AA|Status messages are announced without moving focus."""

wcag_rows = []
for line in WCAG.splitlines():
    num, title, level, note = line.split("|")
    dotted = f"{num[0]}.{num[1]}.{int(num[2:])}"
    wcag_rows.append((f";wc{num}", f"{dotted} {title} (Level {level})", f"Level {level}. {note}"))
by_principle = {"1": "Perceivable", "2": "Operable", "3": "Understandable", "4": "Robust"}
wcag_groups = [
    (f"Principle {p}, {name}", [r for r in wcag_rows if r[0][3] == p])
    for p, name in by_principle.items()
]
wcag_groups.append((
    "References",
    [
        (";wcaa", "WCAG 2.2 Level AA", "The usual conformance target."),
        (
            ";wcref",
            "WCAG 2.2 Success Criterion ${field:Number, such as 1.4.3} ${field:Name} (Level ${choice:Level|A|AA|AAA})",
            "Any criterion, asked for.",
        ),
        (
            ";wcfail",
            "Fails WCAG 2.2 Success Criterion ${field:Number, such as 1.4.3} ${field:Name}.",
            "A failure statement.",
        ),
        (
            ";wcunderstand",
            "Understanding WCAG 2.2: https://www.w3.org/WAI/WCAG22/Understanding/",
            "Address of the Understanding documents.",
        ),
        (
            ";wcquickref",
            "How to Meet WCAG (Quick Reference): https://www.w3.org/WAI/WCAG22/quickref/",
            "Address of the Quick Reference.",
        ),
    ],
))
wcag = Pack(
    key="wcag-22",
    name="WCAG 2.2 success criteria",
    description="Every WCAG 2.2 success criterion by number, with its exact name and level, for reports and tickets.",
    who="Accessibility auditors, developers, testers, product owners and anyone writing accessibility reports.",
    convention=(
        "`;wc` and four digits: the principle, the guideline, then the criterion number in two "
        "digits. So 1.4.3 is `;wc1403` and 1.4.10 is `;wc1410`. The two-digit ending keeps "
        "`;wc141` from being the start of 1.4.10 to 1.4.13."
    ),
    intro=(
        "All 86 success criteria of WCAG 2.2. The expansion is the number, the official name "
        'and the level, such as "1.4.3 Contrast (Minimum) (Level AA)". The note is a short '
        "plain summary, not the normative text. 4.1.1 Parsing is left out because WCAG 2.2 "
        "removed it as obsolete."
    ),
    groups=wcag_groups,
    notes=(
        "- Names and levels are from the W3C Recommendation of October 5, 2023 (WCAG 2.2). Two are "
        "worth checking against the source because they are easy to get wrong: 2.1.4 Character "
        "Key Shortcuts is Level A, and 3.2.6 Consistent Help and 3.3.7 Redundant Entry are Level A.\n"
        "- 1.4.10 Reflow's note says 320 CSS pixels, which is the width the criterion uses for "
        "vertical scrolling content."
    ),
)


def _finding(issue: str, sc: str, impact: str, fix: str) -> str:
    return (
        f"Issue: {issue}\nLocation: ${{field:Location}}\nWCAG: {sc}\n"
        f"Severity: ${{choice:Severity|High|Medium|Low|Critical}}\nImpact: {impact}\n"
        f"Recommendation: {fix}\n"
    )


FINDINGS = [
    (
        ";afnoalt",
        "An image that conveys information has no text alternative.",
        "1.1.1 Non-text Content (Level A)",
        "Screen reader users do not get the information in the image.",
        'Give the image alt text that conveys the same information. Use empty alt (alt="") only for decorative images.',
        "Missing alt text.",
    ),
    (
        ";afaltbad",
        'An image\'s alt text does not describe it (for example a file name or "image").',
        "1.1.1 Non-text Content (Level A)",
        "Screen reader users hear text that tells them nothing.",
        "Replace the alt text with a short description of what the image shows or does.",
        "Unhelpful alt text.",
    ),
    (
        ";afdecor",
        "A decorative image has alt text, so screen readers announce it.",
        "1.1.1 Non-text Content (Level A)",
        "Screen reader users hear clutter that adds nothing.",
        'Give decorative images an empty alt attribute (alt=""), or use CSS backgrounds.',
        "Decorative image announced.",
    ),
    (
        ";afcaptions",
        "A video with speech has no captions, or the captions are automatic and inaccurate.",
        "1.2.2 Captions (Prerecorded) (Level A)",
        "Deaf and hard of hearing users miss the spoken content.",
        "Provide accurate, synchronized captions, including speaker names and meaningful sounds.",
        "Missing captions.",
    ),
    (
        ";afheadings",
        "Text that looks like a heading is not marked up as one.",
        "1.3.1 Info and Relationships (Level A)",
        "Screen reader users cannot find sections by heading or understand the page's structure.",
        "Mark section titles as headings (h1 to h6) in a logical order.",
        "Visual headings not marked up.",
    ),
    (
        ";aftable",
        "A data table has no header cells marked up.",
        "1.3.1 Info and Relationships (Level A)",
        "Screen reader users hear values without knowing which row or column they belong to.",
        "Use th elements with scope for row and column headers, and add a caption.",
        "Table headers missing.",
    ),
    (
        ";aflabel",
        "A form field has no programmatic label.",
        "1.3.1 Info and Relationships (Level A); 4.1.2 Name, Role, Value (Level A)",
        "Screen reader users do not know what to type into the field.",
        "Associate a visible label with the field using a label element (for and id), or aria-labelledby.",
        "Unlabelled form field.",
    ),
    (
        ";afplaceholder",
        "A form field uses placeholder text as its only label.",
        "3.3.2 Labels or Instructions (Level A)",
        "The label disappears while typing, and some assistive technology does not read placeholders.",
        "Add a visible, persistent label associated with the field.",
        "Placeholder used as a label.",
    ),
    (
        ";afcolor",
        "Information is shown by color alone (for example required fields or errors in red).",
        "1.4.1 Use of Color (Level A)",
        "Users who cannot see or tell colors apart miss the information.",
        "Add text, an icon with a text alternative, or a pattern as well as color.",
        "Color alone.",
    ),
    (
        ";afcontrast",
        "Text does not have enough contrast with its background.",
        "1.4.3 Contrast (Minimum) (Level AA)",
        "Users with low vision or in bright light cannot read the text.",
        "Raise the contrast to at least 4.5:1 (3:1 for large text). Measured ratio: ${field:Measured ratio}.",
        "Low text contrast.",
    ),
    (
        ";afuicontrast",
        "A control's boundary, icon or focus indicator does not have enough contrast.",
        "1.4.11 Non-text Contrast (Level AA)",
        "Users with low vision cannot find or identify the control.",
        "Raise the contrast of the boundary, icon or indicator to at least 3:1 against adjacent colors.",
        "Low control contrast.",
    ),
    (
        ";afreflow",
        "At 400 percent zoom (320 CSS pixels wide), content requires horizontal scrolling or is cut off.",
        "1.4.10 Reflow (Level AA)",
        "Users who magnify must scroll in two directions, and may lose content.",
        "Use a responsive layout so content reflows into one column.",
        "Fails reflow.",
    ),
    (
        ";afhover",
        "Content that appears on hover or focus cannot be dismissed, or disappears when the pointer moves onto it.",
        "1.4.13 Content on Hover or Focus (Level AA)",
        "Magnifier users cannot read the pop-up, and it can cover other content.",
        "Let Escape dismiss it, keep it open while hovered, and keep it until the user moves away.",
        "Tooltip problems.",
    ),
    (
        ";afkeyboard",
        "A control cannot be reached or operated with the keyboard.",
        "2.1.1 Keyboard (Level A)",
        "Keyboard and screen reader users cannot use the feature.",
        'Use a native interactive element (button, link, input), or add tabindex="0" and keyboard handlers for Enter and Space.',
        "Not keyboard operable.",
    ),
    (
        ";aftrap",
        "Keyboard focus enters a component and cannot leave it.",
        "2.1.2 No Keyboard Trap (Level A)",
        "Keyboard users are stuck and must reload or leave the page.",
        "Make sure Tab, Shift+Tab and Escape can always move focus out.",
        "Keyboard trap.",
    ),
    (
        ";aftimeout",
        "A time limit ends the session without warning or a way to extend it.",
        "2.2.1 Timing Adjustable (Level A)",
        "Users who need more time lose their work.",
        "Warn before time runs out and allow at least 20 seconds to extend with a simple action.",
        "Time limit.",
    ),
    (
        ";afmotion",
        "Content moves, scrolls or auto-updates for more than five seconds with no way to pause it.",
        "2.2.2 Pause, Stop, Hide (Level A)",
        "Users with attention or reading difficulties, and screen reader users, are distracted or lose their place.",
        "Provide a pause or stop control, or stop the movement after five seconds.",
        "Auto-moving content.",
    ),
    (
        ";afskip",
        "There is no way to skip repeated navigation.",
        "2.4.1 Bypass Blocks (Level A)",
        "Keyboard users must tab through every link on every page.",
        "Add a skip link to the main content, and landmarks such as main and nav.",
        "No skip link.",
    ),
    (
        ";aftitle",
        "The page title is missing or does not describe the page.",
        "2.4.2 Page Titled (Level A)",
        "Screen reader users cannot tell pages or browser tabs apart.",
        "Give each page a unique title that starts with its own topic.",
        "Page title.",
    ),
    (
        ";aforder",
        "Focus moves in an order that does not match the visual or reading order.",
        "2.4.3 Focus Order (Level A)",
        "Keyboard users get lost and may miss content.",
        "Make the DOM order match the visual order, and avoid positive tabindex values.",
        "Focus order.",
    ),
    (
        ";aflink",
        'Link text does not say where the link goes (for example "click here" or "read more").',
        "2.4.4 Link Purpose (In Context) (Level A)",
        "Screen reader users browsing a list of links cannot tell them apart.",
        "Write link text that names the destination, or add context with aria-describedby or visually hidden text.",
        "Vague link text.",
    ),
    (
        ";affocus",
        "The keyboard focus indicator is not visible.",
        "2.4.7 Focus Visible (Level AA)",
        "Sighted keyboard users cannot tell where they are.",
        "Do not remove the outline; provide a clear focus style with enough contrast.",
        "Focus not visible.",
    ),
    (
        ";afobscured",
        "The focused element is hidden behind a sticky header, footer or banner.",
        "2.4.11 Focus Not Obscured (Minimum) (Level AA)",
        "Keyboard users cannot see what has focus.",
        "Use scroll-padding or reposition sticky content so the focused element stays visible.",
        "Focus obscured.",
    ),
    (
        ";afnamelabel",
        "A control's accessible name does not contain its visible label.",
        "2.5.3 Label in Name (Level A)",
        "Speech-input users cannot activate the control by saying what they see.",
        "Start the accessible name with the visible label text.",
        "Label not in name.",
    ),
    (
        ";aftarget",
        "A clickable target is smaller than 24 by 24 CSS pixels and too close to others.",
        "2.5.8 Target Size (Minimum) (Level AA)",
        "Users with tremors or limited dexterity hit the wrong target.",
        "Make targets at least 24 by 24 CSS pixels, or space them so a 24-pixel circle around each does not overlap another.",
        "Small targets.",
    ),
    (
        ";aflang",
        "The page language is not set, or is set wrongly.",
        "3.1.1 Language of Page (Level A)",
        "Screen readers read the text with the wrong pronunciation rules.",
        'Set the lang attribute on the html element, such as lang="en".',
        "Page language.",
    ),
    (
        ";afcontext",
        "Choosing an option or moving focus changes the page or submits a form without warning.",
        "3.2.2 On Input (Level A)",
        "Screen reader and keyboard users are taken somewhere unexpected.",
        "Change the context only when the user activates a button, or warn them first.",
        "Unexpected change.",
    ),
    (
        ";aferror",
        "An error is shown only by color or an icon, or is not described in text.",
        "3.3.1 Error Identification (Level A)",
        "Users do not know that an error happened or what it is.",
        "Describe each error in text next to the field, and connect it with aria-describedby.",
        "Errors not described.",
    ),
    (
        ";afstatus",
        "Error or status messages are not announced to screen readers.",
        "4.1.3 Status Messages (Level AA)",
        "Screen reader users do not know the form failed or that something changed.",
        'Put status messages in a live region (role="status" or role="alert"), or move focus to an error summary.',
        "Messages not announced.",
    ),
    (
        ";afauth",
        "Signing in requires a cognitive test, such as a puzzle, or blocks pasting a password.",
        "3.3.8 Accessible Authentication (Minimum) (Level AA)",
        "Users with memory or cognitive disabilities, and password-manager users, cannot sign in.",
        "Allow paste and password managers, and offer an alternative to puzzles.",
        "Inaccessible sign-in.",
    ),
    (
        ";afnamerole",
        "A custom control does not expose its role, name or state (for example a div used as a button or a toggle with no pressed state).",
        "4.1.2 Name, Role, Value (Level A)",
        "Screen reader users do not know what the control is or what state it is in.",
        "Use a native element, or add the correct role, accessible name and states such as aria-expanded or aria-pressed.",
        "Name, role, value.",
    ),
    (
        ";afmodal",
        "When a dialog opens, focus does not move into it, or can move behind it.",
        "2.4.3 Focus Order (Level A)",
        "Keyboard and screen reader users work behind the dialog without knowing it is there.",
        "Move focus into the dialog, keep it there while open (or use the dialog element), and return it on close.",
        "Dialog focus.",
    ),
]
findings = Pack(
    key="accessibility-findings",
    name="Accessibility test findings",
    description="Ready-written findings for accessibility reports: the issue, WCAG reference, impact and recommendation, with fields for the location and severity.",
    who="Accessibility auditors, testers and consultants writing reports, tickets or bug entries.",
    convention="`;af` and a short word for the issue: `;afalt`, `;afcontrast`.",
    intro=(
        "Each finding asks for the location and a severity, and types a block like this:\n\n"
        "```\nIssue: An image that conveys information has no text alternative.\nLocation: (asked)\n"
        "WCAG: 1.1.1 Non-text Content (Level A)\nSeverity: (chosen)\nImpact: ...\nRecommendation: ...\n```\n\n"
        "Severity offers High first because most findings are; choose another from the list. "
        "Edit the wording to fit what you found, since every product is different."
    ),
    groups=[
        (
            "Report parts",
            [
                (
                    ";afheader",
                    "Accessibility review: ${field:Product or page}\nDate: ${date:MMMM d, yyyy}\nTester: ${field:Your name; remember}\nStandard: WCAG 2.2 Level AA\nTested with: ${area:Browsers, assistive technology and versions}\n",
                    "Report heading.",
                ),
                (
                    ";afsteps",
                    "Steps to reproduce:\n1. ${cursor}\n2. \n3. \n\nExpected: \nActual: \n",
                    "Steps to reproduce.",
                ),
                (
                    ";afenv",
                    "Tested on ${field:Operating system} with ${field:Browser and version} and ${field:Assistive technology and version}.",
                    "Test environment sentence.",
                ),
                (
                    ";afpass",
                    "No issues were found for this criterion in the pages tested.",
                    "Pass statement.",
                ),
                (
                    ";afretest",
                    "Retested on ${date:MMMM d, yyyy}: ${choice:Result|fixed|partly fixed|not fixed}. ${cursor}",
                    "Retest note.",
                ),
            ],
        ),
        ("Findings", [(t, _finding(i, s, im, f), n) for t, i, s, im, f, n in FINDINGS]),
    ],
    notes=(
        "- The recommendations are standard remediation advice, deliberately generic; an auditor "
        "should check each against the product before sending.\n"
        "- `;afmodal` cites 2.4.3 Focus Order; some auditors also cite 2.1.2 or 1.3.2 for the same problem."
    ),
)

alt = Pack(
    key="alt-text",
    name="Alt text and image descriptions",
    description="Starters for alt text, image descriptions on social media, charts, screenshots and other pictures.",
    who="Content writers, social media managers, teachers, and anyone describing images for blind and low-vision readers.",
    convention="`;al` and the kind of picture: `;alchart`, `;alscreenshot`.",
    intro=(
        "Good alt text is short and says what the picture means in its place. These entries "
        "give a shape to start from, never the description itself. They do not begin with "
        '"image of", because a screen reader already says it is an image.'
    ),
    groups=[
        (
            "Social media and documents",
            [
                (
                    ";alid",
                    "[Image description: ${area:Description}]",
                    "Image description in a post, for platforms without an alt text box.",
                ),
                (
                    ";almulti",
                    "[Image descriptions, in order: 1. ${area:First image}. 2. ${cursor}]",
                    "Several images in one post.",
                ),
                (
                    ";altext",
                    'Text in the image reads: "${area:Text in the image}"',
                    "A picture that is mostly text.",
                ),
                (";alalt", "Alt text: ${cursor}", "Label for alt text written beside a picture."),
                (
                    ";allong",
                    "A longer description of this image follows.",
                    "Before a long description.",
                ),
                (";alsign", 'A sign reading "${field:Words on the sign}"', "A sign."),
                (
                    ";alquote",
                    'Quote card: "${field:Quote}" — ${field:Who said it}',
                    "A quote shared as a picture.",
                ),
                (
                    ";almeme",
                    'Meme. ${field:Picture}, with the text: "${field:Top text}" and "${field:Bottom text}"',
                    "Two-line meme.",
                ),
                (";algif", "Animated GIF: ${cursor}", "An animation."),
                (
                    ";alposter",
                    "Poster for ${field:Event} on ${field:Date} at ${field:Time}, ${field:Place}. ${cursor}",
                    "An event poster: put every detail in.",
                ),
            ],
        ),
        (
            "People and places",
            [
                (
                    ";alheadshot",
                    "${field:Name}, ${field:Role}",
                    "Headshot: the person's name and role is usually enough.",
                ),
                (
                    ";algroup",
                    "${field:Number} people ${field:Doing what}${cursor}",
                    "A group photo.",
                ),
                (";alplace", "${field:Place}, ${cursor}", "A photo of a place."),
                (
                    ";allogo",
                    "${field:Organization} logo",
                    "A logo; if it is a link, say where it goes instead.",
                ),
            ],
        ),
        (
            "Charts and diagrams",
            [
                (
                    ";alchart",
                    "${choice:Kind|Bar chart|Line chart|Pie chart|Scatter plot} of ${field:What it shows}. ${field:The main point}. ${cursor}",
                    "A chart: name the kind, the topic, then the point.",
                ),
                (
                    ";altrend",
                    "Line chart of ${field:What} from ${field:Start} to ${field:End}, ${choice:Direction|rising|falling|holding steady} from ${field:First value} to ${field:Last value}.",
                    "A trend in one sentence.",
                ),
                (
                    ";aldata",
                    "The data is in the table below the chart.",
                    "Point to the data table.",
                ),
                (";aldiagram", "Diagram of ${field:What it shows}: ${cursor}", "A diagram."),
                (
                    ";alflow",
                    "Flowchart with ${field:Number} steps: 1. ${cursor}",
                    "A flowchart as steps.",
                ),
                (";almap", "Map of ${field:Area} showing ${cursor}", "A map."),
                (";alequation", "Equation: ${cursor}", "An equation, written out."),
            ],
        ),
        (
            "Interfaces",
            [
                (
                    ";alscreenshot",
                    "Screenshot of ${field:Program or page} showing ${cursor}",
                    "A screenshot.",
                ),
                (
                    ";alerror",
                    'Screenshot of an error message: "${field:Exact message}"',
                    "An error message picture.",
                ),
                (
                    ";alicon",
                    "${field:What the button does}",
                    'Icon button: the alt text is the action, such as "Search".',
                ),
                (
                    ";alqr",
                    "QR code linking to ${field:Address}",
                    "A QR code: always give the address too.",
                ),
                (";aldecor", 'alt=""', "Empty alt, for a decorative image in HTML."),
            ],
        ),
    ],
)

braille = Pack(
    key="braille-terms",
    name="Braille terms",
    description="Braille codes, indicators, devices and organizations, with their correct names.",
    who="Braille readers, teachers of students with visual impairments, transcribers, and parents.",
    convention="`;br` and a short word: `;brueb`, `;brnemeth`.",
    groups=[
        (
            "Codes and grades",
            [
                (
                    ";brueb",
                    "Unified English Braille (UEB)",
                    "The English braille code adopted in the US in 2016.",
                ),
                (";brebae", "English Braille American Edition (EBAE)", "The US code before UEB."),
                (
                    ";brnemeth",
                    "Nemeth Code for Mathematics and Science Notation",
                    "Math code still used in the US alongside UEB.",
                ),
                (";brcontracted", "contracted braille (formerly called Grade 2)", ""),
                (";bruncontracted", "uncontracted braille (formerly called Grade 1)", ""),
                (";brcomputer", "computer braille", "One cell for each print character."),
                (";br8dot", "eight-dot braille", "Six dots plus dots 7 and 8."),
                (";brmusic", "braille music code", ""),
                (";brjumbo", "jumbo braille", "Enlarged cells."),
            ],
        ),
        (
            "Cells and indicators",
            [
                (";brcell", "braille cell", "Six dots, two columns of three."),
                (";brdots", "dots ${field:Dot numbers, such as 1-2-5}", "Dot numbers."),
                (";brnumind", "numeric indicator (dots 3-4-5-6)", "UEB and EBAE."),
                (";brcapind", "capital letter indicator (dot 6)", "UEB."),
                (";brcapword", "capitalized word indicator (dots 6-6)", "UEB."),
                (
                    ";brg1ind",
                    "grade 1 indicator (dots 5-6)",
                    "UEB: the next symbol is not a contraction.",
                ),
            ],
        ),
        (
            "Devices and tools",
            [
                (";brdisplay", "refreshable braille display", ""),
                (";brnotetaker", "braille notetaker", ""),
                (";brrouting", "cursor routing keys", "Keys above each braille cell."),
                (";brperkins", "Perkins Brailler", "Manual braille writer."),
                (";brslate", "slate and stylus", ""),
                (";brembosser", "braille embosser", "A braille printer."),
                (";brtactile", "tactile graphics", ""),
            ],
        ),
        (
            "Files, people and organizations",
            [
                (";brbrf", "Braille Ready Format (BRF)", "Formatted braille file."),
                (";brebraille", "eBraille", "The DAISY Consortium's digital braille format."),
                (";brbana", "Braille Authority of North America (BANA)", ""),
                (";bricb", "International Council on English Braille (ICEB)", ""),
                (
                    ";brtranscriber",
                    "NLS-certified braille transcriber",
                    "Certified by the National Library Service.",
                ),
                (";brproof", "braille proofreader", ""),
                (";brprintbr", "print-braille", "Print and braille on the same page."),
                (";brlouis", "Louis Braille (1809–1852)", ""),
                (
                    ";brday",
                    "World Braille Day (January 4)",
                    "Louis Braille's birthday; a UN observance since 2019.",
                ),
            ],
        ),
    ],
    notes=(
        "- The US adopted UEB in 2016 (BANA vote 2012). The UK, Australia and others adopted it earlier.\n"
        "- eBraille is new; its specification was still being finalized by the DAISY Consortium. Jeff may want to check its status before publishing."
    ),
)
for _, rows in braille.groups:
    for i, (t, e, n) in enumerate(rows):
        if not n:
            rows[i] = (t, e, "The term.")

om = Pack(
    key="orientation-mobility",
    name="Vision rehabilitation and orientation and mobility",
    description="Cane techniques, travel terms, street features and the professions of vision rehabilitation.",
    who="Orientation and mobility specialists, vision rehabilitation therapists, teachers, students, and families.",
    convention="`;om` and a short word: `;omtouch`, `;omcoms`.",
    groups=[
        (
            "Cane and guide techniques",
            [
                (";omom", "orientation and mobility (O&M)", ""),
                (";omcane", "long white cane", ""),
                (";omtouch", "two-point touch technique", "Cane taps either side."),
                (";omconstant", "constant-contact technique", "Cane tip stays on the ground."),
                (";omguide", "human guide technique (formerly called sighted guide)", ""),
                (";omtrail", "trailing", "Following a wall or surface with a hand or the cane."),
                (
                    ";omshore",
                    "shorelining",
                    "Following an edge, such as grass beside a path, with the cane.",
                ),
                (
                    ";omsquare",
                    "squaring off",
                    "Aligning the body with a surface to set a straight line of travel.",
                ),
                (";omprotect", "protective techniques (upper and lower body)", ""),
                (";omdog", "guide dog", ""),
            ],
        ),
        (
            "Travel and streets",
            [
                (
                    ";omclock",
                    "at ${field:Hour} o'clock",
                    "Clock-face directions: 12 is straight ahead.",
                ),
                (";omlandmark", "landmarks and clues", ""),
                (
                    ";omaps",
                    "accessible pedestrian signal (APS)",
                    "Signal with sound and vibration.",
                ),
                (";omdomes", "detectable warning surface (truncated domes)", "US term."),
                (";omtactile", "tactile paving", "UK and international term."),
                (";omcurb", "curb ramp", "UK: dropped kerb."),
                (
                    ";omsurge",
                    "parallel traffic surge",
                    "Traffic beside you starting to move: a crossing cue.",
                ),
                (";omroute", "route planning", ""),
                (";omwayfinding", "GPS wayfinding app", ""),
            ],
        ),
        (
            "Professions and programs",
            [
                (";omcoms", "Certified Orientation and Mobility Specialist (COMS)", ""),
                (";omcvrt", "Certified Vision Rehabilitation Therapist (CVRT)", ""),
                (";omclvt", "Certified Low Vision Therapist (CLVT)", ""),
                (";omtvi", "teacher of students with visual impairments (TVI or TSVI)", ""),
                (
                    ";omecc",
                    "Expanded Core Curriculum (ECC)",
                    "The nine areas taught to blind and low-vision students.",
                ),
                (
                    ";omacvrep",
                    "Academy for Certification of Vision Rehabilitation and Education Professionals (ACVREP)",
                    "Certifies COMS, CVRT and CLVT.",
                ),
                (";omvr", "vocational rehabilitation (VR)", ""),
            ],
        ),
    ],
)
for _, rows in om.groups:
    for i, (t, e, n) in enumerate(rows):
        if not n:
            rows[i] = (t, e, "The term.")

PACKS = [terms, wcag, findings, alt, braille, om]
