# What's new in QUILL Scan 1.4.0

## Choose exactly which pages and photos

The lists for reading pages, saving text, exporting page pictures and importing
phone photos now have check boxes.

- Move with the arrow keys and press **Space** to check or uncheck. Your choices
  do not have to be next to each other.
- **Check all** (Alt+K), **Clear checks** (Alt+H) and **Invert checks** (Alt+V)
  change the whole list.
- **Checked items summary** says how many are checked and names them. Nothing
  starts until you choose **Continue with checked pages**, or **Import selected**
  for photos.

Exports keep the pages in document order and use your corrected text. **Save all
text** also keeps the tables you reviewed, in every kind of file but plain text.

## Read a page again without losing your work

**Batch > Read selected pages** now reads any page you check, even one you have
already read and corrected. The new reading waits. Select the page and choose
**Read > Use the second reading** to look at it and decide. Your text stays as it
is until you say Yes.

**Read all waiting pages** and background reading still leave finished pages
alone.

## Connected phone photos keep your checks

Choose **List photos** again after taking more pictures, and the photos you had
checked stay checked. New ones arrive unchecked. Nothing on the phone is ever
changed or deleted.

## Business cards to contacts (experimental)

Scan can read up to ten business cards at once, from the scanner or a photo, and
suggest a contact for each.

1. Turn it on in **Scan > Experimental Features**.
2. Press **Ctrl+Alt+B** and say where the cards are. You can also say how many
   there are, so Scan can warn you if it misses one.
3. Check each contact. **Page Down** moves to the next card, and **Alt+R** shows
   what Scan read.
4. Check **I have verified these contact details**, or **Skip this card**.
5. Press **Ctrl+S** to save vCard files. Import them in your own contact program.

You can turn a card, scan it again, undo, or add its back. Scan can miss cards or
misread them, so check every field. Nothing is sent to an AI or added to your
address book for you. Do not use it for identity or payment cards.

## Fixes, and a newer toolkit

- Closing Scan from the taskbar, or by an update or Windows, while one of its
  windows is waiting for an answer now closes all of it. Before, it could keep
  running with no window.
- With JAWS and a braille display, a message shows for the flash time you set in
  JAWS, then the line you were reading comes back.
- QUILL Scan is now built on wxPython 4.4.0, the toolkit that draws its windows,
  menus and lists. Your menus and keys are where they were, and your settings
  carry over.

## Updates you can follow

From your next update on, **Install and restart now** opens a small window that
says what the update is doing, step by step, and the installer runs quietly. The
update to 1.4.0 itself works as before: Scan closes, and you hear nothing until
it opens again.

The steps for everything here are in the user guide (**Ctrl+F1**).
