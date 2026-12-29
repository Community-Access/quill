from emoji2 import EMOJI2 as _EMOJI2
from framework import Pack

from quill.core.emoji_data import entry_by_char as _entry

SYMBOL_CONVENTION = (
    "a semicolon and the character's HTML entity name where it has a well-known one "
    "(`;mdash`, `;eacute`), otherwise its plain name"
)

typography = Pack(
    key="typography",
    name="Typography and punctuation",
    description="Dashes, curly quotes, ellipsis, spaces that do not break, and the marks a keyboard lacks.",
    who="Anyone who writes for print or the web, editors, and people writing in other languages.",
    convention=SYMBOL_CONVENTION + ".",
    immediate=True,
    anywhere=True,
    intro=(
        "Every entry expands as soon as its last letter is typed, and works in the middle of a "
        'word, so `word;mdashword` gives "word—word" with no spaces. The non-breaking spaces '
        "are invisible: a screen reader usually says nothing for them, and the note gives the "
        "character so it can be checked."
    ),
    groups=[
        (
            "Dashes and hyphens",
            [
                (
                    ";mdash",
                    "—",
                    "Em dash: a break in a sentence. Book style closes it up; news style and UK style space it, or use a spaced en dash.",
                ),
                (";ndash", "–", "En dash: ranges such as 9–5 or pages 10–12."),
                (";minus", "−", "Minus sign, for numbers: −5 °C."),
                (
                    ";nbhyphen",
                    "‑",
                    "Non-breaking hyphen: keeps a phone number or name on one line.",
                ),
                (";hellip", "…", "Ellipsis, as one character."),
            ],
        ),
        (
            "Quotation marks",
            [
                (";ldquo", "“", "Opening double quotation mark."),
                (";rdquo", "”", "Closing double quotation mark."),
                (";lsquo", "‘", "Opening single quotation mark."),
                (";rsquo", "’", "Closing single quotation mark, and the curly apostrophe."),
                (";laquo", "«", "Opening guillemet, used in French, Spanish, Italian and others."),
                (";raquo", "»", "Closing guillemet."),
                (";bdquo", "„", "Low opening double quotation mark, used in German: „so“."),
                (";sbquo", "‚", "Low opening single quotation mark, used in German."),
            ],
        ),
        (
            "Spaces",
            [
                (";nbsp", " ", "Non-breaking space: keeps 10 kg or Mr. Smith together on a line."),
                (";nnbsp", " ", "Narrow non-breaking space: French uses it before ; ! and ?."),
                (
                    ";thinsp",
                    " ",
                    "Thin space: between a number and its unit in careful typesetting.",
                ),
            ],
        ),
        (
            "Marks and signs",
            [
                (";bull", "•", "Bullet."),
                (";middot", "·", "Middle dot, a separator: Home · About · Contact."),
                (";copy", "©", "Copyright sign."),
                (";reg", "®", "Registered trademark sign."),
                (";trade", "™", "Trademark sign."),
                (";sect", "§", "Section sign, for laws and regulations: § 504."),
                (";pilcrow", "¶", "Pilcrow, the paragraph sign."),
                (";dagger", "†", "Dagger, for a second footnote."),
                (";ddagger", "‡", "Double dagger, for a third footnote."),
                (";brvbar", "¦", "Broken bar."),
                (";caret", "‸", "Caret insertion point, used in proofreading."),
                (";interrobang", "‽", "Interrobang: a question and an exclamation at once."),
            ],
        ),
    ],
    notes=(
        "- `;caret` gives U+2038 (caret insertion point), not the ASCII ^, which is already on the keyboard.\n"
        "- The degree sign is in the Units pack (`;degree`), because `;deg` would be the start of `;degc` and `;degf`."
    ),
)

