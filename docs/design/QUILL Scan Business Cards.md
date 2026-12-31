# Business cards to contacts in QUILL Scan

A plan for a future version of QUILL Scan, written on 2026-12-24. It comes after Scan 1.3.0 ships, so 1.3.0 is unchanged.

## What it does

You lay up to 10 business cards on the scanner glass and press one key. Scan finds each card, reads it, and fills in a contact for each one. You go through the cards one at a time, correct anything that's wrong, and save them as contact files that Outlook, iCloud, Google Contacts and Perspective Meetings can import. Cleaning the cards up with AI is an option, never a requirement.

## What Scan has today, and what's missing

What it already has:

- **Text recognition.** It reads the words on a page into the editor.
- **One card's edges** (`quill/io/scanning/card_outline.py`, `card_regions.py`). Page > Card sides uses this to find the four edges of one ID or payment card, so that a copy for sharing can have the back blacked out.
- **QR codes** (`quill/io/scanning/barcodes.py`). Scan recognizes a vCard or MECARD QR code and says "contact details". It doesn't read the fields out or save them.
- **AI on a page** (`quill/apps/scan_describe.py`). Describe this page sends a page to the AI chosen in Choose Your AI. It goes through a reviewed dialog that asks before anything is sent.

What's missing:

- Splitting one scan into several cards.
- Turning card text into contact fields.
- A review window for contacts.
- Saving contact files (.vcf).

## How it works for the listener

1. **Choose Page > Business cards to contacts.** Scan scans the glass, or uses the page you have selected. It says "Found 10 cards." If it finds fewer cards than you laid down, it says so and offers to scan again. Cards should not touch each other.
2. **Each card becomes its own picture**, cropped and turned the right way up. Scan works out each card's orientation separately and fixes it, since cards on the glass point every which way (see the next section). A two-sided card can be paired with its back, using the same pairing that Card sides already does.
3. **Scan reads each card.** In order:
   - A contact QR code, if the card has one. Its details win.
   - Otherwise, recognized text sorted into fields by rules. The rules work offline with no AI: email addresses, web addresses, phone and fax numbers with their labels ("Tel", "Mobile", "Fax"), and postal addresses and postcodes.
   - Optionally, AI cleanup (see the next section).
4. **The review window**, one card at a time: "Card 3 of 10: Jane Smith, Acme Corporation."
   - The fields are labelled boxes, in this Tab order:
     - First name and Last name
     - Job title and Company
     - Phones, each with its kind: work, mobile or fax
     - Emails, Website, Address and Note
   - Page Down and Page Up move between cards, and the screen reader says the card number and name.
   - **Read card text** (Alt+R) shows what was recognized on the card, in a read-only box you can arrow through. You can check a field against the card itself.
   - **Skip this card** leaves it out of the save. **Rescan this card** scans that card again.
   - F1 explains every field, as on every Scan window.
5. **Save** (Ctrl+S) asks for one of:
   - **One file for all the cards** (`contacts.vcf`), the easiest to import.
   - **One file per card**, named after each person.
   - **Send to Perspective Meetings**, later and only when it is installed, which opens its contact import.

   Scan says "Saved 9 contacts, 1 skipped." Nothing is written until you save.

The same review and save work for one card held up to the camera. Someone without a flatbed can use it too, card by card.

## Every card turned the right way up

Nobody lays 10 cards down neatly. Some will be sideways, some upside down, some at an angle, and a few cards are printed in portrait. Scan has to work out each card's orientation and fix it before reading it, or the reading is nonsense. Scan already has the two halves of this for whole pages: `smart_read.find_upright` tries the page in quarter turns and keeps the one that reads clearly, and `image_correction._deskew_angle` removes a slight tilt. Cards need both, and more.

1. **Straighten each card to its own edges.** A card may lie at any angle, not just a few degrees off. Scan finds each card's outline and squares it up along its edges, whatever the angle. The page's tilt doesn't matter, because every card is straightened by its own edges. A slight tilt that's left, at most a few degrees, is removed the way pages are deskewed now.
2. **Find which way is up, for every card.** Scan reads the card in all four quarter turns (0, 90, 180 and 270 degrees) and keeps the turn whose text reads most clearly and confidently. On a page, Scan only tries other turns when the first reading is poor. A card is small, so it always tries all four, because a sideways card can still yield a few confident-looking words.
   - **The text decides, not the shape.** A portrait card is taller than it is wide and is read upright as it is. A landscape card that was laid down sideways is turned. The card's proportions alone never decide.
   - **If no turn reads clearly**, for example a card that is all logo, the card's QR code decides if it has one. Otherwise Scan keeps the card as it lies and marks it "Orientation unsure" in the review.
   - **Mixed text** such as a small vertical line down one edge doesn't decide. The main block of text does.
3. **Say what was fixed, briefly.** Scan doesn't speak each turn as it goes. The summary says it once: "Found 10 cards. 3 were turned the right way up." In the review, each turned card says so as the first line of Read card text, using the existing wording: "This card was upside down, so Scan turned it." "Orientation unsure" is shown in the same place.
4. **You can turn a card yourself.** In the review, **Turn card right** (Ctrl+R) and **Turn card left** (Ctrl+Shift+R) turn the card you are on a quarter turn and read it again. The fields refresh and Scan says "Card turned and read again." The keys follow Scan's existing page-turning keys if those differ, so one habit works everywhere. Undo puts the card back.
5. **What everything else uses is the upright card.** The AI cleanup, the QR reader, the saved contact photo, if one is added later, and the picture shown to a sighted helper all use the upright, straightened card, never the raw crop.
6. **The back of a two-sided card** gets its own orientation. It's worked out separately, because a card turned over on the glass is often also turned end to end.

