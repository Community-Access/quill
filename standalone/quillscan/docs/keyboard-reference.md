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
| Shift+F12 | Repeat the last message Scan announced. |

Use **File > Save original page image** for the acquired PNG or **Save working image copy** for the current orientation. Press Alt+F4 to close and follow the prompt to discard temporary pages. Save anything you want to keep before closing.

Use the File menu or search the command palette for “Scribe” to start an optional online conversion. The confirmation opens before sign-in or transfer. Tab through the shared format choices and choose Send and Convert, or cancel.

To request an optional AI edit of an ordinary page picture, select the page, press Shift+F10 and choose **Revise this copy with AI**, or find it in the File menu or the command palette. Tab moves through the confirmation checkbox, Requested change, Review request, Compare versions and Save candidate as a new PNG. Arrow keys switch between the page and the AI candidate. Escape closes the dialog, discards an unsaved candidate and returns to the page list. Nothing is sent before you choose Yes in the confirmation.

## Edit recognized text

These keys are in the **Edit** menu and act on the text field that has the focus. In the page list, the scanner list and the status items they do nothing.

| Key | Action |
| --- | --- |
| Ctrl+Z | Undo the last change. |
| Ctrl+Y | Redo the change you undid. |
| Ctrl+X | Cut the selection. |
| Ctrl+C | Copy the selection. |
| Ctrl+V | Paste. |
| Del | Delete the selection or the next character. |
| Ctrl+A | Select all the page text. |
| Ctrl+F | Find text in all pages. |
| F3 | Find the next match, on any page. Opens Find when nothing was searched for. |
| Shift+F3 | Find the previous match, on any page. |

F3 and Shift+F3 wrap around, select the match and say the page and position, such as “Page 3, match 2 of 7.”

## Search and help

Press Ctrl+Alt+Shift+S for Find a Setting or Command. Type a search term, press Down to enter the results, and press Enter to invoke a command. Escape returns to the workspace. F1 explains the current control. Help also opens the local guide and this reference. Browser heading navigation and Ctrl+F work in their HTML editions.


## Recover an interrupted session

After Scan stops unexpectedly, the next launch asks whether to restore unsaved pages. Press **Y** to restore, **N** to delete the recovery copy (Scan asks once more), or **Enter** or **Escape** to decide later; Cancel is the default button. Later, press Alt+F and choose **Recover interrupted session**. **File > Recovery checkpoints** turns the private recovery copy off or on; No is the default answer, so Enter changes nothing.

## Check a page and retry OCR from the keyboard

1. Tab to the page list and select a page with the arrow keys. Press F1 for page-list help. Open **Scan > Check this page** to read its dimensions, working rotation and OCR result.
2. Use the Scan menu or command search to find **Rotate working copy left**, **Rotate working copy right** or **Rotate working copy 180 degrees**. **Undo working rotation** reverses the last change. **Reset working orientation** restores the acquired orientation.
3. Choose **Recognize current page**. Escape cancels the pending recognition result. Choose **Review and replace with retry text** to read the result. Choose Yes to replace the selected page’s editor text or No to keep it. The original OCR remains in the session.
4. Press Ctrl+Shift+S to save the session, including the working orientation and retry result. Ctrl+S exports the current editor text.

## Choose an OCR model

In **Scan > OCR settings**: Alt+O focuses the OCR models list, Alt+T Model details, Alt+S Set Up Model, Alt+W Cancel Download, Alt+R Remove Model, Alt+P Progress and Alt+U Use Selected Model. Enter uses the selected model; Escape closes without changing it.

## AI menu

Alt+I opens the AI menu. In Safe Mode each of these says that AI is off and sends nothing.

| Key | Action |
| --- | --- |
| Ctrl+6 | Ask about the selected page's text. |
| Ctrl+F5 | Ask About This Page: one question about the page picture, sent only after you confirm. |
| Alt+I, then R | Compare OCR Results with AI: sends only the comparison text, after you confirm. |
| Ctrl+8 | Which AI Am I Using. |
| Ctrl+4 | Choose Your AI. |
| Alt+F2 | Use My Own AI Key. |
| Alt+F5 | Use My ChatGPT Subscription. |
| Ctrl+Alt+Shift+F2 | AI Usage. |
| Ctrl+Alt+Shift+K | Privacy Agreement. |