accents = Pack(
    key="accented-letters",
    name="Accented letters",
    description="Letters with accents for Spanish, French, German, Portuguese, Italian and the Nordic languages, typed in the middle of a word.",
    who="Anyone who writes names or words from other languages on a US keyboard.",
    convention=SYMBOL_CONVENTION
    + ". Type the capital by starting with a capital: `;Eacute` gives É.",
    immediate=True,
    anywhere=True,
    intro=(
        'Type the letter where it goes in the word: `caf;eacute` gives "café". Case follows your '
        "typing, so `;Ntilde` gives Ñ and `;AELIG` gives Æ. The one exception is `;szlig`: its "
        'capital form is typed as "Ss" (see the note below).'
    ),
    groups=[
        (
            "Acute accent",
            [
                (";aacute", "á", "a acute: Spanish, Portuguese."),
                (";eacute", "é", "e acute: French, Spanish, Portuguese, Italian."),
                (";iacute", "í", "i acute: Spanish, Portuguese."),
                (";oacute", "ó", "o acute: Spanish, Portuguese, Polish."),
                (";uacute", "ú", "u acute: Spanish, Portuguese."),
                (";yacute", "ý", "y acute: Icelandic, Czech."),
            ],
        ),
        (
            "Grave accent",
            [
                (";agrave", "à", "a grave: French, Italian, Portuguese (à = a + a)."),
                (";egrave", "è", "e grave: French, Italian."),
                (";igrave", "ì", "i grave: Italian."),
                (";ograve", "ò", "o grave: Italian."),
                (";ugrave", "ù", "u grave: French (où), Italian."),
            ],
        ),
        (
            "Circumflex",
            [
                (";acirc", "â", "a circumflex: French, Portuguese."),
                (";ecirc", "ê", "e circumflex: French, Portuguese."),
                (";icirc", "î", "i circumflex: French."),
                (";ocirc", "ô", "o circumflex: French, Portuguese."),
                (";ucirc", "û", "u circumflex: French."),
            ],
        ),
        (
            "Diaeresis and umlaut",
            [
                (";auml", "ä", "a umlaut: German, Swedish, Finnish."),
                (";euml", "ë", "e diaeresis: French (Noël), Dutch."),
                (";iuml", "ï", "i diaeresis: French (naïf), Dutch."),
                (";ouml", "ö", "o umlaut: German, Swedish, Finnish, Turkish."),
                (";uuml", "ü", "u umlaut: German, Spanish (pingüino), Turkish."),
                (";yuml", "ÿ", "y diaeresis: rare French names."),
            ],
        ),
        (
            "Tilde, cedilla and others",
            [
                (";ntilde", "ñ", "n tilde: Spanish."),
                (";atilde", "ã", "a tilde: Portuguese (não)."),
                (";otilde", "õ", "o tilde: Portuguese (põe)."),
                (";ccedil", "ç", "c cedilla: French, Portuguese, Turkish."),
                (";szlig", "ß", "Sharp s (Eszett): German. Swiss German writes ss instead."),
                (";aring", "å", "a ring: Danish, Norwegian, Swedish."),
                (";oslash", "ø", "o slash: Danish, Norwegian."),
                (";aelig", "æ", "ae ligature: Danish, Norwegian, Icelandic."),
                (";oelig", "œ", "oe ligature: French (cœur, sœur)."),
            ],
        ),
        (
            "Spanish and Portuguese punctuation",
            [
                (";iexcl", "¡", "Inverted exclamation mark, to open a Spanish exclamation."),
                (";iquest", "¿", "Inverted question mark, to open a Spanish question."),
                (";ordf", "ª", "Feminine ordinal indicator: 1.ª (primera)."),
                (";ordm", "º", "Masculine ordinal indicator: 1.º (primero). Not the degree sign."),
            ],
        ),
    ],
    notes=(
        '- `;Szlig` (a capital S typed) gives "Ss", because the case rule capitalises ß that way. '
        "German capital sharp s is ẞ (U+1E9E) and is rarely used; it is left out.\n"
        "- The guillemets « » are in the Typography pack, not here, so they are not listed twice."
    ),
)

