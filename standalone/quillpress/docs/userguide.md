# QuillPress user guide

QuillPress is for writing pages and posts, publishing them to your own WordPress site,
and looking after that site. For more than this guide covers, choose **Help >
QuillPress Guide** (Ctrl+F1), which opens the full manual in your browser.

## Your first post

1. Connect your site, as below.
2. Press Ctrl+N. Type a title, and choose **Create**.
3. Write your post.
4. Press Ctrl+S to save it on your computer. This does not send it to your site.
5. Choose **File > Publish or Update...**. Check the title and site, and confirm.

You should hear that it was published. Press Ctrl+Shift+I to open it in your browser.

To send it without publishing, choose **File > Save Draft to Site** instead.

## Connect

Choose **WordPress > Connect a Site...**. QuillPress opens this for you when no site is
connected.

### Browser approval

Type the public site address, without wp-admin, and press Enter. Your browser opens
your site. Sign in there if it asks, and approve the connection. If you are not
brought back automatically, paste the application password WordPress shows you.

To replace a password later, press Ctrl+Shift+T, select the site and choose
**Replace Application Password...**. If the new one does not work, the old one is
kept.

### Waiting sends

Press Ctrl+Shift+D to open a local draft. The waiting list names the draft,
site, and intended action. The status bar shows the count. When the site
returns, QuillPress reports the result. If the open document conflicts,
compare the copies before sending. For another document, open that local
draft first. If a send stops partway through a group, confirmed items leave
the list. Check the site for the waiting item before sending again. QuillPress
checks an uncertain send before retrying.

### Site-wide Find and Replace

Press Ctrl+Shift+H. Enter the search and replacement, then review the match
count. Move through each sentence and exclude unwanted changes. Check the
site and scope before confirming. Ctrl+Alt+Shift+F opens Undo Site Fix.
Review the saved changes before confirming an undo.

## Open a document as a page

Save your current edits first. Press Ctrl+Alt+Shift+D or choose File > Open
Document as Page. Choose the site and a DOCX or RTF file. RTF conversion
uses the existing Pandoc tool on this computer. If it is unavailable,
save the file as DOCX first. Embed pictures as PNG or JPEG.

Check the title, heading, list and image counts and site. Cancel sends
nothing. Make Draft uploads the pictures and saves a new page draft.
The original file stays on this computer. Review the blocks, links and
tables. Alt Text Review opens for pictures. Save your changes to the draft.
If a send is uncertain, check Pages and the Media Library before retrying.

Before editing, Ctrl+Z offers to move that draft to the Trash. Confirm its
title and site. Pictures remain in the Media Library. If someone changed
the draft on the site, open it again to review it. After typing, Ctrl+Z
undoes your text edits.

## Write

Choose **File > New Post...** (Ctrl+N) or **New Page...**, and write in the editor.
Ctrl+S saves on your computer. **Save Draft to Site** sends a draft.

### Find and open a page or post

Press Ctrl+O and choose a site if asked. Select Type and Status. Enter words in
Find and press Enter to search the site's titles and content. Use Previous and
Next to move through results. Each row gives the title, status and last change.
Press Enter to open it. Choosing the current document keeps your unsaved text.
Use Ctrl+Shift+O to open by web address.

Delete asks before moving a selected item to Trash. Ctrl+Shift+Delete does the
same for the current document. Check the title and site before confirming.
Choose Trash under Status, select an item and press R to restore it as a draft.
If the site refuses a move, check the site and refresh the list. QuillPress
does not request permanent deletion.

## Publish

To review your current text, press Ctrl+Shift+K. Choose File > Publish or
Update. If QuillPress finds issues, choose Fix to review the first one,
Publish Anyway to continue to confirmation, or Cancel to stop. Check the
title and site before confirming. Escape cancels. Ctrl+Alt+Shift+K toggles
automatic checks for this window.

After a confirmed publication, Ctrl+Shift+Y copies the address and
Ctrl+Shift+I opens it. A draft link requires a WordPress sign-in.
Ctrl+Alt+Shift+Y toggles automatic link copying for this window.

If the connection drops, QuillPress checks the site first. When the answer
is uncertain, check the site before trying again. For a pending picture,
review any possible Media Library match before choosing it. Choosing an
existing picture leaves its caption and alternative text unchanged.
Review the document and send again after saving your picture choice.

### Schedule

Choose File > Schedule Publish. In Date or phrase, type a date such as
2030-12-24 or type tomorrow 3pm, next Tuesday 9am, in 2 hours, or Dec 24
noon. A month and day use the current year. A time in the phrase takes
priority over the Time field. Check the resolved date, time, and time zone
before confirming. For a scheduled item, the same command offers Change
the schedule and Publish now.

### Undo Publish