In Ask About This Page: Alt+Q the question, Alt+A Ask, Alt+N the answer, Escape to close.

## Compare OCR models

Alt+S opens the Scan menu; choose **Compare OCR models on this page**. In the list, Space toggles a model and Enter starts. Escape stops a comparison in progress. In the results dialog: Alt+O the results list, Alt+T details and text, Alt+C Copy Result, Alt+U Use This Result, Alt+A Ask AI About These Results, Escape to close without changing the page. Alt+F then **Save all pages and text** exports every image and text version as one ZIP.

## Batch Inbox

Open the Scan menu or command palette for **Add local images to Batch Inbox**, **Recognize selected inbox pages**, **Recognize all waiting or failed pages**, and **Batch Inbox page review**. Escape stops the current queue. Enter in page review jumps to the selected editor. F9 reports status. Ctrl+Shift+S saves the session after the queue finishes; Ctrl+O reopens it.

- **F8** captures one page using the saved Book preset. Listen for the page-stored cue before turning the page; wait for OCR to finish before pressing F8 again.
- **Ctrl+F** finds a phrase across all page editors. Arrows choose a result, Enter selects it, and **Edit > Return from document match** restores the earlier selection. **F3** and **Shift+F3** move to the next and previous match.

- **Scan > Scan from feeder** opens the source and side chooser. Arrows choose an advertised mode, Enter starts, Escape stops. F9 reports status. Save retained pages after the operation finishes.

Choose **Scan > Move current page to position**, select its final page number with the arrows and press Enter. Escape cancels. To add a missing sheet, select the page that should follow it and choose **Insert image before current page**. To correct a bad capture, choose **Replace working image from file** or select your scanner and choose **Rescan current working image**. The page keeps its acquired image, original OCR and edited text. Choose **Recognize current page** to review fresh OCR separately.

Choose **Remove current page** and confirm to take a sheet out of the document. **Undo last page assembly change** reverses a move, insertion, removal or working-image replacement. Up to 64 assembly changes can be undone during the open session. Save and reopen the session to continue with the same page order, acquired and replacement images, and edited text. Reopening starts a new undo history.

## Export a searchable PDF

Open the File menu with Alt+F and choose **Export searchable PDF**. Confirm fresh local recognition, enter a new PDF filename and press Enter. Escape stops an export in progress. Arrange pages and correct their working rotations before exporting. For example, rotate a sideways second sheet and move it after the first sheet before opening File.

This command requires an installed local Tesseract engine and language data, even when Windows OCR is your default. Use Scan’s OCR settings or Get Tesseract to configure it. The PDF combines the working pictures with selectable, searchable text recognized from those exact pictures. Your corrections stay in the editor. Use Save text when you need the corrected wording.

OCR may omit words. After export, search for a distinctive word on each page and check the page order. If a page has no recognized text, export stops and reports its number. Check that page’s orientation, language and contrast before retrying. Choose a fresh filename if the destination already exists. Image-only documents lack the search layer. Searchable PDFs from Scan have no accessibility tags or verified semantic reading order.

## Export corrected document text

Choose **File > Export corrected document text**. All pages start selected. Move with the arrow keys and press Space to toggle individual pages. Press Enter and choose a new text filename. If a selected page is empty, Scan identifies its page number. Continue to keep its position or cancel and recognize or edit that page first.

The UTF-8 file keeps the editor text in document order with a form-feed separator between pages. Original images, OCR and the session stay on your computer. Ctrl+S still exports only the current editor. Searchable PDF uses fresh OCR from the working images and omits manual corrections.

## Adjust a photographed side locally

Select the sideways page and use **Rotate working copy right** or **left**. For an upside-down sheet, choose the 180-degree command. Open the Scan menu and choose **Crop working side by percentages**. Enter four whole numbers in left, top, right, bottom order. For example, **5 0 0 0** removes five percent from the left after rotation. Press Enter to apply or Escape to keep every edge. If the picture is off-center or a corner is missing, keep the full frame and retake the picture. Cropping cannot restore a missing corner.