math = Pack(
    key="math-symbols",
    name="Math and logic symbols",
    description="Operators, comparisons, sets, logic, fractions, superscripts and subscripts.",
    who="Students, teachers, scientists, and anyone writing math in plain text.",
    convention=(
        "a semicolon and the symbol's HTML entity name or, where that name is too short to be "
        "safe, its LaTeX name (`;neq`, `;leq`, `;sqrt`). Superscripts are `;sup` and the digit, "
        "subscripts `;sub` and the digit."
    ),
    immediate=True,
    anywhere=True,
    intro=(
        "Superscripts and subscripts work in the middle of a word: `x;sup2` gives x², and "
        "`H;sub2O` gives H₂O. Screen readers say some of these characters only at higher "
        "punctuation levels; the note gives each one's Unicode name."
    ),
    groups=[
        (
            "Arithmetic and comparison",
            [
                (";plusmn", "±", "Plus or minus."),
                (";mp", "∓", "Minus or plus."),
                (";times", "×", "Multiplication sign."),
                (";divide", "÷", "Division sign."),
                (";cdot", "⋅", "Dot operator, for multiplication: a ⋅ b."),
                (";neq", "≠", "Not equal to."),
                (";leq", "≤", "Less than or equal to."),
                (";geq", "≥", "Greater than or equal to."),
                (";asymp", "≈", "Almost equal to."),
                (";equiv", "≡", "Identical to; congruent in modular arithmetic."),
                (";cong", "≅", "Approximately equal to; congruent, in geometry."),
                (";propto", "∝", "Proportional to."),
                (";infin", "∞", "Infinity."),
                (";sqrt", "√", "Square root."),
                (";cbrt", "∛", "Cube root."),
                (";permil", "‰", "Per mille: parts per thousand."),
                (";prime", "′", "Prime: feet, minutes of arc, or f′(x)."),
                (";dprime", "″", "Double prime: inches, seconds of arc, or f″(x)."),
            ],
        ),
        (
            "Calculus and geometry",
            [
                (";sum", "∑", "Summation (n-ary summation)."),
                (";prod", "∏", "Product (n-ary product)."),
                (";integral", "∫", "Integral."),
                (";partial", "∂", "Partial derivative."),
                (";nabla", "∇", "Nabla (del)."),
                (";angle", "∠", "Angle."),
                (";perp", "⊥", "Perpendicular to."),
                (";parallel", "∥", "Parallel to."),
            ],
        ),
        (
            "Sets and logic",
            [
                (";isin", "∈", "Is an element of."),
                (";notin", "∉", "Is not an element of."),
                (";subset", "⊂", "Is a subset of."),
                (";sube", "⊆", "Is a subset of or equal to."),
                (";union", "∪", "Union."),
                (";intersect", "∩", "Intersection."),
                (";emptyset", "∅", "Empty set."),
                (";forall", "∀", "For all."),
                (";exists", "∃", "There exists."),
                (";land", "∧", "Logical and."),
                (";lor", "∨", "Logical or."),
                (";lnot", "¬", "Logical not."),
                (";implies", "⇒", "Implies."),
                (";iff", "⇔", "If and only if."),
                (";therefore", "∴", "Therefore."),
                (";because", "∵", "Because."),
            ],
        ),
        (
            "Fractions",
            [
                (";frac12", "½", "One half."),
                (";frac13", "⅓", "One third."),
                (";frac23", "⅔", "Two thirds."),
                (";frac14", "¼", "One quarter."),
                (";frac34", "¾", "Three quarters."),
                (";frac15", "⅕", "One fifth."),
                (";frac16", "⅙", "One sixth."),
                (";frac18", "⅛", "One eighth."),
                (";frac38", "⅜", "Three eighths."),
                (";frac58", "⅝", "Five eighths."),
                (";frac78", "⅞", "Seven eighths."),
            ],
        ),
        (
            "Superscripts",
            [
                (f";sup{d}", c, f"Superscript {d}.")
                for d, c in zip("0123456789", "⁰¹²³⁴⁵⁶⁷⁸⁹", strict=True)
            ]
            + [
                (";supplus", "⁺", "Superscript plus, for ions: Na⁺."),
                (";supminus", "⁻", "Superscript minus: Cl⁻, or 10⁻³."),
                (";supn", "ⁿ", "Superscript n: xⁿ."),
            ],
        ),
        (
            "Subscripts",
            [
                (f";sub{d}", c, f"Subscript {d}: H₂O, CO₂.")
                if d == "2"
                else (f";sub{d}", c, f"Subscript {d}.")
                for d, c in zip("0123456789", "₀₁₂₃₄₅₆₇₈₉", strict=True)
            ],
        ),
    ],
    notes=(
        '- `;cong` (≅) is labelled "approximately equal to" in Unicode but is mostly used for '
        "congruence; the note gives both.\n"
        "- Arrows such as → are in the Arrows and shapes pack; Greek letters have their own pack."
    ),
)

