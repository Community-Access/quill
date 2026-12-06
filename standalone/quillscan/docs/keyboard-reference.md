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

To request an optional AI edit of an ordinary page picture, select the page, press Shift+F10 and choose **Revise this copy with AI**, or find it in the File menu or the command palette. Tab moves through the confirmation checkbox, Requested change, Review request, Compare versions and Save candidate as a new PNG. Arrow keys switch between the page and the AI candidate. Escape closes the dialog, discards an unsaved candidate and returns to the page list. Nothing is sent before you choose Yes in the confirmation.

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

Choose **Scan > Move current page to position**, select its final page number with the arrows and press Enter. Escape cancels. **Undo page move** reverses the most recent move; up to 64 moves can be undone in the open document. The acquired image, OCR, edits and selection travel with their page. Save the session to keep the order. Reopening starts a new undo history.

## Windows notification area

Use **View > Minimize to tray** for one session. With **Windows+B**, find QUILL Scan among the notification icons. Press the Applications key or Shift+F10 and choose **Open QUILL Scan** to return. **View > System tray preferences** controls minimize and launch behavior independently.

## Context actions

- **Shift+F10 or Menu key** opens actions for the focused scanner, page, text editor or status cell. Escape dismisses a menu.
- **F6** enters the status items. Arrow keys move between them. Home and End select the first and last. Enter or Space opens the cell actions. Escape returns to the previous control.
- **F9** reads the whole status. Use **View > Copy status** to copy it.