Choose **Undo last page assembly change** to recover the previous working picture. Original pixels and editor corrections are retained. OCR runs only when you request it. This manual command does not identify a front or back, detect glare, or assess an identity document.

## Pair two sensitive sides locally

Scan without OCR or import the front. In Scanned pages, select that sheet with the arrows. Use the Scan menu or command palette to choose **Start sensitive pair with current page as front**. Flip the card, capture or import the back, return to the front, and choose **Choose back for current front**. Select the correct page and press Enter. Escape leaves it unassigned. Scan announces the assigned side. Labels and the pair's identity survive Save session and Open session.

Select either side to **Swap front and back**, **Replace working image from file**, or **Rescan current working image**. For an upside-down side choose 180-degree rotation. For an off-center sheet use **Crop working side by percentages**. Enter left, top, right and bottom amounts, followed optionally by padding. For example, **10 5 0 5 3** retains three percentage points of extra border on each cropped edge. If a corner is clipped, keep the entire image and recapture it. Undo the last assembly change to restore a cropped or replaced image.

Choose **Export current pair as PDF** to export just its front followed by its back. A single assigned side requires confirmation. This searchable export runs fresh local OCR. For an image-only copy of one side choose Save working image copy and a distinct filename. Store the session and any exports privately. Assigned sensitive sides disable current-page Scribe conversion; the separate saved-file command still requires choosing a file and confirming external transfer.

### Review a local border diagram

Select an assigned side and choose **Review local border diagram** from Scan. Read the four approximate margins in percent. The drawing uses only a coarse outline on a plain opaque background. An unclear or clipped edge can prevent a diagram. Press Enter to return to the document. The diagram shows approximate framing and contains no surface detail for judging blur, glare or legibility. This command runs locally and sends nothing.

## Review a card crop or mask locally

For an off-center front that you know is upside down, select **Rotate working copy 180 degrees**, then **Suggest padded side crop**. Scan cannot infer upright text from a rectangular border. If all edges are detected, the crop dialog reports left, top, right and bottom insets and a fifth value for padding. Keep the five-percent cushion, increase it, or cancel. If a corner is missing, Scan keeps the full frame. Retake the side rather than cutting closer to the missing corner.

For the back, choose **Suggest mask region**. A possible striped code is only a visual suggestion. Scan announces the side, possible region type, approximate location and uncertainty without reading a value. When the pattern is unclear it offers a manual region. Tab through Left, Top, Width and Height; type percentages or adjust with the arrow keys. Accept to stage the mask or Escape to dismiss it. **Undo last page assembly change** restores the previous mask. Staged masks apply to the open session.

Choose **File > Safe copy to share**. Review the rectangle values and the flattened picture before saving a new file. Rotation, cropping or replacement invalidates the earlier mask geometry. Recheck for visible details outside the mask. Original pixels and corrected text remain available. The separate border diagram contains only geometry on an opaque canvas.

## Windows notification area

Use **View > Minimize to tray** for one session. With **Windows+B**, find QUILL Scan among the notification icons. Press the Applications key or Shift+F10 and choose **Open QUILL Scan** to return. **View > System tray preferences** controls minimize and launch behavior independently.

## Context actions

- **Shift+F10 or Menu key** opens actions for the focused scanner, page, text editor or status cell. Escape dismisses a menu.
- **F6** enters the status items. Arrow keys move between them. Home and End select the first and last. Enter or Space opens the cell actions. Escape returns to the previous control.
- **F9** reads the whole status. Use **View > Copy status** to copy it.

## Online OCR review

Open the Scan menu or command palette and choose **Try online OCR**. Use arrows and Enter to choose the current working page or a PDF page. In the review, Tab through the existing text, the confirmation checkbox, **Send this page** and **Cancel**; Send is unavailable until the checkbox is checked, and Escape leaves without sending. In the comparison, Tab to the online transcription to select and copy text, then choose **Keep current text** or **Replace editor text**. Focus returns to the control you started from.

- **Shift+F10** on the page list, then **Alternative text for page image**, opens the description review. Tab moves through Purpose, Nearby context, Description length, Reviewed text, AI draft for review, Suggest alt text, Save reviewed text as and Close. Ctrl+A then Ctrl+C copies the reviewed text. Escape closes and keeps the text with the page.