GREEK = [
    ("alpha", "α"),
    ("beta", "β"),
    ("gamma", "γ"),
    ("delta", "δ"),
    ("epsilon", "ε"),
    ("zeta", "ζ"),
    ("eta", "η"),
    ("theta", "θ"),
    ("iota", "ι"),
    ("kappa", "κ"),
    ("lambda", "λ"),
    ("mu", "μ"),
    ("nu", "ν"),
    ("xi", "ξ"),
    ("omicron", "ο"),
    ("pi", "π"),
    ("rho", "ρ"),
    ("sigma", "σ"),
    ("tau", "τ"),
    ("upsilon", "υ"),
    ("phi", "φ"),
    ("chi", "χ"),
    ("psi", "ψ"),
    ("omega", "ω"),
]
GREEK_USE = {
    "alpha": "significance level, angles",
    "beta": "beta particles, coefficients",
    "gamma": "gamma rays",
    "delta": "change in (Δ capital)",
    "epsilon": "a small quantity",
    "lambda": "wavelength",
    "mu": "mean; the micro prefix is in the Units pack",
    "pi": "3.14159…",
    "rho": "density",
    "sigma": "standard deviation (Σ capital: sum)",
    "theta": "angles",
    "omega": "angular frequency (Ω capital: ohms)",
    "phi": "golden ratio, angles",
    "tau": "time constant",
    "chi": "chi-squared test",
    "psi": "wave function",
}
GREEK_TRIG = {"mu": "greekmu", "pi": "greekpi"}
greek = Pack(
    key="greek-letters",
    name="Greek letters",
    description="The 24 letters of the Greek alphabet, small and capital, for math, science and fraternity names.",
    who="Students, teachers, scientists and engineers.",
    convention="a semicolon and the letter's name in English. Start with a capital for the capital letter: `;Delta` gives Δ.",
    immediate=True,
    anywhere=True,
    groups=[
        (
            "",
            [
                (
                    f";{GREEK_TRIG.get(n, n)}",
                    c,
                    f"Greek small {n}" + (f": {GREEK_USE[n]}." if n in GREEK_USE else "."),
                )
                for n, c in GREEK
            ],
        )
    ],
    notes=(
        "- Mu and pi are `;greekmu` and `;greekpi`, because `;mu` and `;pi` would be the start of `;music` and `;pics` in the built-in Folders library.\n"
        "- Final sigma (ς) is left out, because `;sigmaf` would start with `;sigma`.\n"
        "- `;Greekmu`, `;Omicron` and some other capitals look exactly like Latin letters; that is "
        "correct Greek, but a screen reader may read them as plain M or O."
    ),
)

