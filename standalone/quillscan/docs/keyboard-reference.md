# QUILL Scan keyboard reference

## Move around the workspace

Tab and Shift+Tab move between the scanner selector, page list and text editor. Arrow keys select a scanner or page. Ctrl+E moves directly to the recognized text. Alt reaches the menu bar. Editor navigation follows native text conventions: arrows move, Shift extends selection, Ctrl+A selects all, Ctrl+C copies, and Ctrl+V pastes. Changes belong to the selected page.

## Scan, save and query

| Key | Action |
| --- | --- |
| Ctrl+O | Open a previously saved scan session. |
| Ctrl+Shift+S | Save all pages and edits to a scan session. |
| F4 | Refresh flatbed sources. Choose a device explicitly. |
| F5 | Acquire one page and recognize it using the selected local OCR engine. |
| Shift+F5 | Acquire one page as an image. |
| Escape during acquisition | Request cancellation. Wait for the scanner's response. |
| Ctrl+S | Export the selected page's current text. |
| F9 | Open a readable status report. |

Use **File > Save original page image** for the acquired PNG or **Save working image copy** for the current orientation. Press Alt+F4 to close and follow the prompt to discard temporary pages. Save anything you want to keep before closing.

Use the File menu or search the command palette for “Scribe” to start an optional online conversion. The confirmation opens before sign-in or transfer. Tab through the shared format choices and choose Send and Convert, or cancel.

## Search and help

Press Ctrl+Alt+Shift+S for Find a Setting or Command. Type a search term, press Down to enter the results, and press Enter to invoke a command. Escape returns to the workspace. F1 explains the current control. Help also opens the local guide and this reference. Browser heading navigation and Ctrl+F work in their HTML editions.


## Check a page and retry OCR from the keyboard

1. Tab to the page list and select a page with the arrow keys. Press F1 for page-list help. Open **Scan > Check this page** to read its dimensions, working rotation and OCR result.
2. Use the Scan menu or command search to find **Rotate working copy left**, **Rotate working copy right** or **Rotate working copy 180 degrees**. **Undo working rotation** reverses the last change. **Reset working orientation** restores the acquired orientation.
3. Choose **Recognize current page**. Escape cancels the pending recognition result. Choose **Review and replace with retry text** to read the result. Choose Yes to replace the selected page’s editor text or No to keep it. The original OCR remains in the session.
4. Press Ctrl+Shift+S to save the session, including the working orientation and retry result. Ctrl+S exports the current editor text.

## Batch Inbox

Open the Scan menu or command palette for **Add local images to Batch Inbox**, **Recognize selected inbox pages**, **Recognize all waiting or failed pages**, and **Batch Inbox page review**. Escape stops the current queue. Enter in page review jumps to the selected editor. F9 reports status. Ctrl+Shift+S saves the session after the queue finishes; Ctrl+O reopens it.

- **F8** captures one page using the saved Book preset. Listen for the page-stored cue before turning the page; wait for OCR to finish before pressing F8 again.
- **Ctrl+F** finds a phrase across all page editors. Arrows choose a result, Enter selects it, and **Return from document match** restores the earlier selection.

- **Scan > Scan from feeder** opens the source and side chooser. Arrows choose an advertised mode, Enter starts, Escape stops. F9 reports status. Save retained pages after the operation finishes.

Choose **Scan > Move current page to position**, select its final page number with the arrows and press Enter. Escape cancels. To add a missing sheet, select the page that should follow it and choose **Insert image before current page**. To correct a bad capture, choose **Replace working image from file** or select your scanner and choose **Rescan current working image**. The page keeps its acquired image, original OCR and edited text. Choose **Recognize current page** to review fresh OCR separately.

Choose **Remove current page** and confirm to take a sheet out of the document. **Undo last page assembly change** reverses a move, insertion, removal or working-image replacement. Up to 64 assembly changes can be undone during the open session. Save and reopen the session to continue with the same page order, acquired and replacement images, and edited text. Reopening starts a new undo history.

## Export a searchable PDF

Open the File menu with Alt+F and choose **Export searchable PDF**. Confirm fresh local recognition, enter a new PDF filename and press Enter. Escape stops an export in progress. Arrange pages and correct their working rotations before exporting. For example, rotate a sideways second sheet and move it after the first sheet before opening File.

This command requires an installed local Tesseract engine and language data, even when Windows OCR is your default. Use Scan’s OCR settings or Get Tesseract to configure it. The PDF combines the working pictures with selectable, searchable text recognized from those exact pictures. Your corrections stay in the editor. Use Save text when you need the corrected wording.

OCR may omit words. After export, search for a distinctive word on each page and check the page order. If a page has no recognized text, export stops and reports its number. Check that page’s orientation, language and contrast before retrying. Choose a fresh filename if the destination already exists. Image-only documents lack the search layer. Searchable PDFs from Scan have no accessibility tags or verified semantic reading order.

## Windows notification area

Use **View > Minimize to tray** for one session. With **Windows+B**, find QUILL Scan among the notification icons. Press the Applications key or Shift+F10 and choose **Open QUILL Scan** to return. **View > System tray preferences** controls minimize and launch behavior independently.

## Context actions

- **Shift+F10 or Menu key** opens actions for the focused scanner, page, text editor or status cell. Escape dismisses a menu.
- **F6** enters the status items. Arrow keys move between them. Home and End select the first and last. Enter or Space opens the cell actions. Escape returns to the previous control.
- **F9** reads the whole status. Use **View > Copy status** to copy it.