In the same window and document, press Ctrl+Z after publishing. Check the
site and title before confirming. A first publication returns to draft.
For an update, Undo Publish restores the previous title and content on
the site. Your editor retains your writing. If another editor changed
the site copy, review it before continuing.

Choose Edit > Undo Publish Time (Ctrl+Alt+Shift+U) to change the five-minute
window or turn it off. When no recent publish applies, Ctrl+Z undoes typing.
These options reset when the window closes.

## Workbench

Choose **File > WordPress Workbench...** to look after your sites: comments, media,
people, menus, plugins, appearance and settings. It has a tree of places, a list, and
the details of the selected row. F6 moves between them.

| Key | What it does |
|---|---|
| Ctrl+1 | Needs My Attention |
| Ctrl+Shift+1 | Posts |
| Ctrl+Shift+2 | Pages |
| Ctrl+Shift+3 | Media |
| Ctrl+Shift+4 | Comments |
| Alt+Enter | Properties |
| Shift+F1 | Everything you can do with the row |
| Ctrl+Z | Takes back your last change to the site |
| Ctrl+Comma | Workbench Options |

### Bulk role changes

If you change the role of several people at once, Ctrl+Z gives each person back the
roles they had before. If someone's role was changed again in the meantime, that
newer role is kept and you are told.

## Forms

The **Forms** menu works on a form you write as plain text.

- **New Form...** starts one.
- **Check This Form...** looks for problems.
- **Fill It In Yourself...** lets you try it. On a field, F1 says whether it is
  required and what to enter.
- **Form Properties...** changes settings for the whole form.

QuillPress cannot send a form file to your site. To put the form there, build it with the
free QUILL Accessible Forms plugin on the site.

## Ask the AI about your writing

**AI > Ask About This Document...** (Ctrl+Alt+Z) asks a question about what you are
writing. Nothing is sent until you ask. **AI > Choose Your AI...** (Ctrl+4) picks where
the AI comes from.

## AI task notifications

When you start an AI task or ask the AI something and then go to another program, QuillPress can tell you when the task needs you or is done. It is off until you turn it on.

There are three levels:

- **Off**, the default: nothing pops up.
- **Only when a task needs me**: a Windows notification when a task is waiting for your answer, or when it stopped.
- **Every finished turn**: those, and a notification each time a task or a question to the AI finishes.

To turn it on, open **Choose Your AI** in the AI menu and choose a level in **Notify me about AI tasks**. Your choice is saved at once.

What to expect:

- A notification appears only while QuillPress is in the background. When QuillPress is in front, it tells you the usual way instead.
- QuillPress never speaks while you are in another program. The notification is the telling, and your screen reader reads it.
- Choose the notification to bring the task's window back. If a question is still waiting, it opens there.
- The notification says only what happened and the task's name, such as "AI task finished: Ask". It never shows your question, your document or a command, because it can appear on the lock screen.
- Do Not Disturb, Focus Assist and Quiet Hours hold the notification back. Quiet Hours never hold back a task that needs you. A sound plays with the notification only when this app's sounds are on.
- You'll also find each one in the Notification Center, so a notification you missed is not lost. Opening it there brings the task back too, and once you answer the question it is no longer marked New.

## Moving to a new computer

On the old computer, choose **File > Back Up Family Settings...**
(Ctrl+Shift+F10). Choose a folder and a name, and save. The file is one
ordinary zip with the settings of every QUILL app on the computer, your list of WordPress sites and QuillPress's settings
among them. Copy it to the new computer by memory stick, email or a cloud folder.

On the new computer, install QuillPress, choose **File > Restore Family
Settings...** (Ctrl+Shift+F11) and pick the file. If another QUILL app is
open, QuillPress names it and asks you to close it first, and nothing is
changed. Otherwise it says which apps' settings the backup has and asks whether
to restore them; No is the default. Even after Yes nothing is written yet: close
QuillPress, and the settings are put back the next time a QUILL app
starts while no other QUILL app is open. That app tells you what it restored.

The same two commands, and the same file, are in every other QUILL app and in
QuillVille's Tools menu, so a backup made in any of them restores here.

The pages and posts you saved only on this computer are not in the file. Send them
to your site as drafts first, or copy the folder the backup names.

Caches, logs, recordings and downloads stay behind. So do passwords, keys and
sign-ins: Windows protects them for the old computer only, so you sign in again
on the new one. The whole story, with where each app keeps its data, is on the
website: [Moving to a new computer](https://www.quillforall.org/moving-to-a-new-computer.html).

## What's new and the changelog

**Help > What's New** (Ctrl+Shift+F1) opens the notes for the version of QuillPress you have. If your copy has no page for that version, QuillPress asks whether to open the full changelog instead; Yes is the default. **Help > Changelog** (Alt+Shift+F12) opens every version's changes, from your copy or, when it has none, from quillforall.org.