arrows = Pack(
    key="arrows-and-shapes",
    name="Arrows, checks and shapes",
    description="Arrows, check marks, ballot boxes, bullets, stars and card suits.",
    who="Anyone making lists, instructions, status reports or plain-text layouts.",
    convention="a semicolon and the HTML entity name for arrows (`;rarr`), otherwise the character's Unicode name in short (`;checkmark`, `;ballotx`).",
    immediate=True,
    anywhere=True,
    intro=(
        "These are text symbols, not emoji: they take the colour of the text around them. The "
        "Emoji pack has the coloured versions, such as a green check mark button."
    ),
    groups=[
        (
            "Arrows",
            [
                (";rarr", "→", 'Right arrow: "Settings → Accessibility".'),
                (";larr", "←", "Left arrow."),
                (";uarr", "↑", "Up arrow."),
                (";darr", "↓", "Down arrow."),
                (";harr", "↔", "Left right arrow."),
                (";varr", "↕", "Up down arrow."),
                (";nearr", "↗", "North-east arrow."),
                (";nwarr", "↖", "North-west arrow."),
                (";searr", "↘", "South-east arrow."),
                (";swarr", "↙", "South-west arrow."),
                (";crarr", "↵", "Return arrow, for the Enter key."),
            ],
        ),
        (
            "Checks and boxes",
            [
                (";checkmark", "✓", "Check mark."),
                (";ballotx", "✗", "Ballot X."),
                (";boxempty", "☐", "Ballot box: an empty check box."),
                (";boxcheck", "☑", "Ballot box with check."),
                (";boxx", "☒", "Ballot box with X."),
            ],
        ),
        (
            "Bullets and shapes",
            [
                (";whitebullet", "◦", "White bullet, for a second-level list."),
                (";squarebullet", "▪", "Small black square, a bullet."),
                (";blacksquare", "■", "Black square."),
                (";whitesquare", "□", "White square."),
                (";blackcircle", "●", "Black circle."),
                (";whitecircle", "○", "White circle."),
                (";rtriangle", "▶", "Black right-pointing triangle: a play button or a pointer."),
                (";ltriangle", "◀", "Black left-pointing triangle."),
                (";utriangle", "▲", "Black up-pointing triangle."),
                (";dtriangle", "▼", "Black down-pointing triangle."),
                (";loz", "◊", "Lozenge."),
                (";blackstar", "★", "Black star: a filled rating star."),
                (";whitestar", "☆", "White star: an empty rating star."),
            ],
        ),
        (
            "Card suits and others",
            [
                (";suitspade", "♠", "Black spade suit."),
                (";suitheart", "♥", "Black heart suit."),
                (";suitdiamond", "♦", "Black diamond suit."),
                (";suitclub", "♣", "Black club suit."),
                (";female", "♀", "Female sign."),
                (";male", "♂", "Male sign."),
                (";telephone", "☎", "Black telephone, before a phone number."),
                (";envelope", "✉", "Envelope, before an email address."),
                (";scissors", "✂", "Black scissors: cut here."),
            ],
        ),
    ],
    notes=(
        "- On some systems ♥, ☎, ✉ and ✂ may be drawn as colour emoji even without the emoji "
        "variation selector. They are the text forms here.\n"
        '- "Implies" ⇒ and "if and only if" ⇔ are in the Math pack.'
    ),
)

currency = Pack(
    key="currency-symbols",
    name="Currency symbols",
    description="Currency signs the keyboard lacks, by their three-letter ISO code: ;eur gives €.",
    who="Anyone writing prices, invoices or travel notes, and business writers.",
    convention="a semicolon and the currency's ISO 4217 code, in small letters (`;eur`, `;gbp`, `;inr`).",
    immediate=True,
    anywhere=True,
    intro=(
        "Works straight after a number: `20;eur` gives 20€. Whether the sign goes before or "
        "after the amount, and with or without a space, depends on the language: 20 € in "
        "French and German, €20 in Irish English."
    ),
    groups=[
        (
            "",
            [
                (";eur", "€", "Euro."),
                (";gbp", "£", "Pound sterling, United Kingdom."),
                (";jpy", "¥", "Japanese yen. The same sign is used for the Chinese yuan (CNY)."),
                (";inr", "₹", "Indian rupee."),
                (";krw", "₩", "South Korean won."),
                (";rub", "₽", "Russian ruble."),
                (";try", "₺", "Turkish lira."),
                (";ils", "₪", "Israeli new shekel."),
                (";ngn", "₦", "Nigerian naira."),
                (";php", "₱", "Philippine peso."),
                (";thb", "฿", "Thai baht."),
                (";vnd", "₫", "Vietnamese dong."),
                (";uah", "₴", "Ukrainian hryvnia."),
                (";crc", "₡", "Costa Rican colón."),
                (";pyg", "₲", "Paraguayan guaraní."),
                (";ghs", "₵", "Ghanaian cedi."),
                (";kzt", "₸", "Kazakhstani tenge."),
                (";mnt", "₮", "Mongolian tögrög."),
                (";azn", "₼", "Azerbaijani manat."),
                (";gel", "₾", "Georgian lari."),
                (";bdt", "৳", "Bangladeshi taka."),
                (";btc", "₿", "Bitcoin (not an ISO code; the sign was added to Unicode in 2017)."),
                (";cent", "¢", "Cent sign."),
                (";curren", "¤", "Generic currency sign."),
            ],
        ),
    ],
    notes=(
        "- Currencies written with letters (Swiss franc CHF, Swedish krona kr, South African rand R) "
        "are left out, because their signs are already on the keyboard. The same goes for $.\n"
        "- `;try` and `;php` are also English words and a language name; they are safe only because "
        "of the semicolon."
    ),
)

