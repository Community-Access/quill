# QUILL Scan 1.4.0 release notes

QUILL Scan 1.4.0 lets you check exactly the pages and photos you want, in any
combination. It can read a page a second time without touching the text you
have corrected. It also has a first, experimental way to turn business cards
into contact files. Everything here runs on your own computer.

These notes cover everything new since 1.3.3. There was no 1.3.4 release; what
was planned for it is here, in [Updates you can follow](#updates-you-can-follow).

## Choose exactly which pages and photos

Four commands used to ask you to pick from a plain list. They now open a list
of check boxes, with buttons that work on the whole list and a summary you can
read before anything starts.

- **Batch > Read selected pages**
- **File > Save all text**
- **File > Export > Export selected page images**
- **Scan > From your phone > Connected phone photos**

### Check pages in the list

1. Choose one of the page commands above. Focus is in the **Pages** list.
2. Move with Up and Down Arrow. Press **Space** to check or uncheck a page. The
   pages you check do not have to be next to each other.
3. Tab to **Checked items summary**. It starts with a count, such as "3 of 12
   checked.", then names each checked page in order.
4. Choose **Continue with checked pages**. Escape closes the list and changes
   nothing.

For reading, no page is checked to begin with. For the two exports, every page
is checked to begin with, so uncheck the ones you do not want.

### Check or clear the whole list

Three buttons after the list change the checks and nothing else:

- **Check all** (Alt+K)
- **Clear checks** (Alt+H)
- **Invert checks** (Alt+V), which checks what was unchecked and unchecks the
  rest

To leave out two pages of forty, choose Check all, then uncheck those two.

### Save the text of just some pages

Press Alt+F, then A, for **File > Save all text**. Check the pages, continue,
then choose a file name and type: text, Markdown, HTML, Word, EPUB or
braille-ready BRF.

The file holds your corrected text and any tables you reviewed, in the order the
pages have in the document. Plain text has no tables, only the page text. If a checked page has no text, Scan names it and asks whether to keep
its empty position. Scan asks before it replaces a file.

### Save the pictures of just some pages

Choose **File > Export > Export selected page images**. Check the pages,
continue, choose PNG or JPEG, then choose a folder. You get each page's current
picture, with your crops, turns and clean-up. To keep the picture exactly as
scanned, use **File > Export > Save original page image** for that page.

## Read a page again without losing your work

### Read selected pages again

**Batch > Read selected pages** used to skip pages that were already read. Now
it reads every page you check, including finished and corrected ones. It is
useful after you choose a different reading model, or clean up several
pictures.

1. Choose the model you want in **Read > Reading models and settings**.
2. Choose **Batch > Read selected pages** and check the pages.
3. Choose **Continue with checked pages**. Escape stops the batch; pages already
   finished are kept.
4. Select a page you read again and choose **Read > Use the second reading**.
   Scan shows the new reading and asks whether to use it. No keeps your text.

The new reading always waits for your answer. The first reading and your
corrections stay as they are until you say Yes.

### What has not changed

**Batch > Read all waiting pages** and background reading still read only pages
that are waiting. Neither goes back to a finished page on its own.

## Photos from a connected phone

**Scan > From your phone > Connected phone photos** copies pictures from a phone
plugged in to this computer. The photo list now has the same check boxes,
buttons and summary as the page lists.

### Your checks are kept when you list photos again

Choose **List photos** again after taking more pictures. Photos you had checked
stay checked when they are the same photo on the same phone. New ones arrive
unchecked. Photos that **Monitor new** finds also arrive unchecked.

### Nothing is copied until you ask

Choose **Import selected** to copy the checked photos to the folder you chose.
The limit is 20 photos and 200 MB at a time. The photos on the phone are never
changed or deleted, and the copies stay in your folder after the import.

Connected phone photos has been tried with simulated phones, not yet with real
ones. If yours does not work, use **Receive over Wi-Fi** in the same menu, and
please tell us.

## Business cards to contacts (experimental)

Put up to ten business cards on the scanner, or use a photo of them, and Scan
suggests a contact for each. You check every contact, then save them as vCard
files, which most contact programs can import. Nothing is sent to an AI, and
nothing is added to your address book for you.

This is an experiment. Scan can miss a card or misread a name or number, so
check every field against the card. It is off until you turn it on.

### Turn it on

1. Choose **Scan > Experimental Features** (Alt+S, then X).
2. Check **Enable Business Cards to Contacts (Experimental)** and choose OK.

You should hear "Experimental features saved." Clear the same box to turn it
off.

### Scan your cards

1. Lay the cards face down on the glass with clear space around each one. Cards
   that touch, or hang over the edge, may be missed. Scan needs the background
   to look different from the cards, so put a dark sheet of paper behind white
   ones.
2. Press **Ctrl+Alt+B**, or choose **Page > Business Cards to Contacts
   (Experimental)**.
3. In **Card source**, choose **Scan the flatbed now**, or **Selected page** for
   a photo or page already in Scan.
4. Leave **Expected card count** at **I am not sure**, or choose the number of
   cards, from 1 to 10. Choose OK.

Scan finds each card, turns it the right way up and reads it with your local
reading model. Then it says how many it found. If you chose a number and it found
more or fewer, it warns you. Escape stops it, and nothing is saved.

For a photo of one card that fills the picture, check **Use entire image as one
card**. Leave the count at **I am not sure**, or choose 1.

### Check each contact

The review window opens on the first card, in **First name**. Tab through the
fields: first and last name, job title, company, work and mobile phones, fax
numbers, emails, website, address and note. Change anything that is wrong. Put
each phone number or email address on its own line.

- **Page Down** and **Page Up** move to the next and previous card.
- **Alt+R** opens everything Scan read on the card, where each suggestion came
  from, and anything it was unsure of.
- **Ctrl+Shift+R** and **Ctrl+Shift+L** turn the card right or left and read it
  again. Scan asks first.
- **Undo last reading** (Alt+U) brings back the reading, and your changes, from
  before the last turn, rescan or added back.
- **Rescan this card** replaces this card's picture, from the scanner or a file.

When a card has a contact QR code, Scan uses the details in the code ahead of
the printed words. Check those too.

When the contact is right, check **I have verified these contact details**
(Alt+V). If you change a field afterwards, the check clears, so check it again.
To leave a card out, check **Skip this card** (Alt+S).

### Add the back of a card

Choose **Add back** (Alt+K) and scan the other side, or choose a picture of it.
Scan reads it and combines both sides into new suggestions, so review the
contact again. **Select other side** switches between front and back.

### Save the contacts

Press **Ctrl+S** in the review window and choose one of three:

- **One vCard file for all contacts**, in vCard 3.0
- **One vCard 3.0 file per contact**
- **One vCard 4.0 file for all contacts**

Every card must be either verified or skipped before Scan saves. You can save to
this computer or to a USB stick. Scan never
replaces a file that is already there; choose another name or folder. Then open
the file, or import it, in your own contact program. We have not tested every
contact program. If one will not take the file, try the other vCard version.

Closing the review discards contacts you have not saved. Scan asks first.

### Keep identity and payment cards out of it

Use this only for business cards. **Page > Card sides** is the place for a
licence or a bank card. A page you have marked as a card side cannot be used
here.

### Tell us how it went

Choose **Report a problem** (Alt+B) in the review window. Please describe what
happened without sending a card's picture or anyone's details. Scan adds
neither for you.

## Fixes

### Scan closes completely

If Scan was closed from the taskbar, by an update or by Windows while one of its
windows was waiting for an answer, it could keep running with no window. Now all
of it closes.

### JAWS braille messages clear by themselves

With JAWS and a braille display, a message from Scan now shows for the flash
time you set in JAWS. Then the line you were reading comes back.

## Under the hood

Scan is now built on wxPython 4.4.0, the toolkit that draws its windows, menus
and lists. The new check box lists come from it. Your menus and keys are where
they were, and your settings carry over.

## Updates you can follow

The version you already have runs the update, so moving from 1.3.3 to 1.4.0 works
as before: Scan closes, and you hear nothing until it opens again. From 1.4.0 on,
each update tells you what it is doing.

### What Install and restart now does

Choose **Help > Check for updates** (Ctrl+Alt+U), then **Install and restart
now**. Scan closes and a small window, "Updating QUILL Scan", says what the
update is doing, step by step, with a progress bar. New steps are spoken at most
every thirty seconds. The installer runs quietly, so there are no pages to
answer. Scan then opens again and says "Updated to" and the new version number.

### Stop it, or put the window away

**Cancel** stops the update, and is there only while stopping is safe. **Close**,
or Escape, only closes the window; the update carries on. If the new version
cannot be installed, Scan goes back to the one you had and says so.

A portable copy updates without this window.

## Get QUILL Scan

QUILL Scan is free, for Windows 10 or later, 64-bit, as an installer or a
portable ZIP. Get it from the [QUILL Scan page](https://www.quillforall.org/scan/)
or from QuillVille.

- The [QUILL Scan user guide](userguide.html) has every task, step by step.
- The [keyboard reference](keyboard-reference.html) lists every key.
- **Help > Report an issue** (Ctrl+Alt+F2) writes to us from inside Scan.