The tests use made-up scans of every card at 0, 90, 180 and 270 degrees and at 5, 30 and 45 degrees. They include portrait cards, a card with a vertical line of text, a logo-only card with a QR code, a logo-only card without one, and a full glass of 10 mixed cards. Every card must come out upright, or be marked unsure, and never be confidently wrong.

## AI cleanup, as an option

### When it runs

- Off by default. A **Clean up with AI** button (Alt+A) in the review window cleans the card you are on. **Clean up all cards** does the whole stack.
- A setting, **Clean up business cards with AI every time**, makes it automatic once you trust it.

### Which AI, and what is sent

- It uses the AI chosen in Choose Your AI, the same one Describe this page uses. It brings no new account and no new provider. If you chose a local model, the cards never leave the computer.
- **It asks first.** Contact details belong to other people. The first time, it says which AI the cards go to and what is sent, before sending anything. "Don't ask again" is offered, as in Describe this page.
- **The picture if it can, else the text.** If the chosen AI can read pictures, Scan sends the card's cropped image, which reads far better than recognized text. Otherwise it sends only the recognized text. Either way it sends one card at a time, and nothing else from your document.

### What it may change

- It sorts lines into the right fields: a title on the same line as the name, two columns, a logo read as words.
- It fixes misreadings: O for 0 and l for 1 in numbers, "@" read as "(a)", broken web addresses.
- It fixes capitals ("JANE SMITH" becomes "Jane Smith") and puts phone numbers in one consistent format.

### What it may not do

- **It invents nothing.** It never adds a field or value that is not on the card. An unsure field stays empty and is marked "AI unsure: check the card".
- It returns fields as structured data (JSON) that Scan checks before use. A reply that isn't valid is ignored, and the rules' version stays.

### Hearing what changed

- Each field the AI changed says so in its name: "Phone, work, changed by AI, was 555-O123."
- **Undo AI on this field** (Ctrl+Z in the field) puts the original back. **Undo AI on this card** restores the whole card.
- A QR code still wins. The AI never overrides details that came from a contact QR code.

### When it can't run

- If no AI is chosen, the AI is offline, or you're in Safe Mode, the button says why. The card keeps the rules' version, and nothing fails.

## Accessibility rules it must meet

- Every field has a visible label and its own F1 help. It passes the Scan help gate and the access-key gate, with no duplicate Alt keys.
- Scan speaks only what the screen reader doesn't already say: "Found 10 cards", the save result, and AI results as they arrive in the background. It never repeats a field name or the window title.
- Whatever is spoken is also brailled.
- There are no picture-only signals. The card picture beside the fields is for a sighted helper. It isn't a Tab stop, as with every Scan picture.
- Every new command has a key, and a menu entry that shows it.

## Privacy

- Card pictures and contacts stay in your Scan document until you save or close it. Nothing goes to a server Scan runs.
- The AI connection is the existing Choose Your AI connection, with its own consent. The network audit records the new use (business-card cleanup) with its reason.
- The user guide says plainly that a cloud AI sees the card. A local model is the private choice.

## How it is built

The pieces, each with tests:

1. **Find the cards** (`quill/io/scanning/card_split.py`, new). This finds several card outlines on one page, building on `card_outline.estimate_bounds`. It crops and straightens each card and returns them in reading order. The tests use made-up scans with 1, 4 and 10 cards, touching cards and a dark background.
1a. **Card orientation** (`quill/io/scanning/card_upright.py`, new). For each card it straightens the card to its own edges at any angle, deskews the slight tilt that's left, and tries all four quarter turns. It reuses the scoring in `smart_read`, with `find_upright`'s "only a sure reading wins" rule. A QR code is the fallback, and "Orientation unsure" is the answer when nothing is sure. It returns the turns applied, so the review can say what was fixed. The test matrix is in "Every card turned the right way up".
2. **Fields from text** (`quill/io/scanning/contact_fields.py`, new). Rules for email, web, phone with its label, postcode and address, and name and company guessing. No wx, so it can be strictly type-checked. The tests use a set of anonymized sample cards.
3. **Contact from QR** (`barcodes.py`). This reads the vCard or MECARD fields that are already detected.
4. **vCard writer** (`quill/io/vcard.py`, new). vCard 3.0, which every importer reads, with an option for 4.0. It handles accents and other non-English text, and folds long lines. The tests check that Outlook, iCloud and Google can each import the files, using saved sample files.
5. **AI cleanup** (`quill/core/ai/card_cleanup.py`, new). The prompt, the JSON shape it must return, and a check that rejects invented fields: any value not found in the card text, or in the picture's text if the AI read the picture, is flagged. It goes through the Choose Your AI layer, with Safe Mode respected.
6. **The review window** (`quill/apps/scan_cards.py`, new) and the menu entry. These need F1 help for every control and rows in the help, access-key and accessible-name inventories.
7. **Docs.** A Business cards section in the Scan user guide, a changelog entry, and the keyboard reference regenerated.

## Open questions for Jeff

1. **The menu name:** "Business cards to contacts", or "Read business cards"?
2. **Perspective Meetings:** send straight to its contacts (iCloud) in the first version, or only save .vcf files for now and add the direct send later?
3. **Notes on contacts:** add a note such as "Scanned 2026-12-24" to each contact, or leave the Note field empty?
4. **AI every time:** off by default, as above, or on by default once an AI has been chosen?