units = Pack(
    key="units",
    name="Units and measurements",
    description="Degrees, squares and cubes, micro units, ohms and other units with characters the keyboard lacks.",
    who="Students, scientists, engineers, weather writers, cooks and anyone writing measurements.",
    convention="a semicolon and the unit written in plain letters, with 2 or 3 for squared or cubed (`;m2` gives m², `;degc` gives °C).",
    immediate=True,
    anywhere=True,
    intro=(
        "Works straight after a number: `20;degc` gives 20°C. The SI style puts a space "
        "between the number and the unit (20 °C); US weather reports usually close it up "
        "(72°F). The micro sign used here (µ, U+00B5) is the one a screen reader says as "
        '"micro"; the Greek letter mu looks the same but is read as "mu".'
    ),
    groups=[
        (
            "Temperature and angles",
            [
                (";degree", "°", "Degree sign, on its own."),
                (";degc", "°C", "Degrees Celsius."),
                (";degf", "°F", "Degrees Fahrenheit."),
            ],
        ),
        (
            "Area and volume",
            [
                (";mm2", "mm²", "Square millimeters."),
                (";cm2", "cm²", "Square centimeters."),
                (";m2", "m²", "Square meters."),
                (";km2", "km²", "Square kilometers."),
                (";in2", "in²", "Square inches."),
                (";ft2", "ft²", "Square feet."),
                (";mi2", "mi²", "Square miles."),
                (";cm3", "cm³", "Cubic centimeters."),
                (";m3", "m³", "Cubic meters."),
                (";ft3", "ft³", "Cubic feet."),
            ],
        ),
        (
            "Small units",
            [
                (";microm", "µm", "Micrometers (microns)."),
                (
                    ";microg",
                    "µg",
                    'Micrograms. In medicine, write "mcg" or the word in full instead.',
                ),
                (";microl", "µL", "Microliters."),
                (";micros", "µs", "Microseconds."),
            ],
        ),
        (
            "Speed, density and acceleration",
            [
                (";ms2", "m/s²", "Meters per second squared."),
                (";kgm3", "kg/m³", "Kilograms per cubic meter."),
                (";gcm3", "g/cm³", "Grams per cubic centimeter."),
            ],
        ),
        (
            "Electricity",
            [
                (
                    ";ohm",
                    "Ω",
                    "Ohms (Greek capital omega, which Unicode recommends over the ohm sign).",
                ),
                (";kohm", "kΩ", "Kilohms."),
                (";megohm", "MΩ", "Megohms."),
            ],
        ),
        (
            "Other",
            [
                (";angstrom", "Å", "Ångström, 0.1 nanometer."),
                (";x10", "×10", "Times ten, for scientific notation: 3×10, then ;sup8."),
            ],
        ),
    ],
    notes=(
        "- Spellings are US (meters, liters). UK and SI documents write metres and litres; the "
        "symbols are the same.\n"
        "- Units already on the keyboard (kg, km/h, mph, psi, kWh, inHg, hPa) are left out on "
        "purpose: an abbreviation that types what you typed adds nothing.\n"
        "- The medical note on µg follows the US Institute for Safe Medication Practices list of "
        'error-prone abbreviations, which advises "mcg".'
    ),
)

