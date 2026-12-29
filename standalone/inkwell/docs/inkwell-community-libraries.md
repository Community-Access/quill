# Quill Inkwell community libraries

Ready-made sets of abbreviations for Quill Inkwell. Each one is a library you can subscribe to: its abbreviations expand like your own, and when a new version comes out it reaches you without changing anything of yours.

There are 36 libraries with 1689 abbreviations in all. Subscribe only to the ones you want; each is separate.

## Contents

- [Subscribing to a community library](#subscribing-to-a-community-library)
- [How the abbreviations are made](#how-the-abbreviations-are-made)
- [Reading the tables](#reading-the-tables)
- [The libraries](#the-libraries)
  - [1. Typography and punctuation](#1-typography-and-punctuation)
  - [2. Accented letters](#2-accented-letters)
  - [3. Math and logic symbols](#3-math-and-logic-symbols)
  - [4. Greek letters](#4-greek-letters)
  - [5. Arrows, checks and shapes](#5-arrows-checks-and-shapes)
  - [6. Currency symbols](#6-currency-symbols)
  - [7. Units and measurements](#7-units-and-measurements)
  - [8. Emoji by name](#8-emoji-by-name)
  - [9. Help desk and support replies](#9-help-desk-and-support-replies)
  - [10. Email openings, closings and signatures](#10-email-openings-closings-and-signatures)
  - [11. Keyboard instructions for Windows](#11-keyboard-instructions-for-windows)
  - [12. Accessibility and assistive technology terms](#12-accessibility-and-assistive-technology-terms)
  - [13. WCAG 2.2 success criteria](#13-wcag-22-success-criteria)
  - [14. Accessibility test findings](#14-accessibility-test-findings)
  - [15. Alt text and image descriptions](#15-alt-text-and-image-descriptions)
  - [16. Braille terms](#16-braille-terms)
  - [17. Vision rehabilitation and orientation and mobility](#17-vision-rehabilitation-and-orientation-and-mobility)
  - [18. Markdown extras](#18-markdown-extras)
  - [19. Accessible HTML snippets](#19-accessible-html-snippets)
  - [20. Code review and GitHub comments](#20-code-review-and-github-comments)
  - [21. Dates and times](#21-dates-and-times)
  - [22. Meeting notes and agendas](#22-meeting-notes-and-agendas)
  - [23. Job search and cover letters](#23-job-search-and-cover-letters)
  - [24. Teacher comments](#24-teacher-comments)
  - [25. Medical terms and abbreviations, written out](#25-medical-terms-and-abbreviations-written-out)
  - [26. Legal and formal phrases](#26-legal-and-formal-phrases)
  - [27. Latin and borrowed words, correctly accented](#27-latin-and-borrowed-words-correctly-accented)
  - [28. Spanish phrases and words](#28-spanish-phrases-and-words)
  - [29. French phrases and words](#29-french-phrases-and-words)
  - [30. German phrases and words](#30-german-phrases-and-words)
  - [31. Portuguese phrases and words](#31-portuguese-phrases-and-words)
  - [32. Italian phrases and words](#32-italian-phrases-and-words)
  - [33. Podcast and internet radio](#33-podcast-and-internet-radio)
  - [34. Ham radio](#34-ham-radio)
  - [35. Weather terms](#35-weather-terms)
  - [36. Music terms](#36-music-terms)

## Subscribing to a community library

1. In Inkwell, open **Abbreviations > Libraries...** (Ctrl+L).
2. Choose **Community Libraries...** (Alt+M). Inkwell asks before it fetches the list from the QUILL website; nothing is fetched until you agree.
3. Arrow to a library and subscribe. Its abbreviations start working straight away.

Every community library is signed by QUILL, and Inkwell checks the signature before it uses one, so a changed or damaged copy is refused. Inkwell checks for a new version about once a day and tells you what changed, such as "4 new, 1 changed".

Your own abbreviations always come first. If one of yours has the same trigger as a library entry, yours is the one that expands, and Inkwell tells you so. To change a library entry, open **Entries...** (Alt+E) in the Libraries window, select it and choose **Copy to My Abbreviations**; your copy wins over the original. **Remove** (Alt+R) takes a library away and never touches your own abbreviations. Section 8a of the user guide has the whole Libraries window.

None of these libraries presses keys or waits, so none of them asks you to allow keys.

## How the abbreviations are made

**Every abbreviation starts with a semicolon**, such as `;mdash` or `;emregards`. In ordinary writing a semicolon is always followed by a space, so none of these can fire by accident in the middle of a word you are typing. It is the same rule as the Markdown, HTML and Folders libraries that come with Inkwell.

**Libraries of symbols and letters** (the first eight) use the character's well-known name: `;mdash` for an em dash, `;eacute` for é, `;rarr` for →, `;eur` for €. These expand the moment you type the last letter, with no space after them, and all but the emoji also work in the middle of a word: type `caf;eacute` and you get café.

**Libraries of words and templates** start with a two-letter code for the library, then a short word: `;hd` for help desk replies, `;em` for email, `;es` for Spanish. Type the code in Quick Insert to see that library's abbreviations. These expand when you type a space or punctuation after them, like most abbreviations.

**Capitals follow your typing.** `;eacute` gives é and `;Eacute` gives É; `;delta` gives δ and `;Delta` gives Δ. For words, a capital first letter capitalizes each word, and all capitals give all capitals (user guide section 7).

**Templates ask before they type.** Many entries ask for a name, a date or a choice in a small form, then type the finished text. Entries marked "remember" offer what you typed last time, so your name and signature fill themselves in after the first use (user guide section 6a).

If an abbreviation expands when you did not want it, press Backspace straight away to put back what you typed (user guide section 9a).

## Reading the tables

Each table lists the abbreviation, exactly what it types, and a note. In the middle column:

- `\n` means a new line.
- `${field:Name}` asks you for a value labelled Name; `${field:Name=Ana}` starts the box with Ana; `${area:...}` is a box for several lines; `${choice:Tone|Formal|Friendly}` offers a list; `${datefield:...}` asks for a date.
- `${date}`, `${time}` and the forms after them type today's date or the time.
- `${cursor}` is where the cursor is left afterwards.

Symbols that are hard to see or hear, such as a non-breaking space, have their Unicode name in the note.

## The libraries

| # | Library | For | Abbreviations |
| --- | --- | --- | --- |
| 1 | [Typography and punctuation](#1-typography-and-punctuation) | Anyone who writes for print or the web, editors, and people writing in other languages. | 28 |
| 2 | [Accented letters](#2-accented-letters) | Anyone who writes names or words from other languages on a US keyboard. | 35 |
| 3 | [Math and logic symbols](#3-math-and-logic-symbols) | Students, teachers, scientists, and anyone writing math in plain text. | 76 |
| 4 | [Greek letters](#4-greek-letters) | Students, teachers, scientists and engineers. | 24 |
| 5 | [Arrows, checks and shapes](#5-arrows-checks-and-shapes) | Anyone making lists, instructions, status reports or plain-text layouts. | 38 |
| 6 | [Currency symbols](#6-currency-symbols) | Anyone writing prices, invoices or travel notes, and business writers. | 24 |
| 7 | [Units and measurements](#7-units-and-measurements) | Students, scientists, engineers, weather writers, cooks and anyone writing measurements. | 25 |
| 8 | [Emoji by name](#8-emoji-by-name) | Anyone who writes messages, social posts or chat, and finds the emoji panel slow. | 212 |
| 9 | [Help desk and support replies](#9-help-desk-and-support-replies) | Help desks, customer support staff, assistive technology trainers and anyone answering questions by email or chat. | 34 |
| 10 | [Email openings, closings and signatures](#10-email-openings-closings-and-signatures) | Everyone who writes a lot of email, at work or at home. | 32 |
| 11 | [Keyboard instructions for Windows](#11-keyboard-instructions-for-windows) | Assistive technology trainers, help desks, teachers and anyone writing keyboard instructions. | 38 |
| 12 | [Accessibility and assistive technology terms](#12-accessibility-and-assistive-technology-terms) | Accessibility professionals, assistive technology users and trainers, teachers, and anyone writing about disability. | 61 |
| 13 | [WCAG 2.2 success criteria](#13-wcag-22-success-criteria) | Accessibility auditors, developers, testers, product owners and anyone writing accessibility reports. | 91 |
| 14 | [Accessibility test findings](#14-accessibility-test-findings) | Accessibility auditors, testers and consultants writing reports, tickets or bug entries. | 37 |
| 15 | [Alt text and image descriptions](#15-alt-text-and-image-descriptions) | Content writers, social media managers, teachers, and anyone describing images for blind and low-vision readers. | 26 |
| 16 | [Braille terms](#16-braille-terms) | Braille readers, teachers of students with visual impairments, transcribers, and parents. | 31 |
| 17 | [Vision rehabilitation and orientation and mobility](#17-vision-rehabilitation-and-orientation-and-mobility) | Orientation and mobility specialists, vision rehabilitation therapists, teachers, students, and families. | 26 |
| 18 | [Markdown extras](#18-markdown-extras) | People writing on GitHub, in documentation, or in any Markdown editor. | 22 |
| 19 | [Accessible HTML snippets](#19-accessible-html-snippets) | Web developers, content authors and accessibility trainers. | 32 |
| 20 | [Code review and GitHub comments](#20-code-review-and-github-comments) | Developers, reviewers, maintainers and accessibility testers who file issues. | 33 |
| 21 | [Dates and times](#21-dates-and-times) | Everyone: email, logs, forms, journals and file names. | 26 |
| 22 | [Meeting notes and agendas](#22-meeting-notes-and-agendas) | Anyone who chairs, minutes or organizes meetings, in person or online. | 19 |
| 23 | [Job search and cover letters](#23-job-search-and-cover-letters) | Job seekers, students, career and employment counselors, and vocational rehabilitation staff. | 17 |
| 24 | [Teacher comments](#24-teacher-comments) | Teachers, teachers of students with visual impairments, tutors and teaching assistants. | 40 |
| 25 | [Medical terms and abbreviations, written out](#25-medical-terms-and-abbreviations-written-out) | Patients and caregivers reading or writing about care, medical transcriptionists, and anyone keeping health notes. | 89 |
| 26 | [Legal and formal phrases](#26-legal-and-formal-phrases) | Legal writers, paralegals, advocates, HR staff, students, and business writers. | 38 |
| 27 | [Latin and borrowed words, correctly accented](#27-latin-and-borrowed-words-correctly-accented) | Everyone who writes in English, and especially anyone whose keyboard or spelling checker drops the accents. | 81 |
| 28 | [Spanish phrases and words](#28-spanish-phrases-and-words) | Spanish speakers on an English keyboard, learners, teachers, and anyone writing to Spanish-speaking contacts. | 57 |
| 29 | [French phrases and words](#29-french-phrases-and-words) | French speakers on an English keyboard, learners, teachers, and anyone writing to French-speaking contacts. | 48 |
| 30 | [German phrases and words](#30-german-phrases-and-words) | German speakers on an English keyboard, learners, teachers, and anyone writing to German-speaking contacts. | 53 |
| 31 | [Portuguese phrases and words](#31-portuguese-phrases-and-words) | Portuguese speakers on an English keyboard, learners, teachers, and anyone writing to Portuguese-speaking contacts. | 50 |
| 32 | [Italian phrases and words](#32-italian-phrases-and-words) | Italian speakers on an English keyboard, learners, teachers, and anyone writing to Italian-speaking contacts. | 48 |
| 33 | [Podcast and internet radio](#33-podcast-and-internet-radio) | Podcast hosts and producers, internet radio presenters, and people who write transcripts. | 29 |
| 34 | [Ham radio](#34-ham-radio) | Amateur radio operators, newcomers studying for a license, club newsletter writers and Elmers. | 50 |
| 35 | [Weather terms](#35-weather-terms) | Weather writers and hobbyists, storm spotters, emergency communicators, teachers and listeners. | 61 |
| 36 | [Music terms](#36-music-terms) | Musicians, music students and teachers, braille music readers, and anyone writing program notes. | 58 |

### 1. Typography and punctuation

Dashes, curly quotes, ellipsis, spaces that do not break, and the marks a keyboard lacks.

**For:** Anyone who writes for print or the web, editors, and people writing in other languages.

**Abbreviations:** a semicolon and the character's HTML entity name where it has a well-known one (`;mdash`, `;eacute`), otherwise its plain name.

Every entry expands as soon as its last letter is typed, and works in the middle of a word, so `word;mdashword` gives "word—word" with no spaces. The non-breaking spaces are invisible: a screen reader usually says nothing for them, and the note gives the character so it can be checked.

#### Typography and punctuation: Dashes and hyphens

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;mdash` | `—` | Em dash: a break in a sentence. Book style closes it up; news style and UK style space it, or use a spaced en dash. (U+2014 em dash) |
| `;ndash` | `–` | En dash: ranges such as 9–5 or pages 10–12. (U+2013 en dash) |
| `;minus` | `−` | Minus sign, for numbers: −5 °C. (U+2212 minus sign) |
| `;nbhyphen` | `‑` | Non-breaking hyphen: keeps a phone number or name on one line. (U+2011 non-breaking hyphen) |
| `;hellip` | `…` | Ellipsis, as one character. (U+2026 horizontal ellipsis) |

#### Typography and punctuation: Quotation marks

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;ldquo` | `“` | Opening double quotation mark. (U+201C left double quotation mark) |
| `;rdquo` | `”` | Closing double quotation mark. (U+201D right double quotation mark) |
| `;lsquo` | `‘` | Opening single quotation mark. (U+2018 left single quotation mark) |
| `;rsquo` | `’` | Closing single quotation mark, and the curly apostrophe. (U+2019 right single quotation mark) |
| `;laquo` | `«` | Opening guillemet, used in French, Spanish, Italian and others. (U+00AB left-pointing double angle quotation mark) |
| `;raquo` | `»` | Closing guillemet. (U+00BB right-pointing double angle quotation mark) |
| `;bdquo` | `„` | Low opening double quotation mark, used in German: „so“. (U+201E double low-9 quotation mark) |
| `;sbquo` | `‚` | Low opening single quotation mark, used in German. (U+201A single low-9 quotation mark) |

#### Typography and punctuation: Spaces

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;nbsp` | ` ` | Non-breaking space: keeps 10 kg or Mr. Smith together on a line. (U+00A0 no-break space) |
| `;nnbsp` | ` ` | Narrow non-breaking space: French uses it before ; ! and ?. (U+202F narrow no-break space) |
| `;thinsp` | ` ` | Thin space: between a number and its unit in careful typesetting. (U+2009 thin space) |

#### Typography and punctuation: Marks and signs

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;bull` | `•` | Bullet. (U+2022 bullet) |
| `;middot` | `·` | Middle dot, a separator: Home · About · Contact. (U+00B7 middle dot) |
| `;copy` | `©` | Copyright sign. (U+00A9 copyright sign) |
| `;reg` | `®` | Registered trademark sign. (U+00AE registered sign) |
| `;trade` | `™` | Trademark sign. (U+2122 trade mark sign) |
| `;sect` | `§` | Section sign, for laws and regulations: § 504. (U+00A7 section sign) |
| `;pilcrow` | `¶` | Pilcrow, the paragraph sign. (U+00B6 pilcrow sign) |
| `;dagger` | `†` | Dagger, for a second footnote. (U+2020 dagger) |
| `;ddagger` | `‡` | Double dagger, for a third footnote. (U+2021 double dagger) |
| `;brvbar` | `¦` | Broken bar. (U+00A6 broken bar) |
| `;caret` | `‸` | Caret insertion point, used in proofreading. (U+2038 caret) |
| `;interrobang` | `‽` | Interrobang: a question and an exclamation at once. (U+203D interrobang) |

### 2. Accented letters

Letters with accents for Spanish, French, German, Portuguese, Italian and the Nordic languages, typed in the middle of a word.

**For:** Anyone who writes names or words from other languages on a US keyboard.

**Abbreviations:** a semicolon and the character's HTML entity name where it has a well-known one (`;mdash`, `;eacute`), otherwise its plain name. Type the capital by starting with a capital: `;Eacute` gives É.

Type the letter where it goes in the word: `caf;eacute` gives "café". Case follows your typing, so `;Ntilde` gives Ñ and `;AELIG` gives Æ. The one exception is `;szlig`: its capital form is typed as "Ss" (see the note below).

#### Accented letters: Acute accent

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;aacute` | `á` | a acute: Spanish, Portuguese. (U+00E1 latin small letter a with acute) |
| `;eacute` | `é` | e acute: French, Spanish, Portuguese, Italian. (U+00E9 latin small letter e with acute) |
| `;iacute` | `í` | i acute: Spanish, Portuguese. (U+00ED latin small letter i with acute) |
| `;oacute` | `ó` | o acute: Spanish, Portuguese, Polish. (U+00F3 latin small letter o with acute) |
| `;uacute` | `ú` | u acute: Spanish, Portuguese. (U+00FA latin small letter u with acute) |
| `;yacute` | `ý` | y acute: Icelandic, Czech. (U+00FD latin small letter y with acute) |

#### Accented letters: Grave accent

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;agrave` | `à` | a grave: French, Italian, Portuguese (à = a + a). (U+00E0 latin small letter a with grave) |
| `;egrave` | `è` | e grave: French, Italian. (U+00E8 latin small letter e with grave) |
| `;igrave` | `ì` | i grave: Italian. (U+00EC latin small letter i with grave) |
| `;ograve` | `ò` | o grave: Italian. (U+00F2 latin small letter o with grave) |
| `;ugrave` | `ù` | u grave: French (où), Italian. (U+00F9 latin small letter u with grave) |

#### Accented letters: Circumflex

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;acirc` | `â` | a circumflex: French, Portuguese. (U+00E2 latin small letter a with circumflex) |
| `;ecirc` | `ê` | e circumflex: French, Portuguese. (U+00EA latin small letter e with circumflex) |
| `;icirc` | `î` | i circumflex: French. (U+00EE latin small letter i with circumflex) |
| `;ocirc` | `ô` | o circumflex: French, Portuguese. (U+00F4 latin small letter o with circumflex) |
| `;ucirc` | `û` | u circumflex: French. (U+00FB latin small letter u with circumflex) |

#### Accented letters: Diaeresis and umlaut

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;auml` | `ä` | a umlaut: German, Swedish, Finnish. (U+00E4 latin small letter a with diaeresis) |
| `;euml` | `ë` | e diaeresis: French (Noël), Dutch. (U+00EB latin small letter e with diaeresis) |
| `;iuml` | `ï` | i diaeresis: French (naïf), Dutch. (U+00EF latin small letter i with diaeresis) |
| `;ouml` | `ö` | o umlaut: German, Swedish, Finnish, Turkish. (U+00F6 latin small letter o with diaeresis) |
| `;uuml` | `ü` | u umlaut: German, Spanish (pingüino), Turkish. (U+00FC latin small letter u with diaeresis) |
| `;yuml` | `ÿ` | y diaeresis: rare French names. (U+00FF latin small letter y with diaeresis) |

#### Accented letters: Tilde, cedilla and others

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;ntilde` | `ñ` | n tilde: Spanish. (U+00F1 latin small letter n with tilde) |
| `;atilde` | `ã` | a tilde: Portuguese (não). (U+00E3 latin small letter a with tilde) |
| `;otilde` | `õ` | o tilde: Portuguese (põe). (U+00F5 latin small letter o with tilde) |
| `;ccedil` | `ç` | c cedilla: French, Portuguese, Turkish. (U+00E7 latin small letter c with cedilla) |
| `;szlig` | `ß` | Sharp s (Eszett): German. Swiss German writes ss instead. (U+00DF latin small letter sharp s) |
| `;aring` | `å` | a ring: Danish, Norwegian, Swedish. (U+00E5 latin small letter a with ring above) |
| `;oslash` | `ø` | o slash: Danish, Norwegian. (U+00F8 latin small letter o with stroke) |
| `;aelig` | `æ` | ae ligature: Danish, Norwegian, Icelandic. (U+00E6 latin small letter ae) |
| `;oelig` | `œ` | oe ligature: French (cœur, sœur). (U+0153 latin small ligature oe) |

#### Accented letters: Spanish and Portuguese punctuation

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;iexcl` | `¡` | Inverted exclamation mark, to open a Spanish exclamation. (U+00A1 inverted exclamation mark) |
| `;iquest` | `¿` | Inverted question mark, to open a Spanish question. (U+00BF inverted question mark) |
| `;ordf` | `ª` | Feminine ordinal indicator: 1.ª (primera). (U+00AA feminine ordinal indicator) |
| `;ordm` | `º` | Masculine ordinal indicator: 1.º (primero). Not the degree sign. (U+00BA masculine ordinal indicator) |

### 3. Math and logic symbols

Operators, comparisons, sets, logic, fractions, superscripts and subscripts.

**For:** Students, teachers, scientists, and anyone writing math in plain text.

**Abbreviations:** a semicolon and the symbol's HTML entity name or, where that name is too short to be safe, its LaTeX name (`;neq`, `;leq`, `;sqrt`). Superscripts are `;sup` and the digit, subscripts `;sub` and the digit.

Superscripts and subscripts work in the middle of a word: `x;sup2` gives x², and `H;sub2O` gives H₂O. Screen readers say some of these characters only at higher punctuation levels; the note gives each one's Unicode name.

#### Math and logic symbols: Arithmetic and comparison

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;plusmn` | `±` | Plus or minus. (U+00B1 plus-minus sign) |
| `;mp` | `∓` | Minus or plus. (U+2213 minus-or-plus sign) |
| `;times` | `×` | Multiplication sign. (U+00D7 multiplication sign) |
| `;divide` | `÷` | Division sign. (U+00F7 division sign) |
| `;cdot` | `⋅` | Dot operator, for multiplication: a ⋅ b. (U+22C5 dot operator) |
| `;neq` | `≠` | Not equal to. (U+2260 not equal to) |
| `;leq` | `≤` | Less than or equal to. (U+2264 less-than or equal to) |
| `;geq` | `≥` | Greater than or equal to. (U+2265 greater-than or equal to) |
| `;asymp` | `≈` | Almost equal to. (U+2248 almost equal to) |
| `;equiv` | `≡` | Identical to; congruent in modular arithmetic. (U+2261 identical to) |
| `;cong` | `≅` | Approximately equal to; congruent, in geometry. (U+2245 approximately equal to) |
| `;propto` | `∝` | Proportional to. (U+221D proportional to) |
| `;infin` | `∞` | Infinity. (U+221E infinity) |
| `;sqrt` | `√` | Square root. (U+221A square root) |
| `;cbrt` | `∛` | Cube root. (U+221B cube root) |
| `;permil` | `‰` | Per mille: parts per thousand. (U+2030 per mille sign) |
| `;prime` | `′` | Prime: feet, minutes of arc, or f′(x). (U+2032 prime) |
| `;dprime` | `″` | Double prime: inches, seconds of arc, or f″(x). (U+2033 double prime) |

#### Math and logic symbols: Calculus and geometry

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;sum` | `∑` | Summation (n-ary summation). (U+2211 n-ary summation) |
| `;prod` | `∏` | Product (n-ary product). (U+220F n-ary product) |
| `;integral` | `∫` | Integral. (U+222B integral) |
| `;partial` | `∂` | Partial derivative. (U+2202 partial differential) |
| `;nabla` | `∇` | Nabla (del). (U+2207 nabla) |
| `;angle` | `∠` | Angle. (U+2220 angle) |
| `;perp` | `⊥` | Perpendicular to. (U+22A5 up tack) |
| `;parallel` | `∥` | Parallel to. (U+2225 parallel to) |

#### Math and logic symbols: Sets and logic

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;isin` | `∈` | Is an element of. (U+2208 element of) |
| `;notin` | `∉` | Is not an element of. (U+2209 not an element of) |
| `;subset` | `⊂` | Is a subset of. (U+2282 subset of) |
| `;sube` | `⊆` | Is a subset of or equal to. (U+2286 subset of or equal to) |
| `;union` | `∪` | Union. (U+222A union) |
| `;intersect` | `∩` | Intersection. (U+2229 intersection) |
| `;emptyset` | `∅` | Empty set. (U+2205 empty set) |
| `;forall` | `∀` | For all. (U+2200 for all) |
| `;exists` | `∃` | There exists. (U+2203 there exists) |
| `;land` | `∧` | Logical and. (U+2227 logical and) |
| `;lor` | `∨` | Logical or. (U+2228 logical or) |
| `;lnot` | `¬` | Logical not. (U+00AC not sign) |
| `;implies` | `⇒` | Implies. (U+21D2 rightwards double arrow) |
| `;iff` | `⇔` | If and only if. (U+21D4 left right double arrow) |
| `;therefore` | `∴` | Therefore. (U+2234 therefore) |
| `;because` | `∵` | Because. (U+2235 because) |

#### Math and logic symbols: Fractions

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;frac12` | `½` | One half. (U+00BD vulgar fraction one half) |
| `;frac13` | `⅓` | One third. (U+2153 vulgar fraction one third) |
| `;frac23` | `⅔` | Two thirds. (U+2154 vulgar fraction two thirds) |
| `;frac14` | `¼` | One quarter. (U+00BC vulgar fraction one quarter) |
| `;frac34` | `¾` | Three quarters. (U+00BE vulgar fraction three quarters) |
| `;frac15` | `⅕` | One fifth. (U+2155 vulgar fraction one fifth) |
| `;frac16` | `⅙` | One sixth. (U+2159 vulgar fraction one sixth) |
| `;frac18` | `⅛` | One eighth. (U+215B vulgar fraction one eighth) |
| `;frac38` | `⅜` | Three eighths. (U+215C vulgar fraction three eighths) |
| `;frac58` | `⅝` | Five eighths. (U+215D vulgar fraction five eighths) |
| `;frac78` | `⅞` | Seven eighths. (U+215E vulgar fraction seven eighths) |

#### Math and logic symbols: Superscripts

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;sup0` | `⁰` | Superscript 0. (U+2070 superscript zero) |
| `;sup1` | `¹` | Superscript 1. (U+00B9 superscript one) |
| `;sup2` | `²` | Superscript 2. (U+00B2 superscript two) |
| `;sup3` | `³` | Superscript 3. (U+00B3 superscript three) |
| `;sup4` | `⁴` | Superscript 4. (U+2074 superscript four) |
| `;sup5` | `⁵` | Superscript 5. (U+2075 superscript five) |
| `;sup6` | `⁶` | Superscript 6. (U+2076 superscript six) |
| `;sup7` | `⁷` | Superscript 7. (U+2077 superscript seven) |
| `;sup8` | `⁸` | Superscript 8. (U+2078 superscript eight) |
| `;sup9` | `⁹` | Superscript 9. (U+2079 superscript nine) |
| `;supplus` | `⁺` | Superscript plus, for ions: Na⁺. (U+207A superscript plus sign) |
| `;supminus` | `⁻` | Superscript minus: Cl⁻, or 10⁻³. (U+207B superscript minus) |
| `;supn` | `ⁿ` | Superscript n: xⁿ. (U+207F superscript latin small letter n) |

#### Math and logic symbols: Subscripts

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;sub0` | `₀` | Subscript 0. (U+2080 subscript zero) |
| `;sub1` | `₁` | Subscript 1. (U+2081 subscript one) |
| `;sub2` | `₂` | Subscript 2: H₂O, CO₂. (U+2082 subscript two) |
| `;sub3` | `₃` | Subscript 3. (U+2083 subscript three) |
| `;sub4` | `₄` | Subscript 4. (U+2084 subscript four) |
| `;sub5` | `₅` | Subscript 5. (U+2085 subscript five) |
| `;sub6` | `₆` | Subscript 6. (U+2086 subscript six) |
| `;sub7` | `₇` | Subscript 7. (U+2087 subscript seven) |
| `;sub8` | `₈` | Subscript 8. (U+2088 subscript eight) |
| `;sub9` | `₉` | Subscript 9. (U+2089 subscript nine) |

### 4. Greek letters

The 24 letters of the Greek alphabet, small and capital, for math, science and fraternity names.

**For:** Students, teachers, scientists and engineers.

**Abbreviations:** a semicolon and the letter's name in English. Start with a capital for the capital letter: `;Delta` gives Δ.

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;alpha` | `α` | Greek small alpha: significance level, angles. (U+03B1 greek small letter alpha) |
| `;beta` | `β` | Greek small beta: beta particles, coefficients. (U+03B2 greek small letter beta) |
| `;gamma` | `γ` | Greek small gamma: gamma rays. (U+03B3 greek small letter gamma) |
| `;delta` | `δ` | Greek small delta: change in (Δ capital). (U+03B4 greek small letter delta) |
| `;epsilon` | `ε` | Greek small epsilon: a small quantity. (U+03B5 greek small letter epsilon) |
| `;zeta` | `ζ` | Greek small zeta. (U+03B6 greek small letter zeta) |
| `;eta` | `η` | Greek small eta. (U+03B7 greek small letter eta) |
| `;theta` | `θ` | Greek small theta: angles. (U+03B8 greek small letter theta) |
| `;iota` | `ι` | Greek small iota. (U+03B9 greek small letter iota) |
| `;kappa` | `κ` | Greek small kappa. (U+03BA greek small letter kappa) |
| `;lambda` | `λ` | Greek small lambda: wavelength. (U+03BB greek small letter lamda) |
| `;greekmu` | `μ` | Greek small mu: mean; the micro prefix is in the Units pack. (U+03BC greek small letter mu) |
| `;nu` | `ν` | Greek small nu. (U+03BD greek small letter nu) |
| `;xi` | `ξ` | Greek small xi. (U+03BE greek small letter xi) |
| `;omicron` | `ο` | Greek small omicron. (U+03BF greek small letter omicron) |
| `;greekpi` | `π` | Greek small pi: 3.14159…. (U+03C0 greek small letter pi) |
| `;rho` | `ρ` | Greek small rho: density. (U+03C1 greek small letter rho) |
| `;sigma` | `σ` | Greek small sigma: standard deviation (Σ capital: sum). (U+03C3 greek small letter sigma) |
| `;tau` | `τ` | Greek small tau: time constant. (U+03C4 greek small letter tau) |
| `;upsilon` | `υ` | Greek small upsilon. (U+03C5 greek small letter upsilon) |
| `;phi` | `φ` | Greek small phi: golden ratio, angles. (U+03C6 greek small letter phi) |
| `;chi` | `χ` | Greek small chi: chi-squared test. (U+03C7 greek small letter chi) |
| `;psi` | `ψ` | Greek small psi: wave function. (U+03C8 greek small letter psi) |
| `;omega` | `ω` | Greek small omega: angular frequency (Ω capital: ohms). (U+03C9 greek small letter omega) |

### 5. Arrows, checks and shapes

Arrows, check marks, ballot boxes, bullets, stars and card suits.

**For:** Anyone making lists, instructions, status reports or plain-text layouts.

**Abbreviations:** a semicolon and the HTML entity name for arrows (`;rarr`), otherwise the character's Unicode name in short (`;checkmark`, `;ballotx`).

These are text symbols, not emoji: they take the colour of the text around them. The Emoji pack has the coloured versions, such as a green check mark button.

#### Arrows, checks and shapes: Arrows

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;rarr` | `→` | Right arrow: "Settings → Accessibility". (U+2192 rightwards arrow) |
| `;larr` | `←` | Left arrow. (U+2190 leftwards arrow) |
| `;uarr` | `↑` | Up arrow. (U+2191 upwards arrow) |
| `;darr` | `↓` | Down arrow. (U+2193 downwards arrow) |
| `;harr` | `↔` | Left right arrow. (U+2194 left right arrow) |
| `;varr` | `↕` | Up down arrow. (U+2195 up down arrow) |
| `;nearr` | `↗` | North-east arrow. (U+2197 north east arrow) |
| `;nwarr` | `↖` | North-west arrow. (U+2196 north west arrow) |
| `;searr` | `↘` | South-east arrow. (U+2198 south east arrow) |
| `;swarr` | `↙` | South-west arrow. (U+2199 south west arrow) |
| `;crarr` | `↵` | Return arrow, for the Enter key. (U+21B5 downwards arrow with corner leftwards) |

#### Arrows, checks and shapes: Checks and boxes

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;checkmark` | `✓` | Check mark. (U+2713 check mark) |
| `;ballotx` | `✗` | Ballot X. (U+2717 ballot x) |
| `;boxempty` | `☐` | Ballot box: an empty check box. (U+2610 ballot box) |
| `;boxcheck` | `☑` | Ballot box with check. (U+2611 ballot box with check) |
| `;boxx` | `☒` | Ballot box with X. (U+2612 ballot box with x) |

#### Arrows, checks and shapes: Bullets and shapes

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;whitebullet` | `◦` | White bullet, for a second-level list. (U+25E6 white bullet) |
| `;squarebullet` | `▪` | Small black square, a bullet. (U+25AA black small square) |
| `;blacksquare` | `■` | Black square. (U+25A0 black square) |
| `;whitesquare` | `□` | White square. (U+25A1 white square) |
| `;blackcircle` | `●` | Black circle. (U+25CF black circle) |
| `;whitecircle` | `○` | White circle. (U+25CB white circle) |
| `;rtriangle` | `▶` | Black right-pointing triangle: a play button or a pointer. (U+25B6 black right-pointing triangle) |
| `;ltriangle` | `◀` | Black left-pointing triangle. (U+25C0 black left-pointing triangle) |
| `;utriangle` | `▲` | Black up-pointing triangle. (U+25B2 black up-pointing triangle) |
| `;dtriangle` | `▼` | Black down-pointing triangle. (U+25BC black down-pointing triangle) |
| `;loz` | `◊` | Lozenge. (U+25CA lozenge) |
| `;blackstar` | `★` | Black star: a filled rating star. (U+2605 black star) |
| `;whitestar` | `☆` | White star: an empty rating star. (U+2606 white star) |

#### Arrows, checks and shapes: Card suits and others

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;suitspade` | `♠` | Black spade suit. (U+2660 black spade suit) |
| `;suitheart` | `♥` | Black heart suit. (U+2665 black heart suit) |
| `;suitdiamond` | `♦` | Black diamond suit. (U+2666 black diamond suit) |
| `;suitclub` | `♣` | Black club suit. (U+2663 black club suit) |
| `;female` | `♀` | Female sign. (U+2640 female sign) |
| `;male` | `♂` | Male sign. (U+2642 male sign) |
| `;telephone` | `☎` | Black telephone, before a phone number. (U+260E black telephone) |
| `;envelope` | `✉` | Envelope, before an email address. (U+2709 envelope) |
| `;scissors` | `✂` | Black scissors: cut here. (U+2702 black scissors) |

### 6. Currency symbols

Currency signs the keyboard lacks, by their three-letter ISO code: ;eur gives €.

**For:** Anyone writing prices, invoices or travel notes, and business writers.

**Abbreviations:** a semicolon and the currency's ISO 4217 code, in small letters (`;eur`, `;gbp`, `;inr`).

Works straight after a number: `20;eur` gives 20€. Whether the sign goes before or after the amount, and with or without a space, depends on the language: 20 € in French and German, €20 in Irish English.

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;eur` | `€` | Euro. (U+20AC euro sign) |
| `;gbp` | `£` | Pound sterling, United Kingdom. (U+00A3 pound sign) |
| `;jpy` | `¥` | Japanese yen. The same sign is used for the Chinese yuan (CNY). (U+00A5 yen sign) |
| `;inr` | `₹` | Indian rupee. (U+20B9 indian rupee sign) |
| `;krw` | `₩` | South Korean won. (U+20A9 won sign) |
| `;rub` | `₽` | Russian ruble. (U+20BD ruble sign) |
| `;try` | `₺` | Turkish lira. (U+20BA turkish lira sign) |
| `;ils` | `₪` | Israeli new shekel. (U+20AA new sheqel sign) |
| `;ngn` | `₦` | Nigerian naira. (U+20A6 naira sign) |
| `;php` | `₱` | Philippine peso. (U+20B1 peso sign) |
| `;thb` | `฿` | Thai baht. (U+0E3F thai currency symbol baht) |
| `;vnd` | `₫` | Vietnamese dong. (U+20AB dong sign) |
| `;uah` | `₴` | Ukrainian hryvnia. (U+20B4 hryvnia sign) |
| `;crc` | `₡` | Costa Rican colón. (U+20A1 colon sign) |
| `;pyg` | `₲` | Paraguayan guaraní. (U+20B2 guarani sign) |
| `;ghs` | `₵` | Ghanaian cedi. (U+20B5 cedi sign) |
| `;kzt` | `₸` | Kazakhstani tenge. (U+20B8 tenge sign) |
| `;mnt` | `₮` | Mongolian tögrög. (U+20AE tugrik sign) |
| `;azn` | `₼` | Azerbaijani manat. (U+20BC manat sign) |
| `;gel` | `₾` | Georgian lari. (U+20BE lari sign) |
| `;bdt` | `৳` | Bangladeshi taka. (U+09F3 bengali rupee sign) |
| `;btc` | `₿` | Bitcoin (not an ISO code; the sign was added to Unicode in 2017). (U+20BF bitcoin sign) |
| `;cent` | `¢` | Cent sign. (U+00A2 cent sign) |
| `;curren` | `¤` | Generic currency sign. (U+00A4 currency sign) |

### 7. Units and measurements

Degrees, squares and cubes, micro units, ohms and other units with characters the keyboard lacks.

**For:** Students, scientists, engineers, weather writers, cooks and anyone writing measurements.

**Abbreviations:** a semicolon and the unit written in plain letters, with 2 or 3 for squared or cubed (`;m2` gives m², `;degc` gives °C).

Works straight after a number: `20;degc` gives 20°C. The SI style puts a space between the number and the unit (20 °C); US weather reports usually close it up (72°F). The micro sign used here (µ, U+00B5) is the one a screen reader says as "micro"; the Greek letter mu looks the same but is read as "mu".

#### Units and measurements: Temperature and angles

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;degree` | `°` | Degree sign, on its own. (U+00B0 degree sign) |
| `;degc` | `°C` | Degrees Celsius. |
| `;degf` | `°F` | Degrees Fahrenheit. |

#### Units and measurements: Area and volume

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;mm2` | `mm²` | Square millimeters. |
| `;cm2` | `cm²` | Square centimeters. |
| `;m2` | `m²` | Square meters. |
| `;km2` | `km²` | Square kilometers. |
| `;in2` | `in²` | Square inches. |
| `;ft2` | `ft²` | Square feet. |
| `;mi2` | `mi²` | Square miles. |
| `;cm3` | `cm³` | Cubic centimeters. |
| `;m3` | `m³` | Cubic meters. |
| `;ft3` | `ft³` | Cubic feet. |

#### Units and measurements: Small units

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;microm` | `µm` | Micrometers (microns). |
| `;microg` | `µg` | Micrograms. In medicine, write "mcg" or the word in full instead. |
| `;microl` | `µL` | Microliters. |
| `;micros` | `µs` | Microseconds. |

#### Units and measurements: Speed, density and acceleration

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;ms2` | `m/s²` | Meters per second squared. |
| `;kgm3` | `kg/m³` | Kilograms per cubic meter. |
| `;gcm3` | `g/cm³` | Grams per cubic centimeter. |

#### Units and measurements: Electricity

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;ohm` | `Ω` | Ohms (Greek capital omega, which Unicode recommends over the ohm sign). (U+03A9 greek capital letter omega) |
| `;kohm` | `kΩ` | Kilohms. |
| `;megohm` | `MΩ` | Megohms. |

#### Units and measurements: Other

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;angstrom` | `Å` | Ångström, 0.1 nanometer. (U+00C5 latin capital letter a with ring above) |
| `;x10` | `×10` | Times ten, for scientific notation: 3×10, then ;sup8. |

### 8. Emoji by name

About 200 of the most used emoji by name, from faces and hands to hearts, weather, animals and food.

**For:** Anyone who writes messages, social posts or chat, and finds the emoji panel slow.

**Abbreviations:** a semicolon and the emoji's name in short, close to the name a screen reader says (`;thumbsup`, `;partyface`).

Quick triggers for the emoji people use most, not a full list. Inkwell's Symbols and Emoji window already reaches every Unicode emoji by name: press Ctrl+Shift+F2 in Inkwell's window, or the Inkwell key and then E from any program, and type part of the name. This pack is for the ones you type often enough to want a trigger.

The list starts from the Unicode Consortium's emoji frequency ranking (the most-used emoji across platforms), adds the everyday groups (weather, animals, food, work), and adds the accessibility emoji. Each note is the emoji's official Unicode name, which is what most screen readers say. Each entry expands as soon as its last letter is typed, but not in the middle of a word. Some programs do not take typed emoji; for those, set the group to arrive as a paste (user guide section 12).

#### Emoji by name: Smiling and laughing faces

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;joy` | `😂` | Face with tears of joy. (U+1F602 face with tears of joy) |
| `;rofl` | `🤣` | Rolling on the floor laughing. (U+1F923 rolling on the floor laughing) |
| `;smile` | `🙂` | Slightly smiling face. (U+1F642 slightly smiling face) |
| `;grin` | `😀` | Grinning face. (U+1F600 grinning face) |
| `;beam` | `😁` | Beaming face with smiling eyes. (U+1F601 grinning face with smiling eyes) |
| `;laughing` | `😆` | Grinning squinting face. (U+1F606 smiling face with open mouth and tightly-closed eyes) |
| `;sweatsmile` | `😅` | Grinning face with sweat. (U+1F605 smiling face with open mouth and cold sweat) |
| `;blush` | `😊` | Smiling face with smiling eyes. (U+1F60A smiling face with smiling eyes) |
| `;halo` | `😇` | Smiling face with halo. (U+1F607 smiling face with halo) |
| `;smilinghearts` | `🥰` | Smiling face with hearts. (U+1F970 smiling face with smiling eyes and three hearts) |
| `;loveeyes` | `😍` | Smiling face with heart-eyes. (U+1F60D smiling face with heart-shaped eyes) |
| `;blowkiss` | `😘` | Face blowing a kiss. (U+1F618 face throwing a kiss) |
| `;savor` | `😋` | Face savoring food. (U+1F60B face savouring delicious food) |
| `;tongue` | `😜` | Winking face with tongue. (U+1F61C face with stuck-out tongue and winking eye) |
| `;zany` | `🤪` | Zany face. (U+1F92A grinning face with one large and one small eye) |
| `;wink` | `😉` | Winking face. (U+1F609 winking face) |
| `;upsidedown` | `🙃` | Upside-down face. (U+1F643 upside-down face) |
| `;melting` | `🫠` | Melting face. (U+1FAE0 melting face) |
| `;hugging` | `🤗` | Smiling face with open hands: often used as a hug. (U+1F917 hugging face) |
| `;handmouth` | `🤭` | Face with hand over mouth. (U+1F92D smiling face with smiling eyes and hand covering mouth) |
| `;shush` | `🤫` | Shushing face. (U+1F92B face with finger covering closed lips) |
| `;thinking` | `🤔` | Thinking face. (U+1F914 thinking face) |
| `;salute` | `🫡` | Saluting face. (U+1FAE1 saluting face) |
| `;cool` | `😎` | Smiling face with sunglasses. (U+1F60E smiling face with sunglasses) |
| `;nerd` | `🤓` | Nerd face. (U+1F913 nerd face) |
| `;cowboyhat` | `🤠` | Cowboy hat face. (U+1F920 face with cowboy hat) |
| `;partyface` | `🥳` | Partying face. (U+1F973 face with party horn and party hat) |

#### Emoji by name: Other faces

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;smirk` | `😏` | Smirking face. (U+1F60F smirking face) |
| `;unamused` | `😒` | Unamused face. (U+1F612 unamused face) |
| `;eyeroll` | `🙄` | Face with rolling eyes. (U+1F644 face with rolling eyes) |
| `;raisedbrow` | `🤨` | Face with raised eyebrow. (U+1F928 face with one eyebrow raised) |
| `;relieved` | `😌` | Relieved face. (U+1F60C relieved face) |
| `;pensive` | `😔` | Pensive face. (U+1F614 pensive face) |
| `;sleeping` | `😴` | Sleeping face. (U+1F634 sleeping face) |
| `;mask` | `😷` | Face with medical mask. (U+1F637 face with medical mask) |
| `;sickface` | `🤒` | Face with thermometer. (U+1F912 face with thermometer) |
| `;mindblown` | `🤯` | Exploding head. (U+1F92F shocked face with exploding head) |
| `;confused` | `😕` | Confused face. (U+1F615 confused face) |
| `;sad` | `🙁` | Slightly frowning face. (U+1F641 slightly frowning face) |
| `;flushed` | `😳` | Flushed face. (U+1F633 flushed face) |
| `;pleading` | `🥺` | Pleading face. (U+1F97A face with pleading eyes) |
| `;holdingtears` | `🥹` | Face holding back tears. (U+1F979 face holding back tears) |
| `;surprised` | `😮` | Face with open mouth. (U+1F62E face with open mouth) |
| `;scream` | `😱` | Face screaming in fear. (U+1F631 face screaming in fear) |
| `;cry` | `😢` | Crying face. (U+1F622 crying face) |
| `;sob` | `😭` | Loudly crying face. (U+1F62D loudly crying face) |
| `;angry` | `😠` | Angry face. (U+1F620 angry face) |
| `;skull` | `💀` | Skull. (U+1F480 skull) |
| `;ghost` | `👻` | Ghost. (U+1F47B ghost) |
| `;poo` | `💩` | Pile of poo. (U+1F4A9 pile of poo) |
| `;seenoevil` | `🙈` | See-no-evil monkey. (U+1F648 see-no-evil monkey) |

#### Emoji by name: Hands and gestures

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;thumbsup` | `👍` | Thumbs up. (U+1F44D thumbs up sign) |
| `;thumbsdown` | `👎` | Thumbs down. (U+1F44E thumbs down sign) |
| `;clap` | `👏` | Clapping hands. (U+1F44F clapping hands sign) |
| `;wave` | `👋` | Waving hand. (U+1F44B waving hand sign) |
| `;pray` | `🙏` | Folded hands: please, or thank you. (U+1F64F person with folded hands) |
| `;okhand` | `👌` | OK hand. (U+1F44C ok hand sign) |
| `;raisedhands` | `🙌` | Raising hands. (U+1F64C person raising both hands in celebration) |
| `;handheart` | `🫶` | Heart hands. (U+1FAF6 heart hands) |
| `;handshake` | `🤝` | Handshake. (U+1F91D handshake) |
| `;victory` | `✌️` | Victory hand. (U+270C victory hand; U+FE0F variation selector-16) |
| `;crossedfingers` | `🤞` | Crossed fingers. (U+1F91E hand with index and middle fingers crossed) |
| `;loveyou` | `🤟` | Love-you gesture: I love you in American Sign Language. (U+1F91F i love you hand sign) |
| `;fistbump` | `👊` | Oncoming fist. (U+1F44A fisted hand sign) |
| `;stophand` | `✋` | Raised hand. (U+270B raised hand) |
| `;pointright` | `👉` | Backhand index pointing right. (U+1F449 white right pointing backhand index) |
| `;pointleft` | `👈` | Backhand index pointing left. (U+1F448 white left pointing backhand index) |
| `;flexed` | `💪` | Flexed biceps. (U+1F4AA flexed biceps) |
| `;writing` | `✍️` | Writing hand. (U+270D writing hand; U+FE0F variation selector-16) |

#### Emoji by name: People

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;shrug` | `🤷` | Person shrugging. (U+1F937 shrug) |
| `;facepalm` | `🤦` | Person facepalming. (U+1F926 face palm) |
| `;raisinghand` | `🙋` | Person raising hand. (U+1F64B happy person raising one hand) |
| `;bow` | `🙇` | Person bowing. (U+1F647 person bowing deeply) |
| `;dancer` | `💃` | Woman dancing. (U+1F483 dancer) |
| `;baby` | `👶` | Baby. (U+1F476 baby) |
| `;technologist` | `🧑‍💻` | Technologist (several characters joined). (U+1F9D1 adult; U+200D zero width joiner; U+1F4BB personal computer) |
| `;teacher` | `🧑‍🏫` | Teacher (several characters joined). (U+1F9D1 adult; U+200D zero width joiner; U+1F3EB school) |
| `;student` | `🧑‍🎓` | Student (several characters joined). (U+1F9D1 adult; U+200D zero width joiner; U+1F393 graduation cap) |
| `;eyes` | `👀` | Eyes: I am looking at it. (U+1F440 eyes) |
| `;brain` | `🧠` | Brain. (U+1F9E0 brain) |

#### Emoji by name: Accessibility

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;wheelchair` | `♿` | Wheelchair symbol. (U+267F wheelchair symbol) |
| `;guidedog` | `🦮` | Guide dog. (U+1F9AE guide dog) |
| `;servicedog` | `🐕‍🦺` | Service dog (several characters joined). (U+1F415 dog; U+200D zero width joiner; U+1F9BA safety vest) |
| `;whitecane` | `🦯` | White cane. (U+1F9AF probing cane) |
| `;personcane` | `🧑‍🦯` | Person with white cane (several characters joined). (U+1F9D1 adult; U+200D zero width joiner; U+1F9AF probing cane) |
| `;hearingaid` | `🦻` | Ear with hearing aid. (U+1F9BB ear with hearing aid) |
| `;deafperson` | `🧏` | Deaf person. (U+1F9CF deaf person) |
| `;manualchair` | `🦽` | Manual wheelchair. (U+1F9BD manual wheelchair) |
| `;powerchair` | `🦼` | Motorized wheelchair. (U+1F9BC motorized wheelchair) |

#### Emoji by name: Hearts

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;heart` | `❤️` | Red heart. (U+2764 heavy black heart; U+FE0F variation selector-16) |
| `;orangeheart` | `🧡` | Orange heart. (U+1F9E1 orange heart) |
| `;yellowheart` | `💛` | Yellow heart. (U+1F49B yellow heart) |
| `;greenheart` | `💚` | Green heart. (U+1F49A green heart) |
| `;blueheart` | `💙` | Blue heart. (U+1F499 blue heart) |
| `;purpleheart` | `💜` | Purple heart. (U+1F49C purple heart) |
| `;blackheart` | `🖤` | Black heart. (U+1F5A4 black heart) |
| `;whiteheart` | `🤍` | White heart. (U+1F90D white heart) |
| `;twohearts` | `💕` | Two hearts. (U+1F495 two hearts) |
| `;sparklingheart` | `💖` | Sparkling heart. (U+1F496 sparkling heart) |
| `;cupid` | `💘` | Heart with arrow. (U+1F498 heart with arrow) |
| `;brokenheart` | `💔` | Broken heart. (U+1F494 broken heart) |

#### Emoji by name: Celebration

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;tada` | `🎉` | Party popper: congratulations. (U+1F389 party popper) |
| `;balloon` | `🎈` | Balloon. (U+1F388 balloon) |
| `;gift` | `🎁` | Wrapped gift. (U+1F381 wrapped present) |
| `;cake` | `🎂` | Birthday cake. (U+1F382 birthday cake) |
| `;clinking` | `🥂` | Clinking glasses. (U+1F942 clinking glasses) |
| `;xmastree` | `🎄` | Christmas tree. (U+1F384 christmas tree) |
| `;pumpkin` | `🎃` | Jack-o-lantern. (U+1F383 jack-o-lantern) |
| `;trophy` | `🏆` | Trophy. (U+1F3C6 trophy) |
| `;sparkles` | `✨` | Sparkles: new, or special. (U+2728 sparkles) |
| `;star` | `⭐` | Star. (U+2B50 white medium star) |
| `;glowingstar` | `🌟` | Glowing star. (U+1F31F glowing star) |
| `;fire` | `🔥` | Fire: excellent. (U+1F525 fire) |
| `;hundred` | `💯` | Hundred points: completely agree. (U+1F4AF hundred points symbol) |

#### Emoji by name: Symbols and status

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;checkbutton` | `✅` | Check mark button: done. (U+2705 white heavy check mark) |
| `;crossmark` | `❌` | Cross mark: not done, or no. (U+274C cross mark) |
| `;warning` | `⚠️` | Warning. (U+26A0 warning sign; U+FE0F variation selector-16) |
| `;noentry` | `⛔` | No entry. (U+26D4 no entry) |
| `;prohibited` | `🚫` | Prohibited. (U+1F6AB no entry sign) |
| `;question` | `❓` | Red question mark. (U+2753 black question mark ornament) |
| `;exclaim` | `❗` | Red exclamation mark. (U+2757 heavy exclamation mark symbol) |
| `;redcircle` | `🔴` | Red circle. (U+1F534 large red circle) |
| `;greencircle` | `🟢` | Green circle. (U+1F7E2 large green circle) |
| `;bulb` | `💡` | Light bulb: an idea or a tip. (U+1F4A1 electric light bulb) |
| `;bell` | `🔔` | Bell. (U+1F514 bell) |
| `;pushpin` | `📌` | Pushpin. (U+1F4CC pushpin) |
| `;speechballoon` | `💬` | Speech balloon. (U+1F4AC speech balloon) |
| `;boom` | `💥` | Collision. (U+1F4A5 collision symbol) |
| `;recycle` | `♻️` | Recycling symbol. (U+267B black universal recycling symbol; U+FE0F variation selector-16) |
| `;rocket` | `🚀` | Rocket: launched. (U+1F680 rocket) |
| `;hourglass` | `⏳` | Hourglass not done. (U+23F3 hourglass with flowing sand) |
| `;alarm` | `⏰` | Alarm clock. (U+23F0 alarm clock) |

#### Emoji by name: Work, home and media

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;memo` | `📝` | Memo. (U+1F4DD memo) |
| `;calendar` | `📅` | Calendar. (U+1F4C5 calendar) |
| `;emailicon` | `📧` | E-mail. (U+1F4E7 e-mail symbol) |
| `;chainlink` | `🔗` | Link. (U+1F517 link symbol) |
| `;lock` | `🔒` | Locked. (U+1F512 lock) |
| `;keyemoji` | `🔑` | Key. (U+1F511 key) |
| `;gear` | `⚙️` | Gear. (U+2699 gear; U+FE0F variation selector-16) |
| `;magnify` | `🔍` | Magnifying glass tilted left. (U+1F50D left-pointing magnifying glass) |
| `;trash` | `🗑️` | Wastebasket. (U+1F5D1 wastebasket; U+FE0F variation selector-16) |
| `;pencil` | `✏️` | Pencil. (U+270F pencil; U+FE0F variation selector-16) |
| `;openbook` | `📖` | Open book. (U+1F4D6 open book) |
| `;books` | `📚` | Books. (U+1F4DA books) |
| `;barchart` | `📊` | Bar chart. (U+1F4CA bar chart) |
| `;chartup` | `📈` | Chart increasing. (U+1F4C8 chart with upwards trend) |
| `;moneybag` | `💰` | Money bag. (U+1F4B0 money bag) |
| `;cart` | `🛒` | Shopping cart. (U+1F6D2 shopping trolley) |
| `;phone` | `📞` | Telephone receiver. (U+1F4DE telephone receiver) |
| `;mobile` | `📱` | Mobile phone. (U+1F4F1 mobile phone) |
| `;laptop` | `💻` | Laptop. (U+1F4BB personal computer) |
| `;camera` | `📷` | Camera. (U+1F4F7 camera) |
| `;speakerloud` | `🔊` | Speaker high volume. (U+1F50A speaker with three sound waves) |
| `;microphone` | `🎙️` | Studio microphone: podcasts. (U+1F399 studio microphone; U+FE0F variation selector-16) |
| `;karaoke` | `🎤` | Microphone: singing. (U+1F3A4 microphone) |
| `;headphone` | `🎧` | Headphone. (U+1F3A7 headphone) |
| `;radioset` | `📻` | Radio. (U+1F4FB radio) |
| `;singlenote` | `🎵` | Musical note. (U+1F3B5 musical note) |
| `;notes` | `🎶` | Musical notes. (U+1F3B6 multiple musical notes) |
| `;piano` | `🎹` | Musical keyboard: piano. (U+1F3B9 musical keyboard) |
| `;coffee` | `☕` | Hot beverage. (U+2615 hot beverage) |
| `;house` | `🏠` | House. (U+1F3E0 house building) |
| `;airplane` | `✈️` | Airplane. (U+2708 airplane; U+FE0F variation selector-16) |
| `;automobile` | `🚗` | Automobile. (U+1F697 automobile) |

#### Emoji by name: Weather and nature

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;sunny` | `☀️` | Sun. (U+2600 black sun with rays; U+FE0F variation selector-16) |
| `;partlycloudy` | `⛅` | Sun behind cloud. (U+26C5 sun behind cloud) |
| `;cloudy` | `☁️` | Cloud. (U+2601 cloud; U+FE0F variation selector-16) |
| `;rainy` | `🌧️` | Cloud with rain. (U+1F327 cloud with rain; U+FE0F variation selector-16) |
| `;umbrella` | `☔` | Umbrella with rain drops. (U+2614 umbrella with rain drops) |
| `;lightning` | `⚡` | High voltage. (U+26A1 high voltage sign) |
| `;snowflake` | `❄️` | Snowflake. (U+2744 snowflake; U+FE0F variation selector-16) |
| `;snowman` | `⛄` | Snowman without snow. (U+26C4 snowman without snow) |
| `;tornado` | `🌪️` | Tornado. (U+1F32A cloud with tornado; U+FE0F variation selector-16) |
| `;thermometer` | `🌡️` | Thermometer. (U+1F321 thermometer; U+FE0F variation selector-16) |
| `;rainbow` | `🌈` | Rainbow. (U+1F308 rainbow) |
| `;crescent` | `🌙` | Crescent moon. (U+1F319 crescent moon) |
| `;globe` | `🌍` | Globe showing Europe-Africa. (U+1F30D earth globe europe-africa) |
| `;oceanwave` | `🌊` | Water wave. (U+1F30A water wave) |
| `;rose` | `🌹` | Rose. (U+1F339 rose) |
| `;sunflower` | `🌻` | Sunflower. (U+1F33B sunflower) |
| `;bouquet` | `💐` | Bouquet. (U+1F490 bouquet) |
| `;tree` | `🌳` | Deciduous tree. (U+1F333 deciduous tree) |
| `;fourleaf` | `🍀` | Four leaf clover. (U+1F340 four leaf clover) |

#### Emoji by name: Animals

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;dog` | `🐶` | Dog face. (U+1F436 dog face) |
| `;cat` | `🐱` | Cat face. (U+1F431 cat face) |
| `;fox` | `🦊` | Fox. (U+1F98A fox face) |
| `;bear` | `🐻` | Bear. (U+1F43B bear face) |
| `;panda` | `🐼` | Panda. (U+1F43C panda face) |
| `;cowface` | `🐮` | Cow face. (U+1F42E cow face) |
| `;pig` | `🐷` | Pig face. (U+1F437 pig face) |
| `;unicorn` | `🦄` | Unicorn. (U+1F984 unicorn face) |
| `;bird` | `🐦` | Bird. (U+1F426 bird) |
| `;butterfly` | `🦋` | Butterfly. (U+1F98B butterfly) |
| `;honeybee` | `🐝` | Honeybee. (U+1F41D honeybee) |

#### Emoji by name: Food and drink

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;pizza` | `🍕` | Pizza. (U+1F355 slice of pizza) |
| `;burger` | `🍔` | Hamburger. (U+1F354 hamburger) |
| `;taco` | `🌮` | Taco. (U+1F32E taco) |
| `;sushi` | `🍣` | Sushi. (U+1F363 sushi) |
| `;redapple` | `🍎` | Red apple. (U+1F34E red apple) |
| `;strawberry` | `🍓` | Strawberry. (U+1F353 strawberry) |
| `;doughnut` | `🍩` | Doughnut. (U+1F369 doughnut) |
| `;chocolate` | `🍫` | Chocolate bar. (U+1F36B chocolate bar) |
| `;icecream` | `🍦` | Soft ice cream. (U+1F366 soft ice cream) |
| `;teacup` | `🍵` | Teacup without handle. (U+1F375 teacup without handle) |
| `;wine` | `🍷` | Wine glass. (U+1F377 wine glass) |
| `;beer` | `🍺` | Beer mug. (U+1F37A beer mug) |

#### Emoji by name: Flags

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;flagus` | `🇺🇸` | Flag: United States. (U+1F1FA regional indicator symbol letter u; U+1F1F8 regional indicator symbol letter s) |
| `;flaguk` | `🇬🇧` | Flag: United Kingdom. (U+1F1EC regional indicator symbol letter g; U+1F1E7 regional indicator symbol letter b) |
| `;flagca` | `🇨🇦` | Flag: Canada. (U+1F1E8 regional indicator symbol letter c; U+1F1E6 regional indicator symbol letter a) |
| `;flagau` | `🇦🇺` | Flag: Australia. (U+1F1E6 regional indicator symbol letter a; U+1F1FA regional indicator symbol letter u) |
| `;prideflag` | `🏳️‍🌈` | Rainbow flag (several characters joined). |
| `;chequered` | `🏁` | Chequered flag. (U+1F3C1 chequered flag) |

### 9. Help desk and support replies

Greetings, questions, troubleshooting steps and closings for support tickets and chat, including assistive technology support.

**For:** Help desks, customer support staff, assistive technology trainers and anyone answering questions by email or chat.

**Abbreviations:** `;hd` and a short word: `;hdthanks`, `;hdclose`.

Replies that name the customer ask for the name once and use it everywhere it appears. Fields with a starting value, such as `${field:Ticket number=}`, can be left empty.

#### Help desk and support replies: Opening

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;hdhi` | `Hello ${field:Customer name},\n\nThank you for contacting ${field:Team name; remember}. ` | Opening line of a reply; remembers your team name. |
| `;hdthanks` | `Thank you for getting in touch, and for the detail you gave. It helps a lot.` | Thanks for a clear report. |
| `;hdsorry` | `I am sorry for the trouble this has caused, and thank you for your patience while we look into it.` | Apology for a problem. |
| `;hdwait` | `Thank you for waiting. ` | After a hold in chat. |
| `;hdgot` | `I have received your request and opened ticket ${field:Ticket number}. We will reply within ${field:Reply time=one working day}.` | Acknowledge a new ticket. |
| `;hdlooking` | `I am looking into this now and will update you by ${field:Update by=the end of the day}.` | Holding reply with a time. |

#### Help desk and support replies: Questions to ask

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;hdwhich` | `So that I can help, could you tell me:\n\n- Which version of Windows you use (for example Windows 11 24H2)\n- Which program and version this happens in\n- Whether you use a screen reader or magnifier, and which version\n- What you expected to happen, and what happened instead\n` | The standard set of questions. |
| `;hdsteps` | `Could you tell me the exact steps that lead to the problem, one per line, starting from when you open the program?` | Ask for steps to reproduce. |
| `;hdwhen` | `When did this start? Did anything change around that time, such as an update, a new program or a new device?` | Ask what changed. |
| `;hdmsg` | `If an error message appears, could you copy its exact words into your reply? With a screen reader, the reader's "read window" or "read dialog" command often reads it in full.` | Ask for the exact error text. |
| `;hdsr` | `Which screen reader and version are you using, and which speech synthesizer or braille display?` | Ask about the assistive technology. |
| `;hdkbd` | `Are you using the keyboard, a mouse, touch, speech input or a switch?` | Ask how they control the computer. |
| `;hdother` | `Does the same thing happen in another program, or with another account on the same computer?` | Narrow the problem down. |
| `;hdcontact` | `What is the best way and time to reach you: email, phone or a remote session?` | Ask how to reach them. |

#### Help desk and support replies: Troubleshooting steps

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;hdrestart` | `Please restart the computer (Start, then Power, then Restart), then try again. A restart clears many temporary problems.` | Ask for a restart. |
| `;hdupdate` | `Please check for updates: open Settings with Windows+I, choose Windows Update, then Check for updates. Install anything offered and restart.` | Windows Update steps. |
| `;hdversion` | `To find the version, open the program's Help menu and choose About. The version number is near the top.` | How to find a version number. |
| `;hdcache` | `Please clear the browser's cache: press Ctrl+Shift+Delete, choose Cached images and files, then Clear data. Then reload the page with Ctrl+F5.` | Clear browser cache (Chrome and Edge wording). |
| `;hdprivate` | `Could you try the same page in a private window (Ctrl+Shift+N in Chrome and Edge, Ctrl+Shift+P in Firefox)? That rules out an extension.` | Rule out browser extensions. |
| `;hdscreenshot` | `If you can, please send a screenshot: press Windows+Shift+S, choose an area or the whole screen, then paste it into your reply with Ctrl+V.` | How to take a screenshot. |
| `;hdremote` | `If you agree, I can connect to your computer to look at this with you. I will send a link and a code, and nothing happens until you accept it.` | Offer a remote session. |
| `;hdreinstall` | `Please uninstall the program from Settings, Apps, Installed apps, restart the computer, then install the latest version from ${field:Download address=https://}.` | Clean reinstall steps. |

#### Help desk and support replies: Status and hand-off

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;hdescalate` | `I have passed this to ${field:Team=our specialist team}, who will contact you directly. Your ticket number is ${field:Ticket number}.` | Escalation. |
| `;hdknown` | `This is a known problem, and our developers are working on a fix. I will let you know as soon as it is available.` | Known issue. |
| `;hdworkaround` | `Until it is fixed, this works around it:\n\n${area:Workaround steps}` | Offer a workaround. |
| `;hdfixed` | `Good news: this is fixed in version ${field:Version}, released ${date}. To get it, ${field:How to update=check for updates in the Help menu}.` | Fix released. |
| `;hdcheckin` | `I wanted to check how things are going since my last message. Is the problem solved, or is there anything else I can do?` | Follow-up check-in. |
| `;hdnoreply` | `I have not heard back, so I will close this ticket on ${date+7d:dddd, MMMM d}. Reply at any time and it will reopen.` | No reply: closing in a week. |
| `;hdfeature` | `Thank you for the suggestion. I have passed it to the product team as a feature request. I cannot promise when or whether it will be added, but every request is read.` | Feature request received. |
| `;hdaccessible` | `Thank you for telling us about this accessibility barrier. I have logged it as a bug, not a feature request, because the product should work with your assistive technology.` | Accessibility bug report received. |

#### Help desk and support replies: Closing

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;hdanything` | `Is there anything else I can help you with today?` | Before closing a chat. |
| `;hdresolved` | `I am glad that is working now. I will mark this ticket as resolved; reply to this message if it comes back.` | Resolved. |
| `;hdbye` | `Kind regards,\n${field:Your name; remember}\n${field:Team name; remember}` | Sign-off; remembers your name and team. |
| `;hdsurvey` | `You may receive a short survey about this conversation. It takes about a minute, and every answer is read.` | Survey notice. |

### 10. Email openings, closings and signatures

Greetings, everyday sentences, sign-offs and a signature with fill-in fields.

**For:** Everyone who writes a lot of email, at work or at home.

**Abbreviations:** `;em` and a short word: `;emhi`, `;emregards`.

The signature entries remember what you typed the first time (`; remember`), so the form is already filled in from then on and Enter accepts it.

#### Email openings, closings and signatures: Greetings

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;emhi` | `Hi ${field:Name},\n\n` | Informal greeting. |
| `;emhello` | `Hello ${field:Name},\n\n` | Neutral greeting. |
| `;emdear` | `Dear ${field:Name},\n\n` | Formal greeting. |
| `;emall` | `Hello everyone,\n\n` | To a group. |
| `;emconcern` | `To whom it may concern,\n\n` | When you do not know who will read it. |
| `;emmorning` | `Good morning ${field:Name},\n\n` | Morning greeting. |
| `;emafternoon` | `Good afternoon ${field:Name},\n\n` | Afternoon greeting. |

#### Email openings, closings and signatures: Everyday sentences

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;emhope` | `I hope you are well.` | Polite opener. |
| `;emthanks` | `Thank you for your email.` | Acknowledging a message. |
| `;emquick` | `Thank you for the quick reply.` | Acknowledging a fast answer. |
| `;emfollow` | `I am following up on my email of ${field:Date sent}, about ${field:Subject}.` | Polite follow-up. |
| `;emattach` | `I have attached ${field:What is attached}.` | Attachment mention. |
| `;emforgot` | `Apologies, I forgot the attachment. Here it is.` | The forgotten attachment. |
| `;emlet` | `Please let me know if you have any questions.` | Invitation to ask. |
| `;emlook` | `I look forward to hearing from you.` | Looking forward. |
| `;emconfirm` | `Could you confirm that this works for you?` | Ask for confirmation. |
| `;emavail` | `I am available on ${field:Days and times}. Please let me know what suits you.` | Offer times. |
| `;emdelay` | `Sorry for the slow reply.` | Late reply. |
| `;emintro` | `I would like to introduce ${field:Person}, who ${field:Why you are introducing them}. I will let you take it from here.` | Introducing two people. |
| `;emooo` | `Thank you for your email. I am out of the office until ${datefield:Back on=+7d}, with limited access to email. For anything urgent, please contact ${field:Colleague and address}.` | Out-of-office reply. |
| `;emaccess` | `If you need this information in another format, such as large print, braille or an accessible document, please let me know.` | Offer accessible formats. |
| `;emformat` | `I use a screen reader, so plain text or an accessible Word document works best for me. Scanned PDFs and images of text are hard for me to read.` | Ask for accessible attachments. |

#### Email openings, closings and signatures: Closings

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;emregards` | `Kind regards,\n${field:Your name; remember}` | Kind regards (common in UK and business). |
| `;embest` | `Best,\n${field:Your name; remember}` | Short, friendly close (common in US). |
| `;emwishes` | `Best wishes,\n${field:Your name; remember}` | Warm close. |
| `;emsincerely` | `Sincerely,\n${field:Your name; remember}` | Formal close (US). UK letters to a named person use "Yours sincerely". |
| `;emfaithfully` | `Yours faithfully,\n${field:Your name; remember}` | UK formal close when the greeting was "Dear Sir or Madam". |
| `;emthx` | `Thanks,\n${field:Your name; remember}` | Informal close. |
| `;emcheers` | `Cheers,\n${field:Your name; remember}` | Very informal close. |

#### Email openings, closings and signatures: Signatures

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;emsig` | `${field:Your name; remember}\n${field:Job title; remember}\n${field:Organization; remember}\n${field:Phone; remember}` | Full signature, filled once and remembered. |
| `;emshortsig` | `${field:Your name; remember}\n${field:Phone; remember}` | Short signature. |
| `;empronouns` | `${field:Your name; remember} (${choice:Pronouns\|she/her\|he/him\|they/them})` | Name with pronouns. |

### 11. Keyboard instructions for Windows

Plain sentences that tell someone which keys to press in Windows 11, for training notes and support replies.

**For:** Assistive technology trainers, help desks, teachers and anyone writing keyboard instructions.

**Abbreviations:** `;kb` and the action: `;kbcopy`, `;kbsettings`.

Each entry is one complete instruction, written the same way: "Press", the keys joined with plus signs, then what happens. Keys are for Windows 11 and work whether or not a screen reader is running; screen-reader commands are left out because they differ between products.

#### Keyboard instructions for Windows: Editing

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;kbcopy` | `Press Ctrl+C to copy.` | Copy. |
| `;kbcut` | `Press Ctrl+X to cut.` | Cut. |
| `;kbpaste` | `Press Ctrl+V to paste.` | Paste. |
| `;kbundo` | `Press Ctrl+Z to undo.` | Undo. |
| `;kbredo` | `Press Ctrl+Y to redo.` | Redo. |
| `;kball` | `Press Ctrl+A to select everything.` | Select all. |
| `;kbselect` | `Hold Shift and use the arrow keys to select text. Add Ctrl to select a word at a time.` | Selecting with the keyboard. |
| `;kbfind` | `Press Ctrl+F to find text.` | Find. |
| `;kbsave` | `Press Ctrl+S to save.` | Save. |
| `;kbprint` | `Press Ctrl+P to print.` | Print. |
| `;kbclipboard` | `Press Windows+V to open clipboard history. The first time, Windows asks you to turn it on.` | Clipboard history. |
| `;kbemoji` | `Press Windows+Period to open the emoji panel.` | Emoji panel. |
| `;kbdictate` | `Press Windows+H to start voice typing.` | Voice typing. |

#### Keyboard instructions for Windows: Moving around

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;kbtab` | `Press Tab to move to the next control, and Shift+Tab to move back.` | Tab order. |
| `;kbmenu` | `Press Alt, or F10, to move to the menu bar.` | Menu bar. |
| `;kbcontext` | `Press the Applications key, or Shift+F10, to open the context menu.` | Context menu. |
| `;kbpanes` | `Press F6 to move between the parts of a window, such as the address bar and the page.` | Moving between panes. |
| `;kbtop` | `Press Ctrl+Home to go to the top, and Ctrl+End to go to the bottom.` | Top and bottom of a document. |
| `;kbaddress` | `Press Ctrl+L, or Alt+D, to move to the browser's address bar.` | Browser address bar. |
| `;kbbrowsertab` | `Press Ctrl+Tab to move to the next browser tab, and Ctrl+W to close the tab.` | Browser tabs. |
| `;kbrefresh` | `Press F5 to refresh the page.` | Refresh. |

#### Keyboard instructions for Windows: Windows and programs

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;kbstart` | `Press the Windows key to open Start, then type the name of the program and press Enter.` | Start a program. |
| `;kbswitch` | `Hold Alt and press Tab to switch between open windows.` | Switch windows. |
| `;kbclose` | `Press Alt+F4 to close the window.` | Close a window. |
| `;kbdesktop` | `Press Windows+D to show the desktop, and press it again to bring the windows back.` | Show the desktop. |
| `;kbminimize` | `Press Windows+M to minimize all windows.` | Minimize all. |
| `;kbexplorer` | `Press Windows+E to open File Explorer.` | File Explorer. |
| `;kbsettings` | `Press Windows+I to open Settings.` | Settings. |
| `;kbrun` | `Press Windows+R to open the Run box.` | Run box. |
| `;kbtask` | `Press Ctrl+Shift+Escape to open Task Manager.` | Task Manager. |
| `;kbtray` | `Press Windows+B to move to the notification area (system tray), then use the arrow keys.` | System tray. |
| `;kbnotify` | `Press Windows+N to open notifications and the calendar.` | Notification center (Windows 11). |
| `;kbquick` | `Press Windows+A to open Quick Settings, for Wi-Fi, Bluetooth and volume.` | Quick Settings (Windows 11). |
| `;kbwinx` | `Press Windows+X to open the Quick Link menu, with Device Manager, Terminal and Power options.` | Quick Link menu. |
| `;kbaccess` | `Press Windows+U to open the Accessibility settings.` | Accessibility settings. |
| `;kblock` | `Press Windows+L to lock the computer.` | Lock. |
| `;kbsnip` | `Press Windows+Shift+S to take a screenshot of part of the screen. It goes to the clipboard.` | Screenshot. |
| `;kbvirtual` | `Press Windows+Ctrl+D to make a new virtual desktop, and Windows+Ctrl+Left or Right Arrow to move between desktops.` | Virtual desktops. |

### 12. Accessibility and assistive technology terms

Accessibility laws, standards, organizations and assistive technology terms, spelled out with their acronyms.

**For:** Accessibility professionals, assistive technology users and trainers, teachers, and anyone writing about disability.

**Abbreviations:** `;ax` and the acronym or a short word: `;axaria`, `;axvpat`.

Most entries type the full name with the acronym after it in brackets, which is the usual style for the first time a term appears in a document.

#### Accessibility and assistive technology terms: Standards and guidelines

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;axa11y` | `accessibility (a11y)` | "a11y" is a numeronym: a, 11 letters, y. |
| `;axwcag` | `Web Content Accessibility Guidelines (WCAG) 2.2` | Current W3C Recommendation (October 2023). |
| `;axaria` | `Accessible Rich Internet Applications (ARIA)` | WAI-ARIA. |
| `;axwai` | `Web Accessibility Initiative (WAI)` | Part of the W3C. |
| `;axw3c` | `World Wide Web Consortium (W3C)` | Spelled out. |
| `;axatag` | `Authoring Tool Accessibility Guidelines (ATAG)` | Spelled out. |
| `;axuaag` | `User Agent Accessibility Guidelines (UAAG)` | Spelled out. |
| `;axen549` | `EN 301 549` | The European accessibility standard for ICT products and services. |
| `;axpdfua` | `PDF/UA (ISO 14289)` | PDF/Universal Accessibility. |
| `;axdaisy` | `Digital Accessible Information System (DAISY)` | Accessible talking-book format and consortium. |
| `;axacr` | `Accessibility Conformance Report (ACR)` | The completed report. |
| `;axvpat` | `Voluntary Product Accessibility Template (VPAT)` | The template an ACR is written on. |

#### Accessibility and assistive technology terms: Laws and treaties

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;ax508` | `Section 508 of the Rehabilitation Act` | US federal ICT accessibility. |
| `;ax504` | `Section 504 of the Rehabilitation Act` | US: programs receiving federal funds. |
| `;axada` | `Americans with Disabilities Act (ADA)` | US. |
| `;axidea` | `Individuals with Disabilities Education Act (IDEA)` | US special education law. |
| `;axeaa` | `European Accessibility Act (EAA)` | EU; applies from June 28, 2025. |
| `;axaoda` | `Accessibility for Ontarians with Disabilities Act (AODA)` | Ontario, Canada. |
| `;axcrpd` | `United Nations Convention on the Rights of Persons with Disabilities (CRPD)` | Spelled out. |
| `;axmarrakesh` | `Marrakesh Treaty to Facilitate Access to Published Works for Persons Who Are Blind, Visually Impaired, or Otherwise Print Disabled` | The full title of the Marrakesh Treaty (2013). |

#### Accessibility and assistive technology terms: Organizations and services

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;axnls` | `National Library Service for the Blind and Print Disabled (NLS)` | Library of Congress, US. The name since 2019. |
| `;axbard` | `Braille and Audio Reading Download (BARD)` | NLS download service. |
| `;axiep` | `Individualized Education Program (IEP)` | US school plan under IDEA. |
| `;axcart` | `Communication Access Realtime Translation (CART)` | Live captioning by a person. |
| `;axasl` | `American Sign Language (ASL)` | Spelled out. |
| `;axbsl` | `British Sign Language (BSL)` | Spelled out. |
| `;axudl` | `Universal Design for Learning (UDL)` | Spelled out. |
| `;axuniversal` | `universal design` | Design usable by everyone without adaptation. |

#### Accessibility and assistive technology terms: Assistive technology

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;axassistive` | `assistive technology (AT)` | Spelled out. |
| `;axsr` | `screen reader` | Spelled out. |
| `;axmagnifier` | `screen magnification software` | Spelled out. |
| `;axbd` | `refreshable braille display` | Spelled out. |
| `;axvideomag` | `video magnifier (also called a CCTV)` | Desktop or handheld camera magnifier. |
| `;axocr` | `optical character recognition (OCR)` | Spelled out. |
| `;axtts` | `text-to-speech (TTS)` | Spelled out. |
| `;axstt` | `speech recognition (speech-to-text)` | Spelled out. |
| `;axaac` | `augmentative and alternative communication (AAC)` | Spelled out. |
| `;axswitch` | `switch access` | Control with one or two switches. |
| `;axeyegaze` | `eye-gaze system` | Control by where the eyes look. |

#### Accessibility and assistive technology terms: How assistive technology works

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;axbrowse` | `browse mode (also called virtual cursor or reading mode)` | Screen-reader mode for reading a page. |
| `;axformsmode` | `focus mode (also called forms mode)` | Screen-reader mode for typing into controls. |
| `;axname` | `accessible name` | What assistive technology calls a control. |
| `;axdesc` | `accessible description` | Extra information after the name. |
| `;axtree` | `accessibility tree` | What the browser or app exposes to assistive technology. |
| `;axuia` | `Microsoft UI Automation (UIA)` | Windows accessibility API. |
| `;axmsaa` | `Microsoft Active Accessibility (MSAA)` | Older Windows accessibility API. |
| `;axia2` | `IAccessible2` | Accessibility API used by browsers on Windows. |
| `;axlandmark` | `landmark region` | Main, navigation, banner and so on. |
| `;axlive` | `live region` | Content a screen reader announces when it changes. |
| `;axfocusring` | `visible focus indicator` | Spelled out. |
| `;axskip` | `skip link` | "Skip to main content". |
| `;axalt` | `alternative text (alt text)` | Spelled out. |
| `;axcontrast` | `contrast ratio` | Such as 4.5:1. |
| `;axtrap` | `keyboard trap` | Spelled out. |
| `;axthemes` | `contrast themes (formerly high contrast mode)` | Windows 11 naming. |

#### Accessibility and assistive technology terms: Language about disability

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;axpwd` | `people with disabilities` | Spelled out. |
| `;axpfl` | `person-first language` | "A person who is blind". |
| `;axifl` | `identity-first language` | "A blind person"; preferred by many blind people. |
| `;axblv` | `blind and low vision (BLV)` | Spelled out. |
| `;axdhh` | `Deaf and hard of hearing (DHH)` | Capital D Deaf refers to Deaf culture. |
| `;axprintdis` | `print disability` | Unable to read standard print. |

### 13. WCAG 2.2 success criteria

Every WCAG 2.2 success criterion by number, with its exact name and level, for reports and tickets.

**For:** Accessibility auditors, developers, testers, product owners and anyone writing accessibility reports.

**Abbreviations:** `;wc` and four digits: the principle, the guideline, then the criterion number in two digits. So 1.4.3 is `;wc1403` and 1.4.10 is `;wc1410`. The two-digit ending keeps `;wc141` from being the start of 1.4.10 to 1.4.13.

All 86 success criteria of WCAG 2.2. The expansion is the number, the official name and the level, such as "1.4.3 Contrast (Minimum) (Level AA)". The note is a short plain summary, not the normative text. 4.1.1 Parsing is left out because WCAG 2.2 removed it as obsolete.

#### WCAG 2.2 success criteria: Principle 1, Perceivable

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;wc1101` | `1.1.1 Non-text Content (Level A)` | Level A. Text alternatives for images and other non-text content. |
| `;wc1201` | `1.2.1 Audio-only and Video-only (Prerecorded) (Level A)` | Level A. A transcript or audio track. |
| `;wc1202` | `1.2.2 Captions (Prerecorded) (Level A)` | Level A. Captions for recorded video. |
| `;wc1203` | `1.2.3 Audio Description or Media Alternative (Prerecorded) (Level A)` | Level A. Description or full text alternative. |
| `;wc1204` | `1.2.4 Captions (Live) (Level AA)` | Level AA. Captions for live video. |
| `;wc1205` | `1.2.5 Audio Description (Prerecorded) (Level AA)` | Level AA. Audio description for recorded video. |
| `;wc1206` | `1.2.6 Sign Language (Prerecorded) (Level AAA)` | Level AAA. Sign language interpretation. |
| `;wc1207` | `1.2.7 Extended Audio Description (Prerecorded) (Level AAA)` | Level AAA. Video pauses for description. |
| `;wc1208` | `1.2.8 Media Alternative (Prerecorded) (Level AAA)` | Level AAA. A full text alternative for video. |
| `;wc1209` | `1.2.9 Audio-only (Live) (Level AAA)` | Level AAA. A text alternative for live audio. |
| `;wc1301` | `1.3.1 Info and Relationships (Level A)` | Level A. Structure in the code: headings, lists, tables, labels. |
| `;wc1302` | `1.3.2 Meaningful Sequence (Level A)` | Level A. Reading order makes sense. |
| `;wc1303` | `1.3.3 Sensory Characteristics (Level A)` | Level A. Instructions do not rely on shape, place or sound alone. |
| `;wc1304` | `1.3.4 Orientation (Level AA)` | Level AA. Works in portrait and landscape. |
| `;wc1305` | `1.3.5 Identify Input Purpose (Level AA)` | Level AA. Form fields about the user say what they are for (autocomplete). |
| `;wc1306` | `1.3.6 Identify Purpose (Level AAA)` | Level AAA. The purpose of regions and icons can be determined. |
| `;wc1401` | `1.4.1 Use of Color (Level A)` | Level A. Color is not the only way information is shown. |
| `;wc1402` | `1.4.2 Audio Control (Level A)` | Level A. Audio that plays over 3 seconds can be stopped. |
| `;wc1403` | `1.4.3 Contrast (Minimum) (Level AA)` | Level AA. Text 4.5:1; large text 3:1. |
| `;wc1404` | `1.4.4 Resize Text (Level AA)` | Level AA. Text resizes to 200 percent. |
| `;wc1405` | `1.4.5 Images of Text (Level AA)` | Level AA. Real text, not pictures of it. |
| `;wc1406` | `1.4.6 Contrast (Enhanced) (Level AAA)` | Level AAA. Text 7:1; large text 4.5:1. |
| `;wc1407` | `1.4.7 Low or No Background Audio (Level AAA)` | Level AAA. Speech stands out from background sound. |
| `;wc1408` | `1.4.8 Visual Presentation (Level AAA)` | Level AAA. Control over text blocks: width, spacing, colors. |
| `;wc1409` | `1.4.9 Images of Text (No Exception) (Level AAA)` | Level AAA. Pictures of text only for decoration or logos. |
| `;wc1410` | `1.4.10 Reflow (Level AA)` | Level AA. No two-way scrolling at 320 CSS pixels wide. |
| `;wc1411` | `1.4.11 Non-text Contrast (Level AA)` | Level AA. Controls and graphics 3:1. |
| `;wc1412` | `1.4.12 Text Spacing (Level AA)` | Level AA. Nothing lost when spacing is increased. |
| `;wc1413` | `1.4.13 Content on Hover or Focus (Level AA)` | Level AA. Pop-ups can be dismissed, hovered and stay put. |

#### WCAG 2.2 success criteria: Principle 2, Operable

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;wc2101` | `2.1.1 Keyboard (Level A)` | Level A. Everything works from the keyboard. |
| `;wc2102` | `2.1.2 No Keyboard Trap (Level A)` | Level A. Focus can always move away. |
| `;wc2103` | `2.1.3 Keyboard (No Exception) (Level AAA)` | Level AAA. Everything works from the keyboard, without exception. |
| `;wc2104` | `2.1.4 Character Key Shortcuts (Level A)` | Level A. Single-key shortcuts can be turned off or remapped. |
| `;wc2201` | `2.2.1 Timing Adjustable (Level A)` | Level A. Time limits can be turned off, adjusted or extended. |
| `;wc2202` | `2.2.2 Pause, Stop, Hide (Level A)` | Level A. Moving or updating content can be paused. |
| `;wc2203` | `2.2.3 No Timing (Level AAA)` | Level AAA. No time limits. |
| `;wc2204` | `2.2.4 Interruptions (Level AAA)` | Level AAA. Interruptions can be postponed. |
| `;wc2205` | `2.2.5 Re-authenticating (Level AAA)` | Level AAA. No data lost when a session expires. |
| `;wc2206` | `2.2.6 Timeouts (Level AAA)` | Level AAA. Users are warned of data-losing inactivity. |
| `;wc2301` | `2.3.1 Three Flashes or Below Threshold (Level A)` | Level A. Nothing flashes more than three times a second. |
| `;wc2302` | `2.3.2 Three Flashes (Level AAA)` | Level AAA. Nothing flashes more than three times a second, at all. |
| `;wc2303` | `2.3.3 Animation from Interactions (Level AAA)` | Level AAA. Motion animation can be turned off. |
| `;wc2401` | `2.4.1 Bypass Blocks (Level A)` | Level A. A way to skip repeated content. |
| `;wc2402` | `2.4.2 Page Titled (Level A)` | Level A. Pages have descriptive titles. |
| `;wc2403` | `2.4.3 Focus Order (Level A)` | Level A. Focus moves in a meaningful order. |
| `;wc2404` | `2.4.4 Link Purpose (In Context) (Level A)` | Level A. Link text, with its context, says where it goes. |
| `;wc2405` | `2.4.5 Multiple Ways (Level AA)` | Level AA. More than one way to find a page. |
| `;wc2406` | `2.4.6 Headings and Labels (Level AA)` | Level AA. Headings and labels describe their topic. |
| `;wc2407` | `2.4.7 Focus Visible (Level AA)` | Level AA. The keyboard focus can be seen. |
| `;wc2408` | `2.4.8 Location (Level AAA)` | Level AAA. Users know where they are in a set of pages. |
| `;wc2409` | `2.4.9 Link Purpose (Link Only) (Level AAA)` | Level AAA. Link text alone says where it goes. |
| `;wc2410` | `2.4.10 Section Headings (Level AAA)` | Level AAA. Sections have headings. |
| `;wc2411` | `2.4.11 Focus Not Obscured (Minimum) (Level AA)` | Level AA. The focused item is not entirely hidden. New in 2.2. |
| `;wc2412` | `2.4.12 Focus Not Obscured (Enhanced) (Level AAA)` | Level AAA. No part of the focused item is hidden. New in 2.2. |
| `;wc2413` | `2.4.13 Focus Appearance (Level AAA)` | Level AAA. The focus indicator is large and has contrast. New in 2.2. |
| `;wc2501` | `2.5.1 Pointer Gestures (Level A)` | Level A. Multipoint or path gestures have a single-pointer alternative. |
| `;wc2502` | `2.5.2 Pointer Cancellation (Level A)` | Level A. Actions fire on release, or can be undone. |
| `;wc2503` | `2.5.3 Label in Name (Level A)` | Level A. The accessible name contains the visible label. |
| `;wc2504` | `2.5.4 Motion Actuation (Level A)` | Level A. Shaking or tilting has an alternative and can be turned off. |
| `;wc2505` | `2.5.5 Target Size (Enhanced) (Level AAA)` | Level AAA. Targets at least 44 by 44 CSS pixels. |
| `;wc2506` | `2.5.6 Concurrent Input Mechanisms (Level AAA)` | Level AAA. Users can switch between input methods. |
| `;wc2507` | `2.5.7 Dragging Movements (Level AA)` | Level AA. Dragging has a single-pointer alternative. New in 2.2. |
| `;wc2508` | `2.5.8 Target Size (Minimum) (Level AA)` | Level AA. Targets at least 24 by 24 CSS pixels, or spaced. New in 2.2. |

#### WCAG 2.2 success criteria: Principle 3, Understandable

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;wc3101` | `3.1.1 Language of Page (Level A)` | Level A. The page's language is set. |
| `;wc3102` | `3.1.2 Language of Parts (Level AA)` | Level AA. Changes of language are marked. |
| `;wc3103` | `3.1.3 Unusual Words (Level AAA)` | Level AAA. Definitions for jargon and idioms. |
| `;wc3104` | `3.1.4 Abbreviations (Level AAA)` | Level AAA. Abbreviations can be expanded. |
| `;wc3105` | `3.1.5 Reading Level (Level AAA)` | Level AAA. A simpler version when text is above lower secondary level. |
| `;wc3106` | `3.1.6 Pronunciation (Level AAA)` | Level AAA. Pronunciation given where meaning depends on it. |
| `;wc3201` | `3.2.1 On Focus (Level A)` | Level A. Focus alone does not change the context. |
| `;wc3202` | `3.2.2 On Input (Level A)` | Level A. Changing a setting does not change the context unexpectedly. |
| `;wc3203` | `3.2.3 Consistent Navigation (Level AA)` | Level AA. Repeated navigation stays in the same order. |
| `;wc3204` | `3.2.4 Consistent Identification (Level AA)` | Level AA. The same function has the same name. |
| `;wc3205` | `3.2.5 Change on Request (Level AAA)` | Level AAA. Context changes only when the user asks. |
| `;wc3206` | `3.2.6 Consistent Help (Level A)` | Level A. Help is in the same place on each page. New in 2.2. |
| `;wc3301` | `3.3.1 Error Identification (Level A)` | Level A. Errors are described in text. |
| `;wc3302` | `3.3.2 Labels or Instructions (Level A)` | Level A. Inputs have labels or instructions. |
| `;wc3303` | `3.3.3 Error Suggestion (Level AA)` | Level AA. Suggestions for fixing errors are given. |
| `;wc3304` | `3.3.4 Error Prevention (Legal, Financial, Data) (Level AA)` | Level AA. Submissions can be checked, corrected or reversed. |
| `;wc3305` | `3.3.5 Help (Level AAA)` | Level AAA. Context-sensitive help is available. |
| `;wc3306` | `3.3.6 Error Prevention (All) (Level AAA)` | Level AAA. Every submission can be checked, corrected or reversed. |
| `;wc3307` | `3.3.7 Redundant Entry (Level A)` | Level A. Information already given is not asked again. New in 2.2. |
| `;wc3308` | `3.3.8 Accessible Authentication (Minimum) (Level AA)` | Level AA. No cognitive test to sign in, such as remembering a password without paste. New in 2.2. |
| `;wc3309` | `3.3.9 Accessible Authentication (Enhanced) (Level AAA)` | Level AAA. No cognitive test to sign in, with no object or image exceptions. New in 2.2. |

#### WCAG 2.2 success criteria: Principle 4, Robust

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;wc4102` | `4.1.2 Name, Role, Value (Level A)` | Level A. Controls expose their name, role, state and value. |
| `;wc4103` | `4.1.3 Status Messages (Level AA)` | Level AA. Status messages are announced without moving focus. |

#### WCAG 2.2 success criteria: References

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;wcaa` | `WCAG 2.2 Level AA` | The usual conformance target. |
| `;wcref` | `WCAG 2.2 Success Criterion ${field:Number, such as 1.4.3} ${field:Name} (Level ${choice:Level\|A\|AA\|AAA})` | Any criterion, asked for. |
| `;wcfail` | `Fails WCAG 2.2 Success Criterion ${field:Number, such as 1.4.3} ${field:Name}.` | A failure statement. |
| `;wcunderstand` | `Understanding WCAG 2.2: https://www.w3.org/WAI/WCAG22/Understanding/` | Address of the Understanding documents. |
| `;wcquickref` | `How to Meet WCAG (Quick Reference): https://www.w3.org/WAI/WCAG22/quickref/` | Address of the Quick Reference. |

### 14. Accessibility test findings

Ready-written findings for accessibility reports: the issue, WCAG reference, impact and recommendation, with fields for the location and severity.

**For:** Accessibility auditors, testers and consultants writing reports, tickets or bug entries.

**Abbreviations:** `;af` and a short word for the issue: `;afalt`, `;afcontrast`.

Each finding asks for the location and a severity, and types a block like this:

```
Issue: An image that conveys information has no text alternative.
Location: (asked)
WCAG: 1.1.1 Non-text Content (Level A)
Severity: (chosen)
Impact: ...
Recommendation: ...
```

Severity offers High first because most findings are; choose another from the list. Edit the wording to fit what you found, since every product is different.

#### Accessibility test findings: Report parts

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;afheader` | `Accessibility review: ${field:Product or page}\nDate: ${date:MMMM d, yyyy}\nTester: ${field:Your name; remember}\nStandard: WCAG 2.2 Level AA\nTested with: ${area:Browsers, assistive technology and versions}\n` | Report heading. |
| `;afsteps` | `Steps to reproduce:\n1. ${cursor}\n2. \n3. \n\nExpected: \nActual: \n` | Steps to reproduce. |
| `;afenv` | `Tested on ${field:Operating system} with ${field:Browser and version} and ${field:Assistive technology and version}.` | Test environment sentence. |
| `;afpass` | `No issues were found for this criterion in the pages tested.` | Pass statement. |
| `;afretest` | `Retested on ${date:MMMM d, yyyy}: ${choice:Result\|fixed\|partly fixed\|not fixed}. ${cursor}` | Retest note. |

#### Accessibility test findings: Findings

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;afnoalt` | `Issue: An image that conveys information has no text alternative.\nLocation: ${field:Location}\nWCAG: 1.1.1 Non-text Content (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Screen reader users do not get the information in the image.\nRecommendation: Give the image alt text that conveys the same information. Use empty alt (alt="") only for decorative images.\n` | Missing alt text. |
| `;afaltbad` | `Issue: An image's alt text does not describe it (for example a file name or "image").\nLocation: ${field:Location}\nWCAG: 1.1.1 Non-text Content (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Screen reader users hear text that tells them nothing.\nRecommendation: Replace the alt text with a short description of what the image shows or does.\n` | Unhelpful alt text. |
| `;afdecor` | `Issue: A decorative image has alt text, so screen readers announce it.\nLocation: ${field:Location}\nWCAG: 1.1.1 Non-text Content (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Screen reader users hear clutter that adds nothing.\nRecommendation: Give decorative images an empty alt attribute (alt=""), or use CSS backgrounds.\n` | Decorative image announced. |
| `;afcaptions` | `Issue: A video with speech has no captions, or the captions are automatic and inaccurate.\nLocation: ${field:Location}\nWCAG: 1.2.2 Captions (Prerecorded) (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Deaf and hard of hearing users miss the spoken content.\nRecommendation: Provide accurate, synchronized captions, including speaker names and meaningful sounds.\n` | Missing captions. |
| `;afheadings` | `Issue: Text that looks like a heading is not marked up as one.\nLocation: ${field:Location}\nWCAG: 1.3.1 Info and Relationships (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Screen reader users cannot find sections by heading or understand the page's structure.\nRecommendation: Mark section titles as headings (h1 to h6) in a logical order.\n` | Visual headings not marked up. |
| `;aftable` | `Issue: A data table has no header cells marked up.\nLocation: ${field:Location}\nWCAG: 1.3.1 Info and Relationships (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Screen reader users hear values without knowing which row or column they belong to.\nRecommendation: Use th elements with scope for row and column headers, and add a caption.\n` | Table headers missing. |
| `;aflabel` | `Issue: A form field has no programmatic label.\nLocation: ${field:Location}\nWCAG: 1.3.1 Info and Relationships (Level A); 4.1.2 Name, Role, Value (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Screen reader users do not know what to type into the field.\nRecommendation: Associate a visible label with the field using a label element (for and id), or aria-labelledby.\n` | Unlabelled form field. |
| `;afplaceholder` | `Issue: A form field uses placeholder text as its only label.\nLocation: ${field:Location}\nWCAG: 3.3.2 Labels or Instructions (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: The label disappears while typing, and some assistive technology does not read placeholders.\nRecommendation: Add a visible, persistent label associated with the field.\n` | Placeholder used as a label. |
| `;afcolor` | `Issue: Information is shown by color alone (for example required fields or errors in red).\nLocation: ${field:Location}\nWCAG: 1.4.1 Use of Color (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Users who cannot see or tell colors apart miss the information.\nRecommendation: Add text, an icon with a text alternative, or a pattern as well as color.\n` | Color alone. |
| `;afcontrast` | `Issue: Text does not have enough contrast with its background.\nLocation: ${field:Location}\nWCAG: 1.4.3 Contrast (Minimum) (Level AA)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Users with low vision or in bright light cannot read the text.\nRecommendation: Raise the contrast to at least 4.5:1 (3:1 for large text). Measured ratio: ${field:Measured ratio}.\n` | Low text contrast. |
| `;afuicontrast` | `Issue: A control's boundary, icon or focus indicator does not have enough contrast.\nLocation: ${field:Location}\nWCAG: 1.4.11 Non-text Contrast (Level AA)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Users with low vision cannot find or identify the control.\nRecommendation: Raise the contrast of the boundary, icon or indicator to at least 3:1 against adjacent colors.\n` | Low control contrast. |
| `;afreflow` | `Issue: At 400 percent zoom (320 CSS pixels wide), content requires horizontal scrolling or is cut off.\nLocation: ${field:Location}\nWCAG: 1.4.10 Reflow (Level AA)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Users who magnify must scroll in two directions, and may lose content.\nRecommendation: Use a responsive layout so content reflows into one column.\n` | Fails reflow. |
| `;afhover` | `Issue: Content that appears on hover or focus cannot be dismissed, or disappears when the pointer moves onto it.\nLocation: ${field:Location}\nWCAG: 1.4.13 Content on Hover or Focus (Level AA)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Magnifier users cannot read the pop-up, and it can cover other content.\nRecommendation: Let Escape dismiss it, keep it open while hovered, and keep it until the user moves away.\n` | Tooltip problems. |
| `;afkeyboard` | `Issue: A control cannot be reached or operated with the keyboard.\nLocation: ${field:Location}\nWCAG: 2.1.1 Keyboard (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Keyboard and screen reader users cannot use the feature.\nRecommendation: Use a native interactive element (button, link, input), or add tabindex="0" and keyboard handlers for Enter and Space.\n` | Not keyboard operable. |
| `;aftrap` | `Issue: Keyboard focus enters a component and cannot leave it.\nLocation: ${field:Location}\nWCAG: 2.1.2 No Keyboard Trap (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Keyboard users are stuck and must reload or leave the page.\nRecommendation: Make sure Tab, Shift+Tab and Escape can always move focus out.\n` | Keyboard trap. |
| `;aftimeout` | `Issue: A time limit ends the session without warning or a way to extend it.\nLocation: ${field:Location}\nWCAG: 2.2.1 Timing Adjustable (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Users who need more time lose their work.\nRecommendation: Warn before time runs out and allow at least 20 seconds to extend with a simple action.\n` | Time limit. |
| `;afmotion` | `Issue: Content moves, scrolls or auto-updates for more than five seconds with no way to pause it.\nLocation: ${field:Location}\nWCAG: 2.2.2 Pause, Stop, Hide (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Users with attention or reading difficulties, and screen reader users, are distracted or lose their place.\nRecommendation: Provide a pause or stop control, or stop the movement after five seconds.\n` | Auto-moving content. |
| `;afskip` | `Issue: There is no way to skip repeated navigation.\nLocation: ${field:Location}\nWCAG: 2.4.1 Bypass Blocks (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Keyboard users must tab through every link on every page.\nRecommendation: Add a skip link to the main content, and landmarks such as main and nav.\n` | No skip link. |
| `;aftitle` | `Issue: The page title is missing or does not describe the page.\nLocation: ${field:Location}\nWCAG: 2.4.2 Page Titled (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Screen reader users cannot tell pages or browser tabs apart.\nRecommendation: Give each page a unique title that starts with its own topic.\n` | Page title. |
| `;aforder` | `Issue: Focus moves in an order that does not match the visual or reading order.\nLocation: ${field:Location}\nWCAG: 2.4.3 Focus Order (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Keyboard users get lost and may miss content.\nRecommendation: Make the DOM order match the visual order, and avoid positive tabindex values.\n` | Focus order. |
| `;aflink` | `Issue: Link text does not say where the link goes (for example "click here" or "read more").\nLocation: ${field:Location}\nWCAG: 2.4.4 Link Purpose (In Context) (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Screen reader users browsing a list of links cannot tell them apart.\nRecommendation: Write link text that names the destination, or add context with aria-describedby or visually hidden text.\n` | Vague link text. |
| `;affocus` | `Issue: The keyboard focus indicator is not visible.\nLocation: ${field:Location}\nWCAG: 2.4.7 Focus Visible (Level AA)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Sighted keyboard users cannot tell where they are.\nRecommendation: Do not remove the outline; provide a clear focus style with enough contrast.\n` | Focus not visible. |
| `;afobscured` | `Issue: The focused element is hidden behind a sticky header, footer or banner.\nLocation: ${field:Location}\nWCAG: 2.4.11 Focus Not Obscured (Minimum) (Level AA)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Keyboard users cannot see what has focus.\nRecommendation: Use scroll-padding or reposition sticky content so the focused element stays visible.\n` | Focus obscured. |
| `;afnamelabel` | `Issue: A control's accessible name does not contain its visible label.\nLocation: ${field:Location}\nWCAG: 2.5.3 Label in Name (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Speech-input users cannot activate the control by saying what they see.\nRecommendation: Start the accessible name with the visible label text.\n` | Label not in name. |
| `;aftarget` | `Issue: A clickable target is smaller than 24 by 24 CSS pixels and too close to others.\nLocation: ${field:Location}\nWCAG: 2.5.8 Target Size (Minimum) (Level AA)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Users with tremors or limited dexterity hit the wrong target.\nRecommendation: Make targets at least 24 by 24 CSS pixels, or space them so a 24-pixel circle around each does not overlap another.\n` | Small targets. |
| `;aflang` | `Issue: The page language is not set, or is set wrongly.\nLocation: ${field:Location}\nWCAG: 3.1.1 Language of Page (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Screen readers read the text with the wrong pronunciation rules.\nRecommendation: Set the lang attribute on the html element, such as lang="en".\n` | Page language. |
| `;afcontext` | `Issue: Choosing an option or moving focus changes the page or submits a form without warning.\nLocation: ${field:Location}\nWCAG: 3.2.2 On Input (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Screen reader and keyboard users are taken somewhere unexpected.\nRecommendation: Change the context only when the user activates a button, or warn them first.\n` | Unexpected change. |
| `;aferror` | `Issue: An error is shown only by color or an icon, or is not described in text.\nLocation: ${field:Location}\nWCAG: 3.3.1 Error Identification (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Users do not know that an error happened or what it is.\nRecommendation: Describe each error in text next to the field, and connect it with aria-describedby.\n` | Errors not described. |
| `;afstatus` | `Issue: Error or status messages are not announced to screen readers.\nLocation: ${field:Location}\nWCAG: 4.1.3 Status Messages (Level AA)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Screen reader users do not know the form failed or that something changed.\nRecommendation: Put status messages in a live region (role="status" or role="alert"), or move focus to an error summary.\n` | Messages not announced. |
| `;afauth` | `Issue: Signing in requires a cognitive test, such as a puzzle, or blocks pasting a password.\nLocation: ${field:Location}\nWCAG: 3.3.8 Accessible Authentication (Minimum) (Level AA)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Users with memory or cognitive disabilities, and password-manager users, cannot sign in.\nRecommendation: Allow paste and password managers, and offer an alternative to puzzles.\n` | Inaccessible sign-in. |
| `;afnamerole` | `Issue: A custom control does not expose its role, name or state (for example a div used as a button or a toggle with no pressed state).\nLocation: ${field:Location}\nWCAG: 4.1.2 Name, Role, Value (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Screen reader users do not know what the control is or what state it is in.\nRecommendation: Use a native element, or add the correct role, accessible name and states such as aria-expanded or aria-pressed.\n` | Name, role, value. |
| `;afmodal` | `Issue: When a dialog opens, focus does not move into it, or can move behind it.\nLocation: ${field:Location}\nWCAG: 2.4.3 Focus Order (Level A)\nSeverity: ${choice:Severity\|High\|Medium\|Low\|Critical}\nImpact: Keyboard and screen reader users work behind the dialog without knowing it is there.\nRecommendation: Move focus into the dialog, keep it there while open (or use the dialog element), and return it on close.\n` | Dialog focus. |

### 15. Alt text and image descriptions

Starters for alt text, image descriptions on social media, charts, screenshots and other pictures.

**For:** Content writers, social media managers, teachers, and anyone describing images for blind and low-vision readers.

**Abbreviations:** `;al` and the kind of picture: `;alchart`, `;alscreenshot`.

Good alt text is short and says what the picture means in its place. These entries give a shape to start from, never the description itself. They do not begin with "image of", because a screen reader already says it is an image.

#### Alt text and image descriptions: Social media and documents

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;alid` | `[Image description: ${area:Description}]` | Image description in a post, for platforms without an alt text box. |
| `;almulti` | `[Image descriptions, in order: 1. ${area:First image}. 2. ${cursor}]` | Several images in one post. |
| `;altext` | `Text in the image reads: "${area:Text in the image}"` | A picture that is mostly text. |
| `;alalt` | `Alt text: ${cursor}` | Label for alt text written beside a picture. |
| `;allong` | `A longer description of this image follows.` | Before a long description. |
| `;alsign` | `A sign reading "${field:Words on the sign}"` | A sign. |
| `;alquote` | `Quote card: "${field:Quote}" — ${field:Who said it}` | A quote shared as a picture. |
| `;almeme` | `Meme. ${field:Picture}, with the text: "${field:Top text}" and "${field:Bottom text}"` | Two-line meme. |
| `;algif` | `Animated GIF: ${cursor}` | An animation. |
| `;alposter` | `Poster for ${field:Event} on ${field:Date} at ${field:Time}, ${field:Place}. ${cursor}` | An event poster: put every detail in. |

#### Alt text and image descriptions: People and places

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;alheadshot` | `${field:Name}, ${field:Role}` | Headshot: the person's name and role is usually enough. |
| `;algroup` | `${field:Number} people ${field:Doing what}${cursor}` | A group photo. |
| `;alplace` | `${field:Place}, ${cursor}` | A photo of a place. |
| `;allogo` | `${field:Organization} logo` | A logo; if it is a link, say where it goes instead. |

#### Alt text and image descriptions: Charts and diagrams

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;alchart` | `${choice:Kind\|Bar chart\|Line chart\|Pie chart\|Scatter plot} of ${field:What it shows}. ${field:The main point}. ${cursor}` | A chart: name the kind, the topic, then the point. |
| `;altrend` | `Line chart of ${field:What} from ${field:Start} to ${field:End}, ${choice:Direction\|rising\|falling\|holding steady} from ${field:First value} to ${field:Last value}.` | A trend in one sentence. |
| `;aldata` | `The data is in the table below the chart.` | Point to the data table. |
| `;aldiagram` | `Diagram of ${field:What it shows}: ${cursor}` | A diagram. |
| `;alflow` | `Flowchart with ${field:Number} steps: 1. ${cursor}` | A flowchart as steps. |
| `;almap` | `Map of ${field:Area} showing ${cursor}` | A map. |
| `;alequation` | `Equation: ${cursor}` | An equation, written out. |

#### Alt text and image descriptions: Interfaces

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;alscreenshot` | `Screenshot of ${field:Program or page} showing ${cursor}` | A screenshot. |
| `;alerror` | `Screenshot of an error message: "${field:Exact message}"` | An error message picture. |
| `;alicon` | `${field:What the button does}` | Icon button: the alt text is the action, such as "Search". |
| `;alqr` | `QR code linking to ${field:Address}` | A QR code: always give the address too. |
| `;aldecor` | `alt=""` | Empty alt, for a decorative image in HTML. |

### 16. Braille terms

Braille codes, indicators, devices and organizations, with their correct names.

**For:** Braille readers, teachers of students with visual impairments, transcribers, and parents.

**Abbreviations:** `;br` and a short word: `;brueb`, `;brnemeth`.

#### Braille terms: Codes and grades

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;brueb` | `Unified English Braille (UEB)` | The English braille code adopted in the US in 2016. |
| `;brebae` | `English Braille American Edition (EBAE)` | The US code before UEB. |
| `;brnemeth` | `Nemeth Code for Mathematics and Science Notation` | Math code still used in the US alongside UEB. |
| `;brcontracted` | `contracted braille (formerly called Grade 2)` | The term. |
| `;bruncontracted` | `uncontracted braille (formerly called Grade 1)` | The term. |
| `;brcomputer` | `computer braille` | One cell for each print character. |
| `;br8dot` | `eight-dot braille` | Six dots plus dots 7 and 8. |
| `;brmusic` | `braille music code` | The term. |
| `;brjumbo` | `jumbo braille` | Enlarged cells. |

#### Braille terms: Cells and indicators

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;brcell` | `braille cell` | Six dots, two columns of three. |
| `;brdots` | `dots ${field:Dot numbers, such as 1-2-5}` | Dot numbers. |
| `;brnumind` | `numeric indicator (dots 3-4-5-6)` | UEB and EBAE. |
| `;brcapind` | `capital letter indicator (dot 6)` | UEB. |
| `;brcapword` | `capitalized word indicator (dots 6-6)` | UEB. |
| `;brg1ind` | `grade 1 indicator (dots 5-6)` | UEB: the next symbol is not a contraction. |

#### Braille terms: Devices and tools

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;brdisplay` | `refreshable braille display` | The term. |
| `;brnotetaker` | `braille notetaker` | The term. |
| `;brrouting` | `cursor routing keys` | Keys above each braille cell. |
| `;brperkins` | `Perkins Brailler` | Manual braille writer. |
| `;brslate` | `slate and stylus` | The term. |
| `;brembosser` | `braille embosser` | A braille printer. |
| `;brtactile` | `tactile graphics` | The term. |

#### Braille terms: Files, people and organizations

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;brbrf` | `Braille Ready Format (BRF)` | Formatted braille file. |
| `;brebraille` | `eBraille` | The DAISY Consortium's digital braille format. |
| `;brbana` | `Braille Authority of North America (BANA)` | The term. |
| `;bricb` | `International Council on English Braille (ICEB)` | The term. |
| `;brtranscriber` | `NLS-certified braille transcriber` | Certified by the National Library Service. |
| `;brproof` | `braille proofreader` | The term. |
| `;brprintbr` | `print-braille` | Print and braille on the same page. |
| `;brlouis` | `Louis Braille (1809–1852)` | The term. |
| `;brday` | `World Braille Day (January 4)` | Louis Braille's birthday; a UN observance since 2019. |

### 17. Vision rehabilitation and orientation and mobility

Cane techniques, travel terms, street features and the professions of vision rehabilitation.

**For:** Orientation and mobility specialists, vision rehabilitation therapists, teachers, students, and families.

**Abbreviations:** `;om` and a short word: `;omtouch`, `;omcoms`.

#### Vision rehabilitation and orientation and mobility: Cane and guide techniques

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;omom` | `orientation and mobility (O&M)` | The term. |
| `;omcane` | `long white cane` | The term. |
| `;omtouch` | `two-point touch technique` | Cane taps either side. |
| `;omconstant` | `constant-contact technique` | Cane tip stays on the ground. |
| `;omguide` | `human guide technique (formerly called sighted guide)` | The term. |
| `;omtrail` | `trailing` | Following a wall or surface with a hand or the cane. |
| `;omshore` | `shorelining` | Following an edge, such as grass beside a path, with the cane. |
| `;omsquare` | `squaring off` | Aligning the body with a surface to set a straight line of travel. |
| `;omprotect` | `protective techniques (upper and lower body)` | The term. |
| `;omdog` | `guide dog` | The term. |

#### Vision rehabilitation and orientation and mobility: Travel and streets

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;omclock` | `at ${field:Hour} o'clock` | Clock-face directions: 12 is straight ahead. |
| `;omlandmark` | `landmarks and clues` | The term. |
| `;omaps` | `accessible pedestrian signal (APS)` | Signal with sound and vibration. |
| `;omdomes` | `detectable warning surface (truncated domes)` | US term. |
| `;omtactile` | `tactile paving` | UK and international term. |
| `;omcurb` | `curb ramp` | UK: dropped kerb. |
| `;omsurge` | `parallel traffic surge` | Traffic beside you starting to move: a crossing cue. |
| `;omroute` | `route planning` | The term. |
| `;omwayfinding` | `GPS wayfinding app` | The term. |

#### Vision rehabilitation and orientation and mobility: Professions and programs

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;omcoms` | `Certified Orientation and Mobility Specialist (COMS)` | The term. |
| `;omcvrt` | `Certified Vision Rehabilitation Therapist (CVRT)` | The term. |
| `;omclvt` | `Certified Low Vision Therapist (CLVT)` | The term. |
| `;omtvi` | `teacher of students with visual impairments (TVI or TSVI)` | The term. |
| `;omecc` | `Expanded Core Curriculum (ECC)` | The nine areas taught to blind and low-vision students. |
| `;omacvrep` | `Academy for Certification of Vision Rehabilitation and Education Professionals (ACVREP)` | Certifies COMS, CVRT and CLVT. |
| `;omvr` | `vocational rehabilitation (VR)` | The term. |

### 18. Markdown extras

Task lists, footnotes, alerts, collapsed sections, front matter and more, beyond the built-in Markdown library.

**For:** People writing on GitHub, in documentation, or in any Markdown editor.

**Abbreviations:** `;md` and a short word: `;mdtask`, `;mdalertnote`.

This pack adds to Inkwell's built-in Markdown library (links, headings 1 to 4, bold, italic, code, lists, tables and quotations) and repeats none of it. GitHub alerts and task lists are GitHub Flavored Markdown; most other Markdown programs show them too.

#### Markdown extras: Lists and text

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;mdtask` | `- [ ] ${cursor}` | An unchecked task-list item. |
| `;mddone` | `- [x] ${cursor}` | A checked task-list item. |
| `;mdstrike` | `~~${cursor}~~` | Strikethrough. |
| `;mdh5` | `##### ${field:Heading}` | Heading, level 5. |
| `;mdh6` | `###### ${field:Heading}` | Heading, level 6. |
| `;mdkbd` | `<kbd>${cursor}</kbd>` | A key name, such as Ctrl+C, on GitHub. |
| `;mdcomment` | `<!-- ${cursor} -->` | A comment that does not show. |
| `;mdmath` | `$${cursor}$` | Inline math on GitHub. |

#### Markdown extras: Links and notes

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;mdauto` | `<${field:Address=https://}>` | A bare link. |
| `;mdlinkref` | `[${field:Link text}][${field:Reference name}]` | A reference-style link. |
| `;mdlinkdef` | `[${field:Reference name}]: ${field:Address=https://}` | The address for a reference-style link. |
| `;mdanchor` | `[${field:Link text}](#${field:Heading anchor, such as getting-started})` | A link to a heading on the same page. |
| `;mdnoteref` | `[^${field:Note number=1}]` | A footnote marker. |
| `;mdnotetext` | `[^${field:Note number=1}]: ${field:Footnote text}` | The footnote itself. |

#### Markdown extras: Blocks

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;mddetails` | `<details>\n<summary>${field:Summary}</summary>\n\n${cursor}\n\n</details>` | A collapsed section. |
| `;mdtable2` | `\| ${field:First column} \| ${field:Second column} \|\n\| --- \| --- \|\n\| ${cursor} \|  \|` | A two-column table. |
| `;mdfront` | `---\ntitle: ${field:Title}\ndate: ${date:yyyy-MM-dd}\n---\n\n` | Front matter with today's date. |

#### Markdown extras: GitHub alerts

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;mdalertnote` | `> [!NOTE]\n> ${cursor}` | Note alert. |
| `;mdalerttip` | `> [!TIP]\n> ${cursor}` | Tip alert. |
| `;mdalertimportant` | `> [!IMPORTANT]\n> ${cursor}` | Important alert. |
| `;mdalertwarning` | `> [!WARNING]\n> ${cursor}` | Warning alert. |
| `;mdalertcaution` | `> [!CAUTION]\n> ${cursor}` | Caution alert. |

### 19. Accessible HTML snippets

Accessible patterns for web pages: a page skeleton, skip link, labelled fields, fieldsets, dialogs, live regions and captions.

**For:** Web developers, content authors and accessibility trainers.

**Abbreviations:** `;ht` and a short word: `;htdoc`, `;htlabel`.

These add to the built-in HTML library (links, headings, lists, tables, emphasis) and do not repeat it. Each snippet uses native elements first, and ARIA only where HTML has no element for the job. Where a snippet asks for an id twice, the same answer fills both, so the label and its field always match.

#### Accessible HTML snippets: Page structure

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;htdoc` | `<!DOCTYPE html>\n<html lang="${field:Language=en}">\n<head>\n  <meta charset="utf-8">\n  <meta name="viewport" content="width=device-width, initial-scale=1">\n  <title>${field:Page title}</title>\n</head>\n<body>\n  <a class="skip-link" href="#main-content">Skip to main content</a>\n  <main id="main-content" tabindex="-1">\n    <h1>${field:Page title}</h1>\n    ${cursor}\n  </main>\n</body>\n</html>` | A whole page: language, title, skip link and main. |
| `;htskip` | `<a class="skip-link" href="#main-content">Skip to main content</a>` | Skip link; pair it with ;htmain, which focus can land on. |
| `;htmain` | `<main id="main-content" tabindex="-1">\n${cursor}\n</main>` | Main landmark and skip-link target; tabindex="-1" lets focus land without adding a tab stop. |
| `;htnav` | `<nav aria-label="${field:Navigation name=Main}">\n  <ul>\n    <li><a href="${field:First address}">${field:First link}</a></li>\n    ${cursor}\n  </ul>\n</nav>` | Named navigation landmark. |
| `;htlang` | `<span lang="${field:Language code, such as fr}">${cursor}</span>` | A phrase in another language. |

#### Accessible HTML snippets: Controls

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;htbutton` | `<button type="button">${field:Button text}</button>` | A real button. |
| `;hticonbtn` | `<button type="button" aria-label="${field:What it does}">\n  <svg aria-hidden="true" focusable="false">${cursor}</svg>\n</button>` | Icon-only button with an accessible name. |
| `;htexpand` | `<button type="button" aria-expanded="false" aria-controls="${field:Panel id}">${field:Button text}</button>\n<div id="${field:Panel id}" hidden>\n  ${cursor}\n</div>` | Show and hide; script toggles aria-expanded and hidden. |
| `;htdetails` | `<details>\n  <summary>${field:Summary}</summary>\n  ${cursor}\n</details>` | Native disclosure, no script needed. |
| `;htdialog` | `<dialog aria-labelledby="${field:Heading id=dialog-title}">\n  <h2 id="${field:Heading id=dialog-title}">${field:Dialog title}</h2>\n  ${cursor}\n  <form method="dialog"><button>Close</button></form>\n</dialog>` | Native dialog; open it with showModal(). |
| `;htnewtab` | `<a href="${field:Address=https://}" target="_blank" rel="noopener">${field:Link text} (opens in a new tab)</a>` | A link that warns it opens a new tab. |

#### Accessible HTML snippets: Forms

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;htlabel` | `<label for="${field:Field id}">${field:Label}</label>\n<input id="${field:Field id}" type="${choice:Type\|text\|email\|tel\|number\|password\|search\|url\|date}" autocomplete="${field:Autocomplete=off}">` | Labelled input. |
| `;htrequired` | `<label for="${field:Field id}">${field:Label} (required)</label>\n<input id="${field:Field id}" required aria-describedby="${field:Field id}-hint">\n<p id="${field:Field id}-hint">${field:Hint}</p>` | Required field with a hint. |
| `;hterror` | `<input id="${field:Field id}" aria-invalid="true" aria-describedby="${field:Field id}-error">\n<p id="${field:Field id}-error">${field:Error message}</p>` | A field in error, with its message connected. |
| `;htfieldset` | `<fieldset>\n  <legend>${field:Question}</legend>\n  <input type="radio" id="${field:First id}" name="${field:Group name}" value="${field:First value}">\n  <label for="${field:First id}">${field:First label}</label>\n  ${cursor}\n</fieldset>` | Radio group with a legend. |
| `;htcheckbox` | `<input type="checkbox" id="${field:Id}">\n<label for="${field:Id}">${field:Label}</label>` | Labelled check box. |
| `;htselect` | `<label for="${field:Id}">${field:Label}</label>\n<select id="${field:Id}">\n  <option value="">${field:First option}</option>\n  ${cursor}\n</select>` | Labelled select. |
| `;httextarea` | `<label for="${field:Id}">${field:Label}</label>\n<textarea id="${field:Id}" rows="${field:Rows=4}"></textarea>` | Labelled text area. |

#### Accessible HTML snippets: Images, media and tables

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;htfigure` | `<figure>\n  <img src="${field:Picture address}" alt="${field:Alt text}">\n  <figcaption>${field:Caption}</figcaption>\n</figure>` | Picture with a caption. |
| `;htdecor` | `<img src="${field:Picture address}" alt="">` | Decorative picture: empty alt. |
| `;htiframe` | `<iframe src="${field:Address=https://}" title="${field:What it shows}"></iframe>` | Frame with a title. |
| `;htvideo` | `<video controls>\n  <source src="${field:Video address}" type="video/mp4">\n  <track kind="captions" src="${field:Captions address}" srclang="${field:Language=en}" label="${field:Caption label=English}" default>\n</video>` | Video with a captions track. |
| `;htthcol` | `<th scope="col">${cursor}</th>` | Column header cell. |
| `;htthrow` | `<th scope="row">${cursor}</th>` | Row header cell. |

#### Accessible HTML snippets: Announcements and text

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;htstatus` | `<div role="status">${cursor}</div>` | Polite live region for status messages. |
| `;htalert` | `<div role="alert">${cursor}</div>` | Assertive live region, for errors only. |
| `;htsronly` | `<span class="visually-hidden">${cursor}</span>` | Text for screen readers only (needs the CSS below). |
| `;htabbr` | `<abbr title="${field:Full form}">${field:Abbreviation}</abbr>` | An abbreviation with its full form. |
| `;httime` | `<time datetime="${date:yyyy-MM-dd}">${date}</time>` | Today's date, machine-readable. |

#### Accessible HTML snippets: CSS

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;htsrcss` | `.visually-hidden {\n  position: absolute;\n  width: 1px;\n  height: 1px;\n  padding: 0;\n  margin: -1px;\n  overflow: hidden;\n  clip: rect(0, 0, 0, 0);\n  white-space: nowrap;\n  border: 0;\n}` | Hide text visually but keep it for screen readers. |
| `;htfocuscss` | `:focus-visible {\n  outline: 3px solid ${field:Color=#1a5fb4};\n  outline-offset: 2px;\n}` | A clear focus outline. |
| `;htmotioncss` | `@media (prefers-reduced-motion: reduce) {\n  *, *::before, *::after {\n    animation-duration: 0.01ms !important;\n    animation-iteration-count: 1 !important;\n    transition-duration: 0.01ms !important;\n    scroll-behavior: auto !important;\n  }\n}` | Respect the reduce-motion setting. |

### 20. Code review and GitHub comments

Review comment labels, common review replies, closing keywords, trailers, and pull request and bug report templates.

**For:** Developers, reviewers, maintainers and accessibility testers who file issues.

**Abbreviations:** `;rv` and a short word: `;rvnit`, `;rvfixes`.

The labels follow Conventional Comments (conventionalcomments.org): a bold label, an optional decoration in brackets, then the comment, such as "**nitpick (non-blocking):** ". The templates use Markdown, which GitHub shows formatted.

#### Code review and GitHub comments: Comment labels

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;rvpraise` | `**praise:** ${cursor}` | Something done well. |
| `;rvnit` | `**nitpick (non-blocking):** ${cursor}` | A small preference. |
| `;rvsuggest` | `**suggestion:** ${cursor}` | A proposed change. |
| `;rvissue` | `**issue:** ${cursor}` | A problem to fix. |
| `;rvblocking` | `**issue (blocking):** ${cursor}` | Must be fixed before merging. |
| `;rvquestion` | `**question:** ${cursor}` | Asking, not requesting. |
| `;rvthought` | `**thought:** ${cursor}` | An idea, not a request. |
| `;rvtodo` | `**todo:** ${cursor}` | A small necessary change. |
| `;rvchore` | `**chore:** ${cursor}` | A task before merging, such as updating docs. |
| `;rvnote` | `**note:** ${cursor}` | Information only. |
| `;rvtypo` | `**typo:** ${cursor}` | A spelling mistake. |

#### Code review and GitHub comments: Replies

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;rvlgtm` | `Looks good to me.` | Approval. |
| `;rvthanks` | `Thank you for the review.` | Thanks a reviewer. |
| `;rvaddressed` | `Addressed in ${field:Commit}.` | Point to the fixing commit. |
| `;rvwhy` | `Could you say a little about why this approach? I want to make sure I understand it.` | Ask for reasoning. |
| `;rvtest` | `Could you add a test that covers this case?` | Ask for a test. |
| `;rvsplit` | `This pull request does several things. Could it be split, so each part can be reviewed on its own?` | Ask to split. |
| `;rvfollow` | `Happy to take this as a follow-up issue, so it does not hold up this pull request.` | Defer to later. |
| `;rvrebase` | `Could you rebase on the latest main? There are conflicts in ${field:Files}.` | Ask for a rebase. |
| `;rvci` | `CI is failing on ${field:Job}. The log says: ${cursor}` | Report a CI failure. |
| `;rvchange` | ```` ```suggestion\n${cursor}\n``` ```` | A GitHub suggested-change block. |

#### Code review and GitHub comments: Accessibility review

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;rvsr` | `Tested with a screen reader: ${field:Screen reader and version} on ${field:Browser or app and version}. ${cursor}` | How you tested. |
| `;rvname` | `This control has no accessible name, so a screen reader announces only its role. Could it have a visible label, or an aria-label?` | Missing accessible name. |
| `;rvkbd` | `I could not reach this with the keyboard alone. Could it be a native button, or have tabindex="0" and Enter and Space handlers?` | Not keyboard reachable. |
| `;rvannounce` | `When this updates, nothing is announced to a screen reader. A role="status" region would announce it without moving focus.` | Silent update. |

#### Code review and GitHub comments: Keywords and trailers

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;rvfixes` | `Fixes #${field:Issue number}` | Closes the issue when merged to the default branch. |
| `;rvcloses` | `Closes #${field:Issue number}` | Same effect as Fixes. |
| `;rvrefs` | `Refs #${field:Issue number}` | Mentions without closing. |
| `;rvcoauthor` | `Co-authored-by: ${field:Name} <${field:Email}>` | Credit a co-author in a commit. |
| `;rvsignoff` | `Signed-off-by: ${field:Your name; remember} <${field:Your email; remember}>` | Developer Certificate of Origin sign-off. |

#### Code review and GitHub comments: Templates

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;rvprbody` | `## Summary\n\n${area:What this changes and why}\n\n## Testing\n\n${area:How it was tested}\n\n## Accessibility\n\n- [ ] Keyboard only\n- [ ] Screen reader: ${field:Screen reader and version}\n- [ ] Zoom to 200 percent\n\nFixes #${field:Issue number}\n` | Pull request description. |
| `;rvbug` | `## What happens\n\n${area:What happens}\n\n## Steps to reproduce\n\n1. ${cursor}\n\n## What I expected\n\n\n## Environment\n\n- Operating system: \n- Version: \n- Assistive technology and version: \n` | Bug report. |
| `;rvfeature` | `## The problem\n\n${area:What is hard or impossible today}\n\n## What would help\n\n${area:What you would like}\n\n## Who it helps\n\n${cursor}\n` | Feature request. |

### 21. Dates and times

Today's date in US, UK and ISO styles, the time, timestamps, and dates worked out from today such as next Monday.

**For:** Everyone: email, logs, forms, journals and file names.

**Abbreviations:** `;dt` and a short word: `;dtiso`, `;dtnextmon`.

Every date is worked out at the moment the entry expands, using Inkwell's date variables (user guide section 6b). The examples in the notes are for Tuesday, December 29, 2026 at 2:30 in the afternoon.

#### Dates and times: Today

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;dttoday` | `${date}` | Long date: December 29, 2026. |
| `;dtiso` | `${date:yyyy-MM-dd}` | ISO 8601: 2026-12-29. Sorts correctly in file names. |
| `;dtnumus` | `${date:MM/dd/yyyy}` | US numeric: 12/29/2026. |
| `;dtnumuk` | `${date:dd/MM/yyyy}` | UK and most of the world: 29/12/2026. |
| `;dtwordus` | `${date:dddd, MMMM d, yyyy}` | US with weekday: Tuesday, December 29, 2026. |
| `;dtworduk` | `${date:dddd d MMMM yyyy}` | UK with weekday: Tuesday 29 December 2026. |
| `;dtday` | `${date:dddd}` | The weekday: Tuesday. |
| `;dtyear` | `${year}` | The year: 2026. |

#### Dates and times: The time

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;dtclock12` | `${time:12-hour}` | 12-hour clock: 2:30 PM. |
| `;dtclock24` | `${time:24-hour}` | 24-hour clock: 14:30. |
| `;dtstamp` | `${date:yyyy-MM-dd} ${time:24-hour}` | Timestamp: 2026-12-29 14:30. |
| `;dtnow` | `${date}, ${time:12-hour}` | Date and time: December 29, 2026, 2:30 PM. |
| `;dtinhour` | `${time+1h:12-hour}` | An hour from now: 3:30 PM. |

#### Dates and times: Days from today

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;dttomorrow` | `${date:tomorrow:dddd, MMMM d}` | Tomorrow: Wednesday, December 30. |
| `;dtyesterday` | `${date:yesterday:dddd, MMMM d}` | Yesterday: Monday, December 28. |
| `;dtnextmon` | `${date:next monday:dddd, MMMM d}` | Next Monday: Monday, January 4. |
| `;dtnextfri` | `${date:next friday:dddd, MMMM d}` | Next Friday: Friday, January 1. |
| `;dtweek` | `${date+7d:dddd, MMMM d}` | A week from today: Tuesday, January 5. |
| `;dt2work` | `${date+2 workdays:dddd, MMMM d}` | Two working days ahead: Thursday, December 31. |
| `;dt5work` | `${date+5 workdays:dddd, MMMM d}` | Five working days ahead: Tuesday, January 5. |
| `;dtmonth` | `${date+1m:MMMM d, yyyy}` | A month from today: January 29, 2027. |

#### Dates and times: Phrases

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;dtasof` | `As of ${date:MMMM d, yyyy}, ` | Start of a dated statement. |
| `;dtupdated` | `Last updated: ${date}` | Document footer. |
| `;dtlog` | `## ${date:yyyy-MM-dd}, ${date:dddd}\n\n${cursor}` | A journal or log heading in Markdown. |
| `;dtcopyright` | `© ${year} ${field:Owner; remember}` | Copyright line with this year. |
| `;dtdue` | `Due ${datefield:Due date=+7d}` | Asks for a due date, starting a week ahead. |

### 22. Meeting notes and agendas

An agenda, meeting notes, action items, invitations and the sentences that make a meeting accessible.

**For:** Anyone who chairs, minutes or organizes meetings, in person or online.

**Abbreviations:** `;mt` and a short word: `;mtagenda`, `;mtaction`.

#### Meeting notes and agendas: Templates

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;mtagenda` | `Agenda: ${field:Meeting name}\nDate: ${datefield:Date}\nTime: ${field:Time}\nWhere: ${field:Place or link}\n\n1. Welcome and introductions\n2. ${cursor}\n3. Any other business\n4. Date of the next meeting\n` | An agenda. |
| `;mtnotes` | `Meeting notes: ${field:Meeting name}\nDate: ${date}\nPresent: ${field:Who was there}\nApologies: ${field:Who sent apologies=None}\nNotes by: ${field:Your name; remember}\n\nDecisions\n- \n\nAction items\n- \n\nNotes\n${cursor}\n` | Meeting notes, dated today. |
| `;mtrecap` | `Thank you all for coming. A short summary of what we agreed:\n\n${area:Summary}\n\nAction items:\n\n${area:Action items}\n` | Follow-up email. |

#### Meeting notes and agendas: Lines for the notes

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;mtaction` | `Action: ${field:Who} to ${field:Do what} by ${datefield:By when=+7d}.` | An action item with an owner and a date. |
| `;mtdecision` | `Decision: ${cursor}` | A decision. |
| `;mtpresent` | `Present: ${cursor}` | Who was there. |
| `;mtapologies` | `Apologies: ${cursor}` | Who could not come. |
| `;mtaob` | `Any other business` | Agenda item. |
| `;mtparking` | `Parking lot (to discuss later): ${cursor}` | An item set aside. |
| `;mtnext` | `Next meeting: ${datefield:Date=+7d} at ${field:Time}.` | Next meeting. |

#### Meeting notes and agendas: Invitations and changes

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;mtinvite` | `You are invited to ${field:Meeting name} on ${datefield:Date} at ${field:Time} (${field:Time zone=Eastern Time}). Join here: ${field:Link}\n\nThe agenda is below.\n\n${cursor}` | An invitation. |
| `;mtreschedule` | `I need to move our meeting on ${field:Original date}. Would ${field:New date and time} work instead?` | Rescheduling. |
| `;mtdecline` | `Thank you for the invitation. I am not able to attend on ${field:Date}, but please send me the notes.` | Declining. |

#### Meeting notes and agendas: Making the meeting accessible

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;mtaccess` | `If you need an accommodation to take part, such as captions, a sign language interpreter or the documents in advance, please let me know by ${field:Date}.` | Invite accommodation requests. |
| `;mtdocs` | `The documents for this meeting are attached as accessible Word files. Please tell me if you need another format.` | Accessible documents. |
| `;mtcaptions` | `Captions are available in this meeting. To turn them on, ${field:How to turn them on}.` | Captions notice. |
| `;mtrecording` | `This meeting is being recorded. Please say now if you have any concerns.` | Recording notice. |
| `;mtdescribe` | `For anyone listening, I will describe what is on the screen as I go.` | Describing shared slides. |
| `;mtnames` | `Please say your name before you speak, so everyone knows who is talking.` | Helps listeners and captioners. |

### 23. Job search and cover letters

A cover letter, thank-you and follow-up messages, offer replies, a resignation letter and interview phrases.

**For:** Job seekers, students, career and employment counselors, and vocational rehabilitation staff.

**Abbreviations:** `;jb` and a short word: `;jbcover`, `;jbthanks`.

Your name is remembered after the first time, so every letter after the first signs itself.

#### Job search and cover letters: Letters

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;jbcover` | `Dear ${field:Hiring manager's name=Hiring Manager},\n\nI am writing to apply for the ${field:Job title} position at ${field:Company}, which I saw on ${field:Where you saw it}. ${cursor}\n\nThank you for considering my application. I would welcome the chance to discuss how I could contribute to ${field:Company}.\n\nSincerely,\n${field:Your name; remember}` | A cover letter. |
| `;jbthanks` | `Dear ${field:Interviewer's name},\n\nThank you for taking the time to meet with me on ${field:Day} about the ${field:Job title} role. I enjoyed learning about ${field:Something you discussed}, and I am even more interested in joining ${field:Company}.\n\nPlease let me know if you need anything else from me.\n\nBest regards,\n${field:Your name; remember}` | Thank you after an interview. |
| `;jbfollow` | `Dear ${field:Name},\n\nI applied for the ${field:Job title} position on ${field:Date applied} and wanted to confirm that my application arrived. I am still very interested in the role and happy to provide anything else you need.\n\nBest regards,\n${field:Your name; remember}` | Following up on an application. |
| `;jbaccept` | `Dear ${field:Name},\n\nThank you for offering me the position of ${field:Job title}. I am delighted to accept, and I look forward to starting on ${field:Start date}.\n\nBest regards,\n${field:Your name; remember}` | Accepting an offer. |
| `;jbdecline` | `Dear ${field:Name},\n\nThank you for offering me the position of ${field:Job title}. After careful thought, I have decided to decline. I appreciated the time you and the team gave me, and I hope our paths cross again.\n\nBest regards,\n${field:Your name; remember}` | Declining an offer. |
| `;jbresign` | `Dear ${field:Manager's name},\n\nPlease accept this letter as notice of my resignation from my position as ${field:Job title}. My last day will be ${field:Last day}.\n\nThank you for the opportunities I have had here. I will do everything I can to make the handover smooth.\n\nSincerely,\n${field:Your name; remember}` | Resignation letter. |
| `;jbreference` | `Dear ${field:Name},\n\nI am applying for a ${field:Job title} role and wondered whether you would be willing to act as a reference for me. I enjoyed working with you at ${field:Where}, and I think you could speak to ${field:What they could speak to}.\n\nThank you,\n${field:Your name; remember}` | Asking for a reference. |
| `;jbconnect` | `Hello ${field:Name}, I am ${field:Your role or field} and I admire your work on ${field:Their work}. I would value connecting and learning from your experience.` | Networking message. |

#### Job search and cover letters: Phrases

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;jbskills` | `In my current role as ${field:Current role} at ${field:Current employer}, I ${cursor}` | Experience sentence. |
| `;jbexcited` | `I was excited to see this role because ${cursor}` | Why this job. |
| `;jbavail` | `I am available for an interview on ${field:Days and times}.` | Availability. |
| `;jbaccom` | `For the interview, I would like to request an accommodation: ${field:What you need, such as the documents in advance or an accessible format}.` | Interview accommodation request. |
| `;jbsalary` | `My salary expectation is in the range of ${field:Range}, depending on the full benefits package.` | Salary range. |
| `;jbrefs` | `References are available on request.` | End of a résumé. |
| `;jbresume` | `résumé` | Correctly accented. |
| `;jbsummary` | `${field:Job title} with ${field:Number} years of experience in ${field:Field}. ${cursor}` | Résumé summary line. |
| `;jbstar` | `Situation: ${cursor}\nTask: \nAction: \nResult: ` | STAR outline for interview answers. |

### 24. Teacher comments

Report card comments, marking feedback and notes to families, with the student's name asked once and remembered.

**For:** Teachers, teachers of students with visual impairments, tutors and teaching assistants.

**Abbreviations:** `;tc` and a short word: `;tcprogress`, `;tcglow`.

The comments use the student's name, never "he" or "she", so they work for every student. The name is remembered, so a run of comments for one student asks once and then offers the same name; type a new name for the next student.

#### Teacher comments: Strengths

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;tcprogress` | `${field:Student name; remember} has made excellent progress in ${field:Subject} this term.` | Progress. |
| `;tceffort` | `${field:Student name; remember} works hard and puts real effort into every task.` | Effort. |
| `;tcparticipates` | `${field:Student name; remember} takes an active part in class discussions and shares thoughtful ideas.` | Participation. |
| `;tckind` | `${field:Student name; remember} is kind and helpful to classmates.` | Kindness. |
| `;tcindependent` | `${field:Student name; remember} works well independently and manages time well.` | Independence. |
| `;tcgroup` | `${field:Student name; remember} works well in a group, listens to others and contributes fairly.` | Group work. |
| `;tccreative` | `${field:Student name; remember} shows creativity and original thinking.` | Creativity. |
| `;tcreading` | `${field:Student name; remember} reads with growing fluency and understanding.` | Reading. |
| `;tcwriting` | `${field:Student name; remember}'s writing is well organized and clear.` | Writing. |
| `;tcunderstands` | `${field:Student name; remember} has a secure understanding of ${field:Topic}.` | Understanding of a topic. |
| `;tcquestions` | `${field:Student name; remember} asks thoughtful questions that deepen the discussion.` | Curiosity. |
| `;tcleader` | `${field:Student name; remember} shows leadership and is a good role model.` | Leadership. |
| `;tcimproved` | `${field:Student name; remember}'s ${field:Area} has improved noticeably since the start of the year.` | Improvement. |

#### Teacher comments: Next steps

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;tchomework` | `${field:Student name; remember} would benefit from completing homework more consistently.` | Homework. |
| `;tcfocus` | `${field:Student name; remember} is encouraged to stay focused during independent work.` | Focus. |
| `;tccheck` | `${field:Student name; remember} should take time to check work carefully before handing it in.` | Checking work. |
| `;tcask` | `${field:Student name; remember} is encouraged to ask for help when something is unclear.` | Asking for help. |
| `;tcorganize` | `${field:Student name; remember} would benefit from keeping notes and materials better organized.` | Organization. |
| `;tcreadhome` | `Reading at home for ${field:Minutes=20} minutes a day would help ${field:Student name; remember} build fluency.` | Reading at home. |
| `;tcpractice` | `Regular practice of ${field:Skill} at home would help ${field:Student name; remember} build confidence.` | Practice. |
| `;tcshare` | `${field:Student name; remember} has good ideas and is encouraged to share them in class more often.` | Speaking up. |
| `;tcontime` | `${field:Student name; remember} is encouraged to hand work in on time.` | Deadlines. |
| `;tcgoal` | `Next term, ${field:Student name; remember}'s goal is to ${field:Goal}.` | A goal. |

#### Teacher comments: Vision and access skills

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;tcbraille` | `${field:Student name; remember} is reading braille with growing speed and accuracy.` | Braille reading. |
| `;tcat` | `${field:Student name; remember} is becoming more independent with ${field:Assistive technology, such as a screen reader}.` | Assistive technology skills. |
| `;tcadvocacy` | `${field:Student name; remember} is learning to ask for accommodations and for materials in accessible formats.` | Self-advocacy. |
| `;tctravel` | `${field:Student name; remember} is traveling more independently around the school.` | Orientation and mobility. |

#### Teacher comments: Marking feedback

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;tcgood` | `Good work. ${cursor}` | Short praise. |
| `;tcexcellent` | `Excellent work!` | Strong praise. |
| `;tcevidence` | `Good point. Can you support it with evidence from the text?` | Ask for evidence. |
| `;tcworking` | `Show your working, so I can see how you reached the answer.` | Math working (UK and US). |
| `;tcexpand` | `Can you expand on this idea?` | Ask for more. |
| `;tccite` | `Remember to cite your sources.` | Citations. |
| `;tcredo` | `Please correct this and hand it in again by ${datefield:By=+7d}.` | Resubmission with a date. |
| `;tcseeme` | `Please see me about this assignment.` | Talk in person. |
| `;tcscore` | `Score: ${field:Score} out of ${field:Out of}. ${cursor}` | A score. |
| `;tcglow` | `Glow: ${field:What went well}\nGrow: ${field:What to work on next}` | Glow and grow feedback. |

#### Teacher comments: To families

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;tcparent` | `Dear ${field:Parent or guardian's name},\n\nI am writing to let you know ${cursor}\n\nPlease contact me if you have any questions.\n\nKind regards,\n${field:Your name; remember}` | A note home. |
| `;tcnews` | `I wanted to share some good news about ${field:Student name; remember}: ${cursor}` | Good news. |
| `;tcmeet` | `I would like to arrange a meeting to talk about ${field:Student name; remember}'s progress. Are you available on ${field:Days and times}?` | Ask to meet. |

### 25. Medical terms and abbreviations, written out

Prescription abbreviations, tests, conditions and eye-care terms typed out in full, plus a few patient messages.

**For:** Patients and caregivers reading or writing about care, medical transcriptionists, and anyone keeping health notes.

**Abbreviations:** `;mx` and the abbreviation as clinicians write it, in small letters: `;mxbid`, `;mxcbc`.

Every entry turns a medical abbreviation into plain words, which is the safe direction: several abbreviations here (QD, QOD, U, OD, OS, OU, HS, SC) are on safety lists precisely because the short form gets misread. These are words and phrases only, not medical advice. US terms; UK differences are in the notes.

#### Medical terms and abbreviations, written out: How and when medicine is taken

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;mxqd` | `daily` | QD. Write it out: on the Joint Commission's Do Not Use list. |
| `;mxqod` | `every other day` | QOD. Write it out: on the Joint Commission's Do Not Use list. |
| `;mxbid` | `twice a day` | BID, from Latin bis in die. |
| `;mxtid` | `three times a day` | TID. |
| `;mxqid` | `four times a day` | QID. |
| `;mxq4h` | `every 4 hours` | q4h. |
| `;mxq6h` | `every 6 hours` | q6h. |
| `;mxq8h` | `every 8 hours` | q8h. |
| `;mxq12h` | `every 12 hours` | q12h. |
| `;mxqhs` | `at bedtime` | QHS or HS. Write it out: on the ISMP list of error-prone abbreviations. |
| `;mxprn` | `as needed` | PRN, from Latin pro re nata. |
| `;mxac` | `before meals` | AC, from Latin ante cibum. |
| `;mxpc` | `after meals` | PC, from Latin post cibum. |
| `;mxstat` | `immediately` | STAT. |
| `;mxpo` | `by mouth` | PO, from Latin per os. |
| `;mxnpo` | `nothing by mouth` | NPO, from Latin nil per os. |
| `;mxsl` | `under the tongue (sublingual)` | SL. |
| `;mxim` | `into a muscle (intramuscular)` | IM. |
| `;mxiv` | `into a vein (intravenous)` | IV. |
| `;mxsubq` | `under the skin (subcutaneous)` | SC, SQ or subq. Write it out: on the ISMP list of error-prone abbreviations. |
| `;mxunits` | `units` | U. Write it out: on the Joint Commission's Do Not Use list. |
| `;mxgtt` | `drops` | gtt, from Latin guttae. |
| `;mxtab` | `tablet` | tab. |
| `;mxcap` | `capsule` | cap. |

#### Medical terms and abbreviations, written out: Vital signs and tests

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;mxbp` | `blood pressure (BP)` | Spelled out. |
| `;mxhr` | `heart rate (HR)` | Spelled out. |
| `;mxrr` | `respiratory rate (RR)` | Spelled out. |
| `;mxspo2` | `oxygen saturation (SpO2)` | Spelled out. |
| `;mxbmi` | `body mass index (BMI)` | Spelled out. |
| `;mxcbc` | `complete blood count (CBC)` | UK: full blood count (FBC). |
| `;mxbmp` | `basic metabolic panel (BMP)` | Spelled out. |
| `;mxcmp` | `comprehensive metabolic panel (CMP)` | Spelled out. |
| `;mxa1c` | `hemoglobin A1c (HbA1c)` | UK spelling: haemoglobin. |
| `;mxldl` | `low-density lipoprotein (LDL) cholesterol` | Spelled out. |
| `;mxhdl` | `high-density lipoprotein (HDL) cholesterol` | Spelled out. |
| `;mxecg` | `electrocardiogram (ECG or EKG)` | Spelled out. |
| `;mxeeg` | `electroencephalogram (EEG)` | Spelled out. |
| `;mxmri` | `magnetic resonance imaging (MRI)` | Spelled out. |
| `;mxct` | `computed tomography (CT) scan` | Spelled out. |

#### Medical terms and abbreviations, written out: Conditions

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;mxhtn` | `hypertension (high blood pressure)` | HTN. |
| `;mxmi` | `myocardial infarction (heart attack)` | MI. |
| `;mxchf` | `congestive heart failure (CHF)` | Spelled out. |
| `;mxcopd` | `chronic obstructive pulmonary disease (COPD)` | Spelled out. |
| `;mxcva` | `cerebrovascular accident (stroke)` | CVA. |
| `;mxtia` | `transient ischemic attack (TIA)` | UK spelling: ischaemic. |
| `;mxdvt` | `deep vein thrombosis (DVT)` | Spelled out. |
| `;mxpe` | `pulmonary embolism (PE)` | Spelled out. |
| `;mxgerd` | `gastroesophageal reflux disease (GERD)` | UK: gastro-oesophageal reflux disease (GORD). |
| `;mxuti` | `urinary tract infection (UTI)` | Spelled out. |
| `;mxt1d` | `type 1 diabetes` | Spelled out. |
| `;mxt2d` | `type 2 diabetes` | Spelled out. |
| `;mxra` | `rheumatoid arthritis (RA)` | Spelled out. |
| `;mxms` | `multiple sclerosis (MS)` | As a diagnosis; MS for a drug name is on the Do Not Use list. |

#### Medical terms and abbreviations, written out: Eyes and vision

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;mxod` | `right eye` | OD. Write it out: on the ISMP list of error-prone abbreviations. |
| `;mxos` | `left eye` | OS. Write it out: on the ISMP list of error-prone abbreviations. |
| `;mxou` | `both eyes` | OU. Write it out: on the ISMP list of error-prone abbreviations. |
| `;mxva` | `visual acuity (VA)` | Spelled out. |
| `;mxvf` | `visual field` | Spelled out. |
| `;mxiop` | `intraocular pressure (IOP)` | Spelled out. |
| `;mxlp` | `light perception (LP)` | Spelled out. |
| `;mxnlp` | `no light perception (NLP)` | Spelled out. |
| `;mxamd` | `age-related macular degeneration (AMD)` | Spelled out. |
| `;mxdr` | `diabetic retinopathy` | Spelled out. |
| `;mxrp` | `retinitis pigmentosa (RP)` | Spelled out. |
| `;mxrop` | `retinopathy of prematurity (ROP)` | Spelled out. |
| `;mxlca` | `Leber congenital amaurosis (LCA)` | Spelled out. |
| `;mxlhon` | `Leber hereditary optic neuropathy (LHON)` | Spelled out. |
| `;mxonh` | `optic nerve hypoplasia (ONH)` | Spelled out. |
| `;mxcvi` | `cerebral visual impairment (CVI)` | Also called cortical visual impairment. |

#### Medical terms and abbreviations, written out: Records and care

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;mxdx` | `diagnosis` | Dx. |
| `;mxrx` | `prescription` | Rx. |
| `;mxtx` | `treatment` | Tx. |
| `;mxhx` | `history` | Hx. |
| `;mxsx` | `symptoms` | Sx. |
| `;mxfx` | `fracture` | Fx. |
| `;mxphys` | `physical therapy (PT)` | UK: physiotherapy. |
| `;mxocc` | `occupational therapy (OT)` | Spelled out. |
| `;mxadl` | `activities of daily living (ADLs)` | Spelled out. |
| `;mxdnr` | `do not resuscitate (DNR)` | Spelled out. |
| `;mxnsaid` | `nonsteroidal anti-inflammatory drug (NSAID)` | Spelled out. |
| `;mxotc` | `over the counter (OTC)` | Spelled out. |
| `;mxprimary` | `primary care provider (PCP)` | PCP. UK: GP. |
| `;mxer` | `emergency room (ER)` | UK: accident and emergency (A&E). |
| `;mxicu` | `intensive care unit (ICU)` | Spelled out. |
| `;mxehr` | `electronic health record (EHR)` | Spelled out. |
| `;mxhipaa` | `Health Insurance Portability and Accountability Act (HIPAA)` | US. |

#### Medical terms and abbreviations, written out: Messages to a practice

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;mxappt` | `I would like to make an appointment with ${field:Doctor or clinic} about ${field:Reason}. I am available ${field:Days and times}.` | Booking. |
| `;mxrefill` | `I would like to request a refill of ${field:Medicine and strength}, prescribed by ${field:Prescriber}.` | Refill request. |
| `;mxformat` | `I am blind, so please send my test results, visit summaries and letters in an accessible format, such as ${field:Format=email or an accessible PDF}.` | Accessible formats request. |

### 26. Legal and formal phrases

Latin legal terms, contract and correspondence phrases, and disability rights terms, correctly spelled.

**For:** Legal writers, paralegals, advocates, HR staff, students, and business writers.

**Abbreviations:** `;lg` and a short word: `;lgprobono`, `;lgwithout`.

Terms and phrases only, with US usage. Nothing here is legal advice.

#### Legal and formal phrases: Latin and French in law

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;lgprobono` | `pro bono` | Free of charge, for the public good. |
| `;lgprose` | `pro se` | Representing oneself in court (UK: litigant in person). |
| `;lgbonafide` | `bona fide` | In good faith; genuine. |
| `;lghabeas` | `habeas corpus` | A writ requiring a person to be brought before a court. |
| `;lgvoirdire` | `voir dire` | Questioning of potential jurors or witnesses. |
| `;lgresjudicata` | `res judicata` | A matter already decided. |
| `;lgstare` | `stare decisis` | Following precedent. |
| `;lgamicus` | `amicus curiae` | Friend of the court. |
| `;lgetal` | `et al.` | And others. |
| `;lginteralia` | `inter alia` | Among other things. |
| `;lgprimafacie` | `prima facie` | On first view; at first sight. |
| `;lgmensrea` | `mens rea` | Guilty mind; criminal intent. |
| `;lgdefacto` | `de facto` | In fact, whether or not by law. |
| `;lgdejure` | `de jure` | By law. |
| `;lgincamera` | `in camera` | In private, in a judge's chambers. |
| `;lgexparte` | `ex parte` | For one party, without the other present. |
| `;lgducestecum` | `subpoena duces tecum` | A subpoena to bring documents. |
| `;lgsubjudice` | `sub judice` | Under judicial consideration. |
| `;lgforcemajeure` | `force majeure` | An unforeseeable event beyond control. |
| `;lgcaveat` | `caveat emptor` | Let the buyer beware. |
| `;lgversus` | `v.` | Versus, in a case name: Smith v. Jones. |

#### Legal and formal phrases: Contracts and correspondence

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;lgwithout` | `Without prejudice` | Heading for settlement correspondence. |
| `;lgnotwithstanding` | `Notwithstanding the foregoing, ` | Despite what was said before. |
| `;lghereinafter` | `(hereinafter referred to as "${field:Short name}")` | Defining a short name. |
| `;lgpursuant` | `pursuant to ` | In accordance with. |
| `;lgwitness` | `IN WITNESS WHEREOF, the parties have executed this Agreement as of the date first written above.` | Contract signing clause. |
| `;lgundersigned` | `the undersigned` | The person signing. |
| `;lgprivileged` | `Privileged and confidential: attorney-client communication` | Header for privileged email. |
| `;lgsworn` | `Subscribed and sworn to before me on ${date}.` | Notary line with today's date; check your state's exact wording. |
| `;lgpoa` | `power of attorney` | The phrase. |
| `;lgesq` | `Esq.` | Esquire, after an attorney's name. |
| `;lgjd` | `Juris Doctor (J.D.)` | US law degree. |

#### Legal and formal phrases: Disability rights

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;lgreasonable` | `reasonable accommodation` | ADA term (UK Equality Act: reasonable adjustment). |
| `;lgundue` | `undue hardship` | ADA employer defense. |
| `;lginteractive` | `interactive process` | ADA employer and employee discussion. |
| `;lgeffective` | `effective communication` | ADA Titles II and III. |
| `;lgauxiliary` | `auxiliary aids and services` | ADA term, such as braille, captioning or interpreters. |
| `;lgrequest` | `Dear ${field:Name},\n\nI am writing to request a reasonable accommodation under the Americans with Disabilities Act. Because of ${field:Disability or need, in as much detail as you choose}, I need ${field:The accommodation} so that I can ${field:What it lets you do}.\n\nI am happy to discuss this as part of the interactive process. Please reply by ${datefield:Reply by=+14d}.\n\nSincerely,\n${field:Your name; remember}` | Accommodation request letter: a starting point, not legal advice. |

### 27. Latin and borrowed words, correctly accented

Latin phrases and words English borrowed from French, Spanish, German and others, with their accents: déjà vu, piñata, naïve.

**For:** Everyone who writes in English, and especially anyone whose keyboard or spelling checker drops the accents.

**Abbreviations:** `;lw` and the word without accents or spaces: `;lwdejavu`, `;lwpinata`.

Many of these are also correct in English without their accents (cafe, naive, resume). The accented spellings here are the traditional ones and the ones most style guides prefer for formal writing.

#### Latin and borrowed words, correctly accented: Latin

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;lwadhoc` | `ad hoc` | For this purpose only. |
| `;lwadinfinitum` | `ad infinitum` | Endlessly. |
| `;lwadnauseam` | `ad nauseam` | To a tiresome degree. |
| `;lwapriori` | `a priori` | From reasoning, before experience. |
| `;lwaposteriori` | `a posteriori` | From experience. |
| `;lwcarpediem` | `carpe diem` | Seize the day. |
| `;lwcirca` | `circa` | Around (a date): circa 1850. |
| `;lwcv` | `curriculum vitae` | CV. |
| `;lwetc` | `et cetera` | And so on. |
| `;lwinsitu` | `in situ` | In its original place. |
| `;lwinvitro` | `in vitro` | In a test tube. |
| `;lwinvivo` | `in vivo` | In a living body. |
| `;lwipsofacto` | `ipso facto` | By that very fact. |
| `;lwlinguafranca` | `lingua franca` | A shared language. |
| `;lwmagnumopus` | `magnum opus` | Great work. |
| `;lwmeaculpa` | `mea culpa` | My fault. |
| `;lwmodusoperandi` | `modus operandi` | Method of working. |
| `;lwnonsequitur` | `non sequitur` | Something that does not follow. |
| `;lwpercapita` | `per capita` | Per person. |
| `;lwperannum` | `per annum` | Per year. |
| `;lwperse` | `per se` | In itself. |
| `;lwpersona` | `persona non grata` | An unwelcome person. |
| `;lwpostmortem` | `post mortem` | After death; hyphenated (post-mortem) as an adjective. |
| `;lwprorata` | `pro rata` | In proportion. |
| `;lwquidproquo` | `quid pro quo` | Something for something. |
| `;lwsic` | `[sic]` | Quoted exactly, errors included. |
| `;lwsinequanon` | `sine qua non` | An essential condition. |
| `;lwstatusquo` | `status quo` | The existing state. |
| `;lwtabularasa` | `tabula rasa` | A blank slate. |
| `;lwviceversa` | `vice versa` | The other way round. |
| `;lwcumlaude` | `cum laude` | With honors. |
| `;lwmagna` | `magna cum laude` | With great honors. |
| `;lwsumma` | `summa cum laude` | With highest honors. |
| `;lwalmamater` | `alma mater` | One's former school. |
| `;lwdeusex` | `deus ex machina` | A contrived rescue in a plot. |

#### Latin and borrowed words, correctly accented: From French

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;lwdejavu` | `déjà vu` | Accented spelling. |
| `;lwfauxpas` | `faux pas` | Accented spelling. |
| `;lwraisondetre` | `raison d'être` | Accented spelling. |
| `;lwalacarte` | `à la carte` | Accented spelling. |
| `;lwalamode` | `à la mode` | Accented spelling. |
| `;lwbonappetit` | `bon appétit` | Accented spelling. |
| `;lwcafe` | `café` | Accented spelling. |
| `;lwaulait` | `café au lait` | Accented spelling. |
| `;lwcliche` | `cliché` | Accented spelling. |
| `;lwnaive` | `naïve` | Accented spelling. |
| `;lwfacade` | `façade` | Accented spelling. |
| `;lwfiancem` | `fiancé` | A man engaged to be married. |
| `;lwfiancef` | `fiancée` | A woman engaged to be married. |
| `;lwprotege` | `protégé` | Accented spelling. |
| `;lwvisavis` | `vis-à-vis` | Accented spelling. |
| `;lwcoupdetat` | `coup d'état` | Accented spelling. |
| `;lwjoiedevivre` | `joie de vivre` | Accented spelling. |
| `;lwbrulee` | `crème brûlée` | Accented spelling. |
| `;lwdelacreme` | `crème de la crème` | Accented spelling. |
| `;lwentree` | `entrée` | US: a main course; UK: a starter. |
| `;lwsoiree` | `soirée` | Accented spelling. |
| `;lwpiece` | `pièce de résistance` | Accented spelling. |
| `;lwteteatete` | `tête-à-tête` | Accented spelling. |
| `;lwnee` | `née` | Born as: Jane Smith, née Brown. |
| `;lwattache` | `attaché` | Accented spelling. |
| `;lwcommunique` | `communiqué` | Accented spelling. |
| `;lwdecor` | `décor` | Accented spelling. |
| `;lweclair` | `éclair` | Accented spelling. |
| `;lwpapiermache` | `papier-mâché` | Accented spelling. |
| `;lwpasse` | `passé` | Accented spelling. |
| `;lwpremiere` | `première` | Accented spelling. |
| `;lwpuree` | `purée` | Accented spelling. |
| `;lwsaute` | `sauté` | Accented spelling. |
| `;lwtouche` | `touché` | Accented spelling. |
| `;lwmatinee` | `matinée` | Accented spelling. |
| `;lwexpose` | `exposé` | Accented spelling. |

#### Latin and borrowed words, correctly accented: From Spanish, German and others

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;lwpinata` | `piñata` | Accented spelling. |
| `;lwjalapeno` | `jalapeño` | Accented spelling. |
| `;lwquinceanera` | `quinceañera` | Accented spelling. |
| `;lwelnino` | `El Niño` | Also a weather term. |
| `;lwlanina` | `La Niña` | Also a weather term. |
| `;lwdoppelganger` | `doppelgänger` | Accented spelling. |
| `;lwzeitgeist` | `Zeitgeist` | Capitalized as in German; English often writes zeitgeist. |
| `;lwschadenfreude` | `Schadenfreude` | Capitalized as in German. |
| `;lwwanderlust` | `wanderlust` | Accented spelling. |
| `;lwsmorgasbord` | `smörgåsbord` | From Swedish. |

### 28. Spanish phrases and words

Greetings, courtesy, email openings and closings, celebrations and common accented words in Spanish.

**For:** Spanish speakers on an English keyboard, learners, teachers, and anyone writing to Spanish-speaking contacts.

**Abbreviations:** `;es` and the phrase without accents or spaces: `;esgracias`, `;esmanana`.

Phrases include the opening ¡ and ¿ that Spanish puts before exclamations and questions. Where Spain and Latin America differ, the note says which is which. Letters in Spanish put a colon after the greeting (Estimada Ana:), as here.

#### Spanish phrases and words: Greetings

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;eshola` | `¡Hola!` | Hello. |
| `;esbuenosdias` | `Buenos días` | Good morning. |
| `;esbuenastardes` | `Buenas tardes` | Good afternoon. |
| `;esbuenasnoches` | `Buenas noches` | Good evening, good night. |
| `;esquetal` | `¿Qué tal?` | How are things? |
| `;escomoestas` | `¿Cómo estás?` | How are you? (informal) |
| `;escomousted` | `¿Cómo está usted?` | How are you? (formal) |
| `;esmuchogusto` | `Mucho gusto.` | Pleased to meet you. |
| `;eshastaluego` | `Hasta luego.` | See you later. |
| `;eshastamanana` | `Hasta mañana.` | See you tomorrow. |
| `;esadios` | `Adiós.` | Goodbye. |

#### Spanish phrases and words: Courtesy

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;esgracias` | `Muchas gracias.` | Thank you very much. |
| `;esdenada` | `De nada.` | You are welcome. |
| `;esporfavor` | `por favor` | Please. |
| `;esperdon` | `Perdón.` | Sorry; excuse me. |
| `;esdisculpe` | `Disculpe.` | Excuse me (formal). |
| `;eslosiento` | `Lo siento.` | I am sorry. |
| `;esnohay` | `No hay problema.` | No problem. |

#### Spanish phrases and words: Email and letters

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;esestimado` | `${choice:Saludo\|Estimada\|Estimado} ${field:Nombre}:` | Dear (to a woman or a man). |
| `;esmuysenores` | `Muy señores míos:` | Dear Sirs (formal, mostly Spain). |
| `;essumensaje` | `Gracias por su mensaje.` | Thank you for your message (formal). |
| `;esadjunto` | `Le adjunto ${field:Documento}.` | I attach (formal). |
| `;esquedo` | `Quedo a su disposición para cualquier consulta.` | I remain at your disposal for any questions. |
| `;esespero` | `Quedo a la espera de su respuesta.` | I look forward to your reply. |
| `;esatentamente` | `Atentamente,\n${field:Your name; remember}` | Yours sincerely (formal). |
| `;escordiales` | `Saludos cordiales,\n${field:Your name; remember}` | Kind regards. |
| `;esunsaludo` | `Un saludo,\n${field:Your name; remember}` | Regards (common in Spain). |
| `;esabrazo` | `Un abrazo,\n${field:Your name; remember}` | A hug: warm, informal. |

#### Spanish phrases and words: Celebrations

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;escumple` | `¡Feliz cumpleaños!` | Happy birthday! |
| `;esnavidad` | `¡Feliz Navidad!` | Merry Christmas! |
| `;esanonuevo` | `¡Feliz Año Nuevo!` | Happy New Year! |
| `;esfelicidades` | `¡Felicidades!` | Congratulations! (everywhere) |
| `;esenhorabuena` | `¡Enhorabuena!` | Congratulations! (mostly Spain) |

#### Spanish phrases and words: Common accented words

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;esmanana` | `mañana` | Tomorrow; morning. |
| `;esyear` | `año` | Year. |
| `;estambien` | `también` | Also. |
| `;esinformacion` | `información` | Information. |
| `;esnumero` | `número` | Number. |
| `;estelefono` | `teléfono` | Telephone. |
| `;escorreo` | `correo electrónico` | Email. |
| `;esdireccion` | `dirección` | Address; direction. |
| `;essir` | `señor` | Mr.; sir. |
| `;esmadam` | `señora` | Mrs.; madam. |
| `;esmiss` | `señorita` | Miss. |
| `;esnino` | `niño` | Child (boy). |
| `;esespanol` | `español` | Spanish. |
| `;esingles` | `inglés` | English. |
| `;esdespues` | `después` | After. |
| `;esaqui` | `aquí` | Here. |
| `;esmas` | `más` | More. |
| `;esyes` | `sí` | Yes (with accent; si without it means if). |
| `;esporque` | `¿Por qué?` | Why? |
| `;esdonde` | `¿Dónde?` | Where? |
| `;esfacil` | `fácil` | Easy. |
| `;esdificil` | `difícil` | Difficult. |
| `;espagina` | `página` | Page. |
| `;esmusica` | `música` | Music. |

### 29. French phrases and words

Greetings, courtesy, letter openings and formal closings, celebrations and common accented words in French.

**For:** French speakers on an English keyboard, learners, teachers, and anyone writing to French-speaking contacts.

**Abbreviations:** `;fr` and the phrase without accents or spaces: `;frmerci`, `;frdeja`.

French typography in France puts a narrow non-breaking space before ? and ! (and ; and an ordinary non-breaking space before :). The phrases here include it, so the mark never starts a new line on its own. Canadian French usually leaves that space out; delete it if you write for Quebec. Apostrophes are typed straight (') for simplicity.

#### French phrases and words: Greetings

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;frbonjour` | `Bonjour` | Hello, good morning. |
| `;frbonsoir` | `Bonsoir` | Good evening. |
| `;frsalut` | `Salut` | Hi (informal). |
| `;frcava` | `Ça va ?` | How are you? (informal) |
| `;frcomment` | `Comment allez-vous ?` | How are you? (formal) |
| `;frenchante` | `Enchanté.` | Pleased to meet you (a woman writes Enchantée). |
| `;fraurevoir` | `Au revoir.` | Goodbye. |
| `;frabientot` | `À bientôt.` | See you soon. |
| `;frademain` | `À demain.` | See you tomorrow. |
| `;frbonnejournee` | `Bonne journée.` | Have a good day. |
| `;frbonnesoiree` | `Bonne soirée.` | Have a good evening. |

#### French phrases and words: Courtesy

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;frmerci` | `Merci beaucoup.` | Thank you very much. |
| `;frjevous` | `Je vous en prie.` | You are welcome (formal). |
| `;frderien` | `De rien.` | You are welcome. |
| `;frsvp` | `s'il vous plaît` | Please (formal). |
| `;frexcusez` | `Excusez-moi.` | Excuse me. |
| `;frdesole` | `Désolé.` | Sorry (a woman writes Désolée). |
| `;frpasdeprobleme` | `Pas de problème.` | No problem. |

#### French phrases and words: Email and letters

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;frmadamemonsieur` | `Madame, Monsieur,` | Dear Sir or Madam. |
| `;frcher` | `${choice:Formule\|Chère\|Cher} ${field:Nom},` | Dear (to a woman or a man). |
| `;frvotremessage` | `Merci pour votre message.` | Thank you for your message. |
| `;frcijoint` | `Veuillez trouver ci-joint ${field:Document}.` | Please find attached. |
| `;frdisposition` | `Je reste à votre disposition pour tout renseignement complémentaire.` | I remain available for any further information. |
| `;frattente` | `Dans l'attente de votre réponse, ` | Looking forward to your reply. |
| `;frcordialement` | `Cordialement,\n${field:Your name; remember}` | Regards: the usual email close. |
| `;frbiencordialement` | `Bien cordialement,\n${field:Your name; remember}` | Kind regards. |
| `;frdistinguees` | `Je vous prie d'agréer, ${field:Formule=Madame, Monsieur}, l'expression de mes salutations distinguées.\n\n${field:Your name; remember}` | Formal letter close. |

#### French phrases and words: Celebrations

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;franniversaire` | `Joyeux anniversaire !` | Happy birthday! |
| `;frjoyeuxnoel` | `Joyeux Noël !` | Merry Christmas! |
| `;frbonneannee` | `Bonne année !` | Happy New Year! |
| `;frfelicitations` | `Félicitations !` | Congratulations! |

#### French phrases and words: Common accented words

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;frtres` | `très` | Very. |
| `;frdeja` | `déjà` | Already. |
| `;frou` | `où` | Where (ou without the accent means or). |
| `;fretre` | `être` | To be. |
| `;frapres` | `après` | After. |
| `;freleve` | `élève` | Pupil. |
| `;frfrancais` | `français` | French. |
| `;frete` | `été` | Summer; been. |
| `;frpremiere` | `première` | First (feminine). |
| `;frprobleme` | `problème` | Problem. |
| `;frfenetre` | `fenêtre` | Window. |
| `;frgarcon` | `garçon` | Boy. |
| `;frecole` | `école` | School. |
| `;frmeme` | `même` | Same; even. |
| `;frpeutetre` | `peut-être` | Maybe. |
| `;frhopital` | `hôpital` | Hospital. |
| `;frtelephone` | `téléphone` | Telephone. |

### 30. German phrases and words

Greetings, courtesy, letter openings and closings, celebrations and common words with umlauts and ß.

**For:** German speakers on an English keyboard, learners, teachers, and anyone writing to German-speaking contacts.

**Abbreviations:** `;de` and the phrase written the way German is written without umlauts: ae for ä, oe for ö, ue for ü, ss for ß. So `;defuer` gives für and `;destrasse` gives Straße.

German letters and emails put no comma after the closing (Mit freundlichen Grüßen, then the name on the next line), and the phrases here follow that. Formal phrases use Sie. Swiss German writes ss instead of ß.

#### German phrases and words: Greetings

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;dehallo` | `Hallo` | Hello. |
| `;degutenmorgen` | `Guten Morgen` | Good morning. |
| `;degutentag` | `Guten Tag` | Good day, hello. |
| `;degutenabend` | `Guten Abend` | Good evening. |
| `;degutenacht` | `Gute Nacht` | Good night. |
| `;degruessgott` | `Grüß Gott` | Hello (southern Germany and Austria). |
| `;dewiegehts` | `Wie geht's?` | How are you? (informal) |
| `;dewiegehtesihnen` | `Wie geht es Ihnen?` | How are you? (formal) |
| `;deaufwiedersehen` | `Auf Wiedersehen.` | Goodbye. |
| `;detschuess` | `Tschüss!` | Bye! |
| `;debismorgen` | `Bis morgen.` | See you tomorrow. |
| `;debisbald` | `Bis bald.` | See you soon. |

#### German phrases and words: Courtesy

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;dedanke` | `Vielen Dank.` | Thank you very much. |
| `;debitte` | `Bitte.` | Please; you are welcome. |
| `;degerngeschehen` | `Gern geschehen.` | You are welcome. |
| `;deentschuldigung` | `Entschuldigung.` | Excuse me; sorry. |
| `;detutmirleid` | `Es tut mir leid.` | I am sorry. |
| `;dekeinproblem` | `Kein Problem.` | No problem. |

#### German phrases and words: Email and letters

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;desehrgeehrte` | `Sehr geehrte Damen und Herren,` | Dear Sir or Madam. |
| `;desgfrau` | `Sehr geehrte Frau ${field:Nachname},` | Dear Ms. (formal). |
| `;desgherr` | `Sehr geehrter Herr ${field:Nachname},` | Dear Mr. (formal). |
| `;deliebe` | `${choice:Anrede\|Liebe\|Lieber} ${field:Name},` | Dear (to a woman or a man, informal). |
| `;deihrenachricht` | `Vielen Dank für Ihre Nachricht.` | Thank you for your message. |
| `;deanbei` | `Anbei finden Sie ${field:Dokument}.` | Please find attached. |
| `;defragen` | `Bei Fragen stehe ich Ihnen gerne zur Verfügung.` | I am happy to answer any questions. |
| `;defreue` | `Ich freue mich auf Ihre Antwort.` | I look forward to your reply. |
| `;demfg` | `Mit freundlichen Grüßen\n${field:Your name; remember}` | Yours sincerely (formal). |
| `;debestegruesse` | `Beste Grüße\n${field:Your name; remember}` | Best regards. |
| `;devielegruesse` | `Viele Grüße\n${field:Your name; remember}` | Many greetings: friendly. |
| `;deherzlichegruesse` | `Herzliche Grüße\n${field:Your name; remember}` | Warm regards. |
| `;delg` | `Liebe Grüße\n${field:Your name; remember}` | Love: friends and family. |

#### German phrases and words: Celebrations

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;degeburtstag` | `Alles Gute zum Geburtstag!` | Happy birthday! |
| `;deglueckwunsch` | `Herzlichen Glückwunsch!` | Congratulations! |
| `;deweihnachten` | `Frohe Weihnachten!` | Merry Christmas! |
| `;deneuesjahr` | `Frohes neues Jahr!` | Happy New Year! |

#### German phrases and words: Common words with umlauts and ß

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;defuer` | `für` | For. |
| `;deueber` | `über` | Over; about. |
| `;deschoen` | `schön` | Beautiful; nice. |
| `;denatuerlich` | `natürlich` | Of course. |
| `;demoeglich` | `möglich` | Possible. |
| `;degroesse` | `Größe` | Size. |
| `;demaedchen` | `Mädchen` | Girl. |
| `;defruehstueck` | `Frühstück` | Breakfast. |
| `;dezurueck` | `zurück` | Back. |
| `;destrasse` | `Straße` | Street. |
| `;deheissen` | `heißen` | To be called. |
| `;deweiss` | `weiß` | White; (I) know. |
| `;dehoeren` | `hören` | To hear. |
| `;demuessen` | `müssen` | Must. |
| `;dekoennen` | `können` | Can. |
| `;deaendern` | `ändern` | To change. |
| `;defuenf` | `fünf` | Five. |
| `;demaerz` | `März` | March. |

### 31. Portuguese phrases and words

Greetings, courtesy, email openings and closings, celebrations and common accented words in Portuguese.

**For:** Portuguese speakers on an English keyboard, learners, teachers, and anyone writing to Portuguese-speaking contacts.

**Abbreviations:** `;pt` and the phrase without accents or spaces: `;ptobrigado`, `;ptnao`.

Brazilian Portuguese is the default, because it has the most speakers. Where Portugal differs, the note says so.

#### Portuguese phrases and words: Greetings

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;ptola` | `Olá` | Hello. |
| `;ptoi` | `Oi` | Hi (Brazil). |
| `;ptbomdia` | `Bom dia` | Good morning. |
| `;ptboatarde` | `Boa tarde` | Good afternoon. |
| `;ptboanoite` | `Boa noite` | Good evening, good night. |
| `;pttudobem` | `Tudo bem?` | How are things? |
| `;ptcomovai` | `Como vai?` | How are you? |
| `;ptprazer` | `Muito prazer.` | Pleased to meet you. |
| `;ptatelogo` | `Até logo.` | See you later. |
| `;ptateamanha` | `Até amanhã.` | See you tomorrow. |
| `;pttchau` | `Tchau!` | Bye! |

#### Portuguese phrases and words: Courtesy

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;ptobrigado` | `Obrigado.` | Thank you (said by a man). |
| `;ptobrigada` | `Obrigada.` | Thank you (said by a woman). |
| `;ptdenada` | `De nada.` | You are welcome. |
| `;ptporfavor` | `por favor` | Please. |
| `;ptcomlicenca` | `Com licença.` | Excuse me. |
| `;ptdesculpe` | `Desculpe.` | Sorry. |
| `;ptsinto` | `Sinto muito.` | I am very sorry. |

#### Portuguese phrases and words: Email and letters

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;ptprezado` | `${choice:Saudação\|Prezada\|Prezado} ${field:Nome},` | Dear (formal, Brazil). |
| `;ptcaro` | `${choice:Saudação\|Cara\|Caro} ${field:Nome},` | Dear (both countries). |
| `;ptemanexo` | `Segue em anexo ${field:Documento}.` | Attached is (Brazil). |
| `;ptaguardo` | `Fico no aguardo do seu retorno.` | I look forward to your reply (Brazil). |
| `;ptdisposicao` | `Estou à disposição para qualquer dúvida.` | I am available for any questions. |
| `;ptatenciosamente` | `Atenciosamente,\n${field:Your name; remember}` | Yours sincerely (Brazil). |
| `;ptcordialmente` | `Cordialmente,\n${field:Your name; remember}` | Regards. |
| `;ptcumprimentos` | `Com os melhores cumprimentos,\n${field:Your name; remember}` | Best regards (Portugal). |
| `;ptabracos` | `Abraços,\n${field:Your name; remember}` | Hugs: friendly (Brazil). |

#### Portuguese phrases and words: Celebrations

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;ptaniversario` | `Feliz aniversário!` | Happy birthday! |
| `;ptnatal` | `Feliz Natal!` | Merry Christmas! |
| `;ptanonovo` | `Feliz Ano Novo!` | Happy New Year! |
| `;ptparabens` | `Parabéns!` | Congratulations! |

#### Portuguese phrases and words: Common accented words

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;ptnao` | `não` | No; not. |
| `;ptvoce` | `você` | You. |
| `;pttambem` | `também` | Also. |
| `;ptinformacao` | `informação` | Information. |
| `;ptportugues` | `português` | Portuguese. |
| `;ptcoracao` | `coração` | Heart. |
| `;ptacao` | `ação` | Action (Portugal writes ação too since the 1990 spelling agreement). |
| `;ptentao` | `então` | So; then. |
| `;ptmae` | `mãe` | Mother. |
| `;ptirma` | `irmã` | Sister. |
| `;ptpao` | `pão` | Bread. |
| `;ptja` | `já` | Already. |
| `;ptesta` | `está` | Is (estar). |
| `;ptlicao` | `lição` | Lesson. |
| `;ptmusica` | `música` | Music. |
| `;ptonibus` | `ônibus` | Bus (Brazil; Portugal says autocarro). |
| `;ptpossivel` | `possível` | Possible. |
| `;ptduvida` | `dúvida` | Question; doubt. |
| `;ptsaopaulo` | `São Paulo` | The city and state. |

### 32. Italian phrases and words

Greetings, courtesy, email openings and closings, celebrations, the days of the week and common accented words in Italian.

**For:** Italian speakers on an English keyboard, learners, teachers, and anyone writing to Italian-speaking contacts.

**Abbreviations:** `;it` and the phrase without accents or spaces: `;itgrazie`, `;itperche`.

Italian accents fall on the last letter. Most are grave (città, più, così), but perché, poiché and benché take an acute é, and the entries spell each one correctly.

#### Italian phrases and words: Greetings

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;itciao` | `Ciao` | Hi; bye (informal). |
| `;itbuongiorno` | `Buongiorno` | Good morning, hello. |
| `;itbuonasera` | `Buonasera` | Good evening. |
| `;itbuonanotte` | `Buonanotte` | Good night. |
| `;itcomesta` | `Come sta?` | How are you? (formal) |
| `;itcomeva` | `Come va?` | How is it going? |
| `;itpiacere` | `Piacere.` | Pleased to meet you. |
| `;itarrivederci` | `Arrivederci.` | Goodbye. |
| `;itapresto` | `A presto.` | See you soon. |
| `;itadomani` | `A domani.` | See you tomorrow. |

#### Italian phrases and words: Courtesy

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;itgrazie` | `Grazie mille.` | Thank you very much. |
| `;itprego` | `Prego.` | You are welcome. |
| `;itperfavore` | `per favore` | Please. |
| `;itscusi` | `Scusi.` | Excuse me (formal). |
| `;itmidispiace` | `Mi dispiace.` | I am sorry. |
| `;itdinulla` | `Di nulla.` | It was nothing. |

#### Italian phrases and words: Email and letters

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;itgentile` | `${choice:Saluto\|Gentile\|Gentilissima\|Gentilissimo} ${field:Nome},` | Dear (formal). |
| `;itegregio` | `Egregio ${field:Nome},` | Dear (very formal, to a man). |
| `;itinallegato` | `In allegato trova ${field:Documento}.` | Attached you will find. |
| `;itdisposizione` | `Resto a disposizione per qualsiasi chiarimento.` | I remain available for any clarification. |
| `;itattesa` | `In attesa di un Suo cortese riscontro, ` | Awaiting your kind reply. |
| `;itcordiali` | `Cordiali saluti,\n${field:Your name; remember}` | Kind regards. |
| `;itdistinti` | `Distinti saluti,\n${field:Your name; remember}` | Yours faithfully (formal). |
| `;itunsaluto` | `Un saluto,\n${field:Your name; remember}` | Regards (friendly). |

#### Italian phrases and words: Celebrations

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;itcompleanno` | `Buon compleanno!` | Happy birthday! |
| `;itauguri` | `Tanti auguri!` | Best wishes! |
| `;itnatale` | `Buon Natale!` | Merry Christmas! |
| `;itannonuovo` | `Felice anno nuovo!` | Happy New Year! |
| `;itcomplimenti` | `Complimenti!` | Well done! |

#### Italian phrases and words: Days with accents

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;itlunedi` | `lunedì` | Monday. |
| `;itmartedi` | `martedì` | Tuesday. |
| `;itmercoledi` | `mercoledì` | Wednesday. |
| `;itgiovedi` | `giovedì` | Thursday. |
| `;itvenerdi` | `venerdì` | Friday. |

#### Italian phrases and words: Common accented words

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;itperche` | `perché` | Why; because (acute accent). |
| `;itpoiche` | `poiché` | Since (acute accent). |
| `;itbenche` | `benché` | Although (acute accent). |
| `;itpiu` | `più` | More. |
| `;itcitta` | `città` | City. |
| `;itgia` | `già` | Already. |
| `;itcosi` | `così` | So; like this. |
| `;itcaffe` | `caffè` | Coffee. |
| `;ituniversita` | `università` | University. |
| `;itpero` | `però` | But. |
| `;itcio` | `ciò` | That. |
| `;itpuo` | `può` | Can (he, she, you formal). |
| `;itquantita` | `quantità` | Quantity. |
| `;itliberta` | `libertà` | Freedom. |

### 33. Podcast and internet radio

Show notes, chapters, intros and outros, transcript conventions, and on-air lines for internet radio.

**For:** Podcast hosts and producers, internet radio presenters, and people who write transcripts.

**Abbreviations:** `;pd` and a short word: `;pdshownotes`, `;pdnowplaying`.

The show name, host name and website are remembered after the first time, so the intro and outro fill themselves in.

#### Podcast and internet radio: Show notes and episodes

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;pdshownotes` | `${field:Show name; remember}, episode ${field:Episode number}: ${field:Episode title}\n\n${area:Summary}\n\nIn this episode:\n- ${cursor}\n\nLinks:\n- \n\nTranscript: ${field:Transcript address=https://}\n` | Show notes. |
| `;pdepisode` | `Episode ${field:Episode number}: ${field:Episode title}` | Episode title line. |
| `;pdchapterlist` | `Chapters:\n00:00 Introduction\n${cursor}` | Start of a chapter list. |
| `;pdchapterline` | `${field:Time, such as 12:34} ${field:Chapter title}` | One chapter. |
| `;pdguest` | `${field:Guest name} is ${field:Who they are}. Find ${field:Guest name} at ${field:Guest link}.` | Guest bio. |
| `;pdrecorded` | `Recorded on ${date}.` | Recording date. |
| `;pdcontent` | `Content note: this episode discusses ${field:Topics}.` | Content note. |
| `;pdlicense` | `Music: "${field:Track}" by ${field:Artist}, licensed under ${field:License, such as CC BY 4.0}.` | Music credit. |
| `;pdrss` | `RSS feed: ${field:Feed address=https://}` | Feed address. |

#### Podcast and internet radio: On the air

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;pdintro` | `Welcome to ${field:Show name; remember}, the show about ${field:Topic; remember}. I'm ${field:Host name; remember}.` | Opening script. |
| `;pdoutro` | `Thanks for listening to ${field:Show name; remember}. If you enjoyed this episode, please share it with a friend. Show notes and a full transcript are at ${field:Website; remember}.` | Closing script. |
| `;pdsubscribe` | `Subscribe wherever you get your podcasts.` | Call to subscribe. |
| `;pdreview` | `If you have a moment, a rating or review helps new listeners find the show.` | Ask for reviews. |
| `;pdfeedback` | `Send us your feedback at ${field:Email; remember}.` | Feedback address. |
| `;pdsponsor` | `This episode is supported by ${field:Sponsor}. ${cursor}` | Sponsor read. |
| `;pdtranscript` | `A full transcript of this episode is at ${field:Transcript address=https://}.` | Transcript notice. |

#### Podcast and internet radio: Internet radio

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;pdnowplaying` | `Now playing: "${field:Title}" by ${field:Artist}` | Now playing. |
| `;pdupnext` | `Coming up next: "${field:Title}" by ${field:Artist}` | Up next. |
| `;pdstationid` | `You're listening to ${field:Station name; remember}, ${field:Station slogan; remember}.` | Station identification. |
| `;pdschedule` | `${field:Show name} airs ${field:Day and time} on ${field:Station name; remember}.` | Schedule line. |
| `;pdlive` | `We're live! Listen at ${field:Stream address=https://}` | Going live. |
| `;pdrequest` | `Song request: "${field:Title}" by ${field:Artist}, for ${field:Dedicated to}.` | A listener request. |

#### Podcast and internet radio: Transcript conventions

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;pdspeaker` | `${field:Speaker name}: ` | Speaker label. |
| `;pdtimestamp` | `[${field:Time, such as 12:34}]` | Timestamp. |
| `;pdcrosstalk` | `[crosstalk]` | People talking at once. |
| `;pdinaudible` | `[inaudible ${field:Time, such as 12:34}]` | Unclear words, with the time. |
| `;pdlaughter` | `[laughter]` | Laughter. |
| `;pdmusic` | `[music]` | Music playing. |
| `;pdpause` | `[pause]` | A long pause. |

### 34. Ham radio

Q-codes, prosigns and common amateur radio abbreviations with their meanings, plus a CQ call, log line and net check-in.

**For:** Amateur radio operators, newcomers studying for a license, club newsletter writers and Elmers.

**Abbreviations:** `;am` (amateur) and the code in small letters: `;amqth`, `;am73`. Prosigns are `;amps` and the prosign: `;ampssk`.

Each Q-code and abbreviation types the code with its meaning in brackets, the style used when explaining it to a newcomer or in a club newsletter. Q-codes are the amateur meanings; each also has a question form (QTH? means "What is your location?").

#### Ham radio: Q-codes

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;amqrl` | `QRL (is this frequency in use?)` | Asked before calling on a frequency. |
| `;amqrm` | `QRM (interference from other stations)` | Man-made interference. |
| `;amqrn` | `QRN (static, natural noise)` | Natural interference. |
| `;amqro` | `QRO (high power)` | Increase power. |
| `;amqrp` | `QRP (low power, usually 5 watts or less)` | Reduce power; low-power operating. |
| `;amqrq` | `QRQ (send faster)` | Morse speed. |
| `;amqrs` | `QRS (send more slowly)` | Morse speed. |
| `;amqrt` | `QRT (stopping transmission, closing down)` | The code with its meaning. |
| `;amqru` | `QRU (I have nothing for you)` | The code with its meaning. |
| `;amqrv` | `QRV (I am ready)` | The code with its meaning. |
| `;amqrx` | `QRX (wait, stand by)` | The code with its meaning. |
| `;amqrz` | `QRZ (who is calling me?)` | The code with its meaning. |
| `;amqsb` | `QSB (fading signal)` | The code with its meaning. |
| `;amqsk` | `QSK (full break-in)` | CW: hearing between characters. |
| `;amqsl` | `QSL (I confirm receipt)` | Also the QSL card that confirms a contact. |
| `;amqso` | `QSO (a contact)` | A two-way conversation. |
| `;amqsp` | `QSP (relay a message)` | The code with its meaning. |
| `;amqst` | `QST (a general call to all amateurs)` | The code with its meaning. |
| `;amqsy` | `QSY (change frequency)` | The code with its meaning. |
| `;amqth` | `QTH (location)` | The code with its meaning. |

#### Ham radio: Prosigns

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;ampsar` | `AR (end of message)` | Sent as one character: didahdidahdit. |
| `;ampssk` | `SK (end of contact)` | The code with its meaning. |
| `;ampskn` | `KN (go ahead, named station only)` | The code with its meaning. |
| `;ampsbk` | `BK (break)` | The code with its meaning. |
| `;ampsbt` | `BT (pause, new paragraph)` | Often written as =. |
| `;ampscl` | `CL (closing station, going off the air)` | The code with its meaning. |

#### Ham radio: Abbreviations

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;am73` | `73 (best regards)` | The code with its meaning. |
| `;am88` | `88 (love and kisses)` | The code with its meaning. |
| `;amcq` | `CQ (calling any station)` | The code with its meaning. |
| `;amde` | `DE (from; this is)` | The code with its meaning. |
| `;amdx` | `DX (a distant station)` | The code with its meaning. |
| `;amom` | `OM (old man: any male operator)` | The code with its meaning. |
| `;amyl` | `YL (young lady: any female operator)` | The code with its meaning. |
| `;amxyl` | `XYL (wife)` | The code with its meaning. |
| `;amrst` | `RST (readability, strength, tone)` | Signal report, such as 599. |
| `;amswr` | `SWR (standing wave ratio)` | The code with its meaning. |
| `;amptt` | `PTT (push to talk)` | The code with its meaning. |
| `;amht` | `HT (handheld transceiver)` | The code with its meaning. |
| `;amssb` | `SSB (single sideband)` | The code with its meaning. |
| `;amcw` | `CW (continuous wave: Morse code)` | The code with its meaning. |
| `;amft8` | `FT8 (a weak-signal digital mode)` | The code with its meaning. |
| `;amaprs` | `APRS (Automatic Packet Reporting System)` | The code with its meaning. |
| `;amares` | `ARES (Amateur Radio Emergency Service)` | The code with its meaning. |
| `;amraces` | `RACES (Radio Amateur Civil Emergency Service)` | The code with its meaning. |
| `;amarrl` | `ARRL (the national association for amateur radio in the US)` | The code with its meaning. |
| `;amelmer` | `Elmer (a mentor to new hams)` | The code with its meaning. |

#### Ham radio: Templates

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;amcalling` | `CQ CQ CQ de ${field:Your call sign; remember} ${field:Your call sign; remember} ${field:Your call sign; remember} K` | A CQ call: your call sign asked once, sent three times. |
| `;amid` | `This is ${field:Your call sign; remember}.` | Station identification. |
| `;amnet` | `This is ${field:Your call sign; remember}, ${field:Your name; remember}, in ${field:Your location; remember}, checking in with ${choice:Traffic\|no traffic\|traffic}.` | Net check-in. |
| `;amlog` | `${date:yyyy-MM-dd} ${field:Time in UTC, such as 1432}Z, ${field:Station worked}, ${field:Frequency in MHz} MHz, ${choice:Mode\|SSB\|CW\|FM\|FT8\|AM\|RTTY}, sent ${field:Report sent=59}, received ${field:Report received=59}.` | A log line. |

### 35. Weather terms

US National Weather Service alert names, weather terms and agencies spelled out, and report templates.

**For:** Weather writers and hobbyists, storm spotters, emergency communicators, teachers and listeners.

**Abbreviations:** `;wx` and a short word: `;wxtorwarn`, `;wxdewpoint`.

Alert names are the US National Weather Service's current product names, including the renamed heat and cold products.

#### Weather terms: National Weather Service alerts

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;wxtorwatch` | `Tornado Watch` | Conditions favor tornadoes. |
| `;wxtorwarn` | `Tornado Warning` | A tornado is happening or imminent. |
| `;wxsvrwatch` | `Severe Thunderstorm Watch` | The term. |
| `;wxsvrwarn` | `Severe Thunderstorm Warning` | The term. |
| `;wxffwarn` | `Flash Flood Warning` | The term. |
| `;wxfloodwatch` | `Flood Watch` | The term. |
| `;wxwswatch` | `Winter Storm Watch` | The term. |
| `;wxwswarn` | `Winter Storm Warning` | The term. |
| `;wxwwadv` | `Winter Weather Advisory` | The term. |
| `;wxblizzard` | `Blizzard Warning` | The term. |
| `;wxicestorm` | `Ice Storm Warning` | The term. |
| `;wxheatadv` | `Heat Advisory` | The term. |
| `;wxheatwarn` | `Extreme Heat Warning` | Called Excessive Heat Warning until 2025. |
| `;wxcoldwarn` | `Extreme Cold Warning` | Replaced the Wind Chill Warning in 2024. |
| `;wxcoldadv` | `Cold Weather Advisory` | Replaced the Wind Chill Advisory in 2024. |
| `;wxhurrwatch` | `Hurricane Watch` | The term. |
| `;wxhurrwarn` | `Hurricane Warning` | The term. |
| `;wxtswarn` | `Tropical Storm Warning` | The term. |
| `;wxredflag` | `Red Flag Warning` | Fire weather. |
| `;wxwindadv` | `Wind Advisory` | The term. |
| `;wxhighwind` | `High Wind Warning` | The term. |
| `;wxfogadv` | `Dense Fog Advisory` | The term. |
| `;wxsps` | `Special Weather Statement` | The term. |
| `;wxaqa` | `Air Quality Alert` | The term. |
| `;wxwatchwarn` | `A watch means conditions are right for ${field:Hazard} to develop. A warning means it is happening or about to happen.` | Watch and warning explained. |

#### Weather terms: Weather terms

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;wxdewpoint` | `dew point` | The term. |
| `;wxhumidity` | `relative humidity` | The term. |
| `;wxpressure` | `barometric pressure` | The term. |
| `;wxheatindex` | `heat index` | How hot it feels with humidity. |
| `;wxwindchill` | `wind chill` | How cold it feels with wind. |
| `;wxgusts` | `with gusts up to ${field:Speed} mph` | Wind gusts. |
| `;wxchance` | `${field:Percent} percent chance of ${choice:Kind\|rain\|showers\|thunderstorms\|snow}` | Chance of precipitation. |
| `;wxprecip` | `precipitation` | The term. |
| `;wxvisibility` | `visibility` | The term. |
| `;wxinhg` | `inches of mercury (inHg)` | US pressure unit. |
| `;wxhpa` | `hectopascals (hPa)` | Same value as millibars. |
| `;wxriver` | `atmospheric river` | The term. |
| `;wxderecho` | `derecho` | A long-lived, widespread windstorm. |
| `;wxmicroburst` | `microburst` | The term. |
| `;wxgraupel` | `graupel` | Soft hail. |
| `;wxnoreaster` | `nor'easter` | The term. |
| `;wxpolarvortex` | `polar vortex` | The term. |
| `;wxelnino` | `El Niño` | The term. |
| `;wxlanina` | `La Niña` | The term. |
| `;wxsaffir` | `Saffir-Simpson Hurricane Wind Scale` | Categories 1 to 5. |
| `;wxef` | `Enhanced Fujita (EF) Scale` | Tornado ratings EF0 to EF5. |

#### Weather terms: Agencies and systems

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;wxnws` | `National Weather Service (NWS)` | The term. |
| `;wxnoaa` | `National Oceanic and Atmospheric Administration (NOAA)` | The term. |
| `;wxspc` | `Storm Prediction Center (SPC)` | The term. |
| `;wxnhc` | `National Hurricane Center (NHC)` | The term. |
| `;wxnwr` | `NOAA Weather Radio All Hazards (NWR)` | The term. |
| `;wxsame` | `Specific Area Message Encoding (SAME)` | The codes weather radios use for areas. |
| `;wxwea` | `Wireless Emergency Alerts (WEA)` | Alerts sent to phones. |
| `;wxeas` | `Emergency Alert System (EAS)` | Alerts on broadcast radio and TV. |
| `;wxskywarn` | `SKYWARN storm spotter` | NWS volunteer spotter program. |
| `;wxmetar` | `Meteorological Aerodrome Report (METAR)` | Airport observation. |
| `;wxtaf` | `Terminal Aerodrome Forecast (TAF)` | Airport forecast. |
| `;wxmetoffice` | `Met Office` | The UK national weather service. |
| `;wxeccc` | `Environment and Climate Change Canada (ECCC)` | The term. |

#### Weather terms: Templates

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;wxreport` | `Weather for ${field:Place; remember} at ${time:12-hour} on ${date}: ${field:Conditions}, ${field:Temperature}°F, wind ${field:Wind}, humidity ${field:Humidity} percent.` | A current conditions line. |
| `;wxspotter` | `Spotter report: ${choice:Hazard\|hail\|tornado\|funnel cloud\|wind damage\|flooding\|heavy snow} at ${field:Location} at ${time:12-hour}. ${field:Details, such as hail size or wind speed}.` | A storm spotter report. |

### 36. Music terms

Italian tempo, dynamics and expression terms spelled correctly, score directions, and music symbols.

**For:** Musicians, music students and teachers, braille music readers, and anyone writing program notes.

**Abbreviations:** `;ms` and the term without spaces: `;msallegro`, `;msdacapo`. Symbols are `;ms` and the name: `;msflat`.

The symbols (♭, ♯ and the rest) expand the moment the last letter is typed and work inside a word, so `B;msflat` gives B♭. Some screen readers say nothing for the musical symbols outside the basic set; the note gives each one's name.

#### Music terms: Tempo

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;mslargo` | `largo` | Very slow and broad. |
| `;mslento` | `lento` | Slow. |
| `;msadagio` | `adagio` | Slow, at ease. |
| `;msandante` | `andante` | At a walking pace. |
| `;msmoderato` | `moderato` | Moderate. |
| `;msallegretto` | `allegretto` | Moderately fast. |
| `;msallegro` | `allegro` | Fast, lively. |
| `;msvivace` | `vivace` | Lively. |
| `;mspresto` | `presto` | Very fast. |
| `;msprestissimo` | `prestissimo` | As fast as possible. |
| `;msaccelerando` | `accelerando` | Getting faster (accel.). |
| `;msritardando` | `ritardando` | Slowing down (rit.). |
| `;msrallentando` | `rallentando` | Slowing down (rall.). |
| `;msatempo` | `a tempo` | Back to the original speed. |
| `;msrubato` | `rubato` | Flexible tempo. |
| `;msfermata` | `fermata` | Hold the note. |

#### Music terms: Dynamics

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;mspianissimo` | `pianissimo` | Very soft (pp). |
| `;mspiano` | `piano` | Soft (p). |
| `;msmezzopiano` | `mezzo-piano` | Moderately soft (mp). |
| `;msmezzoforte` | `mezzo-forte` | Moderately loud (mf). |
| `;msforte` | `forte` | Loud (f). |
| `;msfortissimo` | `fortissimo` | Very loud (ff). |
| `;mssforzando` | `sforzando` | A sudden strong accent (sfz). |
| `;mscrescendo` | `crescendo` | Getting louder (cresc.). |
| `;msdecrescendo` | `decrescendo` | Getting softer (decresc.). |
| `;msdiminuendo` | `diminuendo` | Getting softer (dim.). |

#### Music terms: Articulation and expression

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;msstaccato` | `staccato` | Short and detached. |
| `;mslegato` | `legato` | Smoothly connected. |
| `;mstenuto` | `tenuto` | Held for full value. |
| `;msmarcato` | `marcato` | Marked, accented. |
| `;mspizzicato` | `pizzicato` | Plucked (pizz.). |
| `;msarco` | `arco` | With the bow. |
| `;msglissando` | `glissando` | Sliding between pitches. |
| `;mstremolo` | `tremolo` | Rapidly repeated. |
| `;mssordino` | `con sordino` | With a mute. |
| `;msdolce` | `dolce` | Sweetly. |
| `;mscantabile` | `cantabile` | In a singing style. |
| `;msconbrio` | `con brio` | With vigor. |
| `;msespressivo` | `espressivo` | Expressively. |
| `;mssottovoce` | `sotto voce` | In an undertone. |
| `;mstutti` | `tutti` | Everyone plays. |

#### Music terms: Score directions

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;msdacapo` | `da capo` | From the beginning (D.C.). |
| `;msdalsegno` | `dal segno` | From the sign (D.S.). |
| `;msdcalfine` | `D.C. al Fine` | From the beginning to Fine. |
| `;msdsalcoda` | `D.S. al Coda` | From the sign to the coda. |
| `;mscoda` | `coda` | Closing section. |
| `;msfine` | `Fine` | The end. |

#### Music terms: Symbols

| Abbreviation | Types | Note |
| --- | --- | --- |
| `;msflat` | `♭` | Flat. (U+266D music flat sign; expands at once, inside a word) |
| `;mssharp` | `♯` | Sharp. (U+266F music sharp sign; expands at once, inside a word) |
| `;msnatural` | `♮` | Natural. (U+266E music natural sign; expands at once, inside a word) |
| `;msquarter` | `♩` | Quarter note (UK: crotchet). (U+2669 quarter note; expands at once, inside a word) |
| `;mseighth` | `♪` | Eighth note (UK: quaver). (U+266A eighth note; expands at once, inside a word) |
| `;msbeamed` | `♫` | Beamed eighth notes. (U+266B beamed eighth notes; expands at once, inside a word) |
| `;msgclef` | `𝄞` | Treble clef (G clef). (U+1D11E musical symbol g clef; expands at once, inside a word) |
| `;msfclef` | `𝄢` | Bass clef (F clef). (U+1D122 musical symbol f clef; expands at once, inside a word) |
| `;mssignsegno` | `𝄋` | Segno sign. (U+1D10B musical symbol segno; expands at once, inside a word) |
| `;mssigncoda` | `𝄌` | Coda sign. (U+1D10C musical symbol coda; expands at once, inside a word) |
| `;mssignfermata` | `𝄐` | Fermata sign. (U+1D110 musical symbol fermata; expands at once, inside a word) |