EMOJI = [
    (
        "Faces",
        [
            (";smile", "🙂", "Slightly smiling face."),
            (";grin", "😀", "Grinning face."),
            (";blush", "😊", "Smiling face with smiling eyes."),
            (";joy", "😂", "Face with tears of joy."),
            (";rofl", "🤣", "Rolling on the floor laughing."),
            (";wink", "😉", "Winking face."),
            (";cool", "😎", "Smiling face with sunglasses."),
            (";thinking", "🤔", "Thinking face."),
            (";surprised", "😮", "Face with open mouth."),
            (";sad", "🙁", "Slightly frowning face."),
            (";cry", "😢", "Crying face."),
            (";sob", "😭", "Loudly crying face."),
            (";partyface", "🥳", "Partying face."),
        ],
    ),
    (
        "Hands and people",
        [
            (";thumbsup", "👍", "Thumbs up."),
            (";thumbsdown", "👎", "Thumbs down."),
            (";clap", "👏", "Clapping hands."),
            (";wave", "👋", "Waving hand."),
            (";pray", "🙏", "Folded hands: please, or thank you."),
            (";okhand", "👌", "OK hand."),
            (";raisedhands", "🙌", "Raising hands: celebration."),
            (";flexed", "💪", "Flexed biceps."),
            (";loveyou", "🤟", "Love-you gesture (I love you in American Sign Language)."),
            (";shrug", "🤷", "Person shrugging."),
            (";facepalm", "🤦", "Person facepalming."),
            (";eyes", "👀", "Eyes: I am looking at it."),
        ],
    ),
    (
        "Accessibility",
        [
            (";wheelchair", "♿", "Wheelchair symbol."),
            (";guidedog", "🦮", "Guide dog."),
            (";servicedog", "🐕‍🦺", "Service dog (made of three characters)."),
            (";whitecane", "🦯", "White cane (probing cane)."),
            (";personcane", "🧑‍🦯", "Person with white cane (made of three characters)."),
            (";hearingaid", "🦻", "Ear with hearing aid."),
            (";deafperson", "🧏", "Deaf person."),
            (";manualchair", "🦽", "Manual wheelchair."),
        ],
    ),
    (
        "Symbols and celebration",
        [
            (";heart", "❤️", "Red heart."),
            (";hundred", "💯", "Hundred points."),
            (";sparkles", "✨", "Sparkles."),
            (";fire", "🔥", "Fire."),
            (";tada", "🎉", "Party popper."),
            (";star", "⭐", "Star."),
            (";checkbutton", "✅", "Check mark button: done."),
            (";crossmark", "❌", "Cross mark: not done, or no."),
            (";warning", "⚠️", "Warning."),
            (";bulb", "💡", "Light bulb: an idea or a tip."),
            (";rocket", "🚀", "Rocket: launched."),
            (";cake", "🎂", "Birthday cake."),
            (";gift", "🎁", "Wrapped gift."),
            (";coffee", "☕", "Hot beverage."),
        ],
    ),
    (
        "Work and media",
        [
            (";memo", "📝", "Memo: notes."),
            (";calendar", "📅", "Calendar."),
            (";emailicon", "📧", "E-mail."),
            (";chainlink", "🔗", "Link."),
            (";lock", "🔒", "Locked."),
            (";microphone", "🎙️", "Studio microphone: podcasts."),
            (";headphone", "🎧", "Headphone."),
            (";radioset", "📻", "Radio."),
            (";notes", "🎶", "Musical notes."),
        ],
    ),
    (
        "Weather",
        [
            (";sunny", "☀️", "Sun."),
            (";cloudy", "☁️", "Cloud."),
            (";rainy", "🌧️", "Cloud with rain."),
            (";snowflake", "❄️", "Snowflake."),
            (";lightning", "⚡", "High voltage: lightning."),
            (";tornado", "🌪️", "Tornado."),
            (";rainbow", "🌈", "Rainbow."),
        ],
    ),
]
emoji = Pack(
    key="emoji",
    name="Emoji by name",
    description="Common emoji by their names: ;thumbsup, ;tada, ;guidedog, and accessibility emoji.",
    who="Anyone who writes messages, social posts or chat, and finds the emoji panel slow.",
    convention="a semicolon and the emoji's name in short, close to the name a screen reader says (`;thumbsup`, `;partyface`).",
    immediate=True,
    intro=(
        "Each entry expands as soon as its last letter is typed. Unlike the symbol packs these "
        "do not expand inside a word, since an emoji normally follows a space. For anything not "
        "here, Inkwell's Symbols and Emoji window (Ctrl+Shift+F2) searches every emoji by name. "
        "The names in the notes are the ones most screen readers say. Some programs do not take "
        "typed emoji; for those, set the group to arrive as a paste (user guide section 12)."
    ),
    groups=EMOJI,
    notes=(
        "- `;heart`, `;warning`, `;sunny`, `;cloudy`, `;rainy`, `;tornado` and `;microphone` "
        "include the emoji variation selector (U+FE0F) so they show in colour.\n"
        "- `;servicedog` and `;personcane` are joined sequences (zero width joiner); older "
        "systems show them as two separate emoji.\n"
        "- `;chainlink`, `;emailicon` and `;radioset` have longer names: `;link` is already in the "
        "built-in Markdown library, and plain `;email` and `;radio` are likely to be triggers "
        "people make for themselves."
    ),
)

PACKS = [typography, accents, math, greek, arrows, currency, units, emoji]


# --- The expanded emoji list (owner review, 2026-12-29) replaces the first one. ---

_HINTS = {
    "pray": "please, or thank you",
    "eyes": "I am looking at it",
    "loveyou": "I love you in American Sign Language",
    "checkbutton": "done",
    "crossmark": "not done, or no",
    "bulb": "an idea or a tip",
    "rocket": "launched",
    "microphone": "podcasts",
    "karaoke": "singing",
    "hugging": "often used as a hug",
    "piano": "piano",
    "hundred": "completely agree",
    "fire": "excellent",
    "tada": "congratulations",
    "sparkles": "new, or special",
}


def _note(trigger: str, chars: str) -> str:
    name = _entry(chars).name
    note = name[:1].upper() + name[1:]
    if trigger in _HINTS:
        note += f": {_HINTS[trigger]}"
    if "\u200d" in chars:
        note += " (several characters joined)"
    return note + "."


emoji.groups = [(g, [(f";{t}", e, _note(t, e)) for t, e in rows]) for g, rows in _EMOJI2]
emoji.description = "About 200 of the most used emoji by name, from faces and hands to hearts, weather, animals and food."
emoji.intro = (
    "Quick triggers for the emoji people use most, not a full list. Inkwell's Symbols and Emoji "
    "window already reaches every Unicode emoji by name: press Ctrl+Shift+F2 in Inkwell's window, "
    "or the Inkwell key and then E from any program, and type part of the name. This pack is for "
    "the ones you type often enough to want a trigger.\n\n"
    "The list starts from the Unicode Consortium's emoji frequency ranking (the most-used emoji "
    "across platforms), adds the everyday groups (weather, animals, food, work), and adds the "
    "accessibility emoji. Each note is the emoji's official Unicode name, which is what most screen "
    "readers say. Each entry expands as soon as its last letter is typed, but not in the middle of "
    "a word. Some programs do not take typed emoji; for those, set the group to arrive as a paste "
    "(user guide section 12)."
)
emoji.notes = (
    "- Emoji whose plain character is drawn as text by default (heart, sun, cloud, warning, airplane, "
    "pencil and others) include the emoji variation selector (U+FE0F) so they show in colour.\n"
    "- Joined emoji (technologist, teacher, student, service dog, person with white cane, rainbow flag) "
    "are several characters with zero width joiners; older systems show them as separate emoji.\n"
    "- Flags are limited to the United States, United Kingdom, Canada and Australia, plus the rainbow "
    "and chequered flags. Any other flag is in the Symbols and Emoji window.\n"
    "- Some triggers are longer than the obvious word to stay clear of others: `;keyemoji` (`;key` would "
    "be the start of other keys people make), `;cowface` (`;cow` is the start of `;cowboyhat`), "
    "`;honeybee` (`;bee` is the start of `;beer`), `;singlenote` (`;music...` belongs to the built-in "
    "Folders library), `;chainlink` (`;link` is in the built-in Markdown library), `;oceanwave` "
    "(`;wave` is the waving hand)."
)
