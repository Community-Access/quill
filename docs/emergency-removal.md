# Emergency Removal of QUILL Products

The QUILL Emergency Removal Tool finds every QUILL product on your computer
and removes the ones you choose. It finds current and old versions, including
QUILL for All 0.9.x, whether they were installed or are portable copies. It
also finds what an uninstall left behind. It is one PowerShell script,
`QuillRemovalTool.ps1`. It asks one question at a time, and changes nothing
until you have heard a full summary and answered yes.

## When to use it

Use the tool when the normal route does not work. The normal route is
Settings, then Apps, then Installed apps, then the product's Uninstall button.

Use it when:

- A QUILL product, or what is left of one, starts when Windows starts and says
  "The QuillVille Runtime is missing".
- A product is no longer in Installed apps, but its files, Start menu entries
  or startup entries are still there.
- Notepad opens QUILL or QUILL Lite instead of Notepad, or it does not open at
  all after QUILL was removed.
- You want to remove every QUILL product at once, with or without your
  settings, before you reinstall from scratch.
- You have portable copies and you are not sure where they all are.

If a product uninstalls normally and nothing is left over, you do not need
this tool.

## How to run it

### From QuillVille

If QuillVille still opens, this is the easiest way. QuillVille carries a
signed copy of the tool.

1. In QuillVille, open the **Tools** menu and choose **Emergency Removal**
   (**Ctrl+Shift+X**).
2. A window explains what the tool does and when to use it. Read it with the
   arrow keys.
3. Choose **Run the Tool**. QuillVille checks that its copy of the tool is
   signed by the QUILL family, starts the tool in a PowerShell window of its
   own, and closes, because the tool can remove QuillVille too. If the copy is
   not signed by the family, QuillVille says so and does not start it.

**Read the Guide** in the same window opens this guide. **Close** changes
nothing.

### Download it

If QuillVille is broken or already gone, download the tool from the QUILL
website instead. Use the signed copy:

- [Download QuillRemovalTool.ps1](https://www.quillforall.org/tools/QuillRemovalTool.ps1)
  (the signed copy)
- Its SHA-256:
  `24c1a8191e3e203e15e63ca27a1153fdba891c3b73fff4bd0a4d4a46bd246301`
  ([QuillRemovalTool.ps1.sha256](https://www.quillforall.org/tools/QuillRemovalTool.ps1.sha256))

To check that the file is the family's own, before you run it:

1. In File Explorer, open the file's context menu (the Applications key, or
   Shift+F10) and choose **Properties**.
2. Go to the **Digital Signatures** tab. The list of signatures should name
   **Jeffrey Bishop**. Choose it and then **Details**. Windows should say "This
   digital signature is OK."

If there is no Digital Signatures tab, or the signer is anyone else, do not
run the file: download it again from the link above.

You can also compare the SHA-256. In PowerShell, in the folder you saved the
file in, type `Get-FileHash QuillRemovalTool.ps1` and press Enter. The Hash it
shows must match the one above (capital and small letters do not matter).

### Run the downloaded copy

1. Open File Explorer and find the file. Open its context menu and choose
   **Run with PowerShell**.

If Run with PowerShell is not in the menu, or the window closes at once, run
the tool from a command prompt instead:

1. Press Windows+R, type `powershell` and press Enter.
2. Go to the folder you saved the file in, for example: `cd $HOME\Downloads`
3. Type this command and press Enter:

   ```
   powershell -ExecutionPolicy RemoteSigned -File QuillRemovalTool.ps1
   ```

Why `-ExecutionPolicy RemoteSigned`: by default Windows may not run
PowerShell scripts at all. RemoteSigned runs a script from the internet only
when it is signed, and the copy from the QUILL website is. This option applies
to this one run and does not change any setting on your computer.

Because the file came from the internet, PowerShell may ask once whether to
run software from this publisher, naming Jeffrey Bishop. Type `R` (Run once)
and press Enter. `A` (Always run) also works, and means PowerShell will not ask
about this publisher again.

If your computer's administrator has chosen a stricter policy, PowerShell may
refuse the script whatever you type. Ask whoever manages your computer.

The tool works in Windows PowerShell 5.1, which every Windows 10 and 11
computer has, and in PowerShell 7. It needs no internet connection and
installs nothing.

### Options

You can add these after the file name:

- `-DryRun` (or `-WhatIf`): show everything the tool would do, and change
  nothing. A good first run.
- `-Log <file>`: write the log to this file. Without it, the log goes on your
  Desktop as `QuillRemovalTool-<date and time>.log`.
- `-All -KeepData`: remove every installed QUILL product without asking, and
  keep your settings and data.
- `-All -BackupData`: the same, but back up your settings and data to a zip
  file on your Desktop first, then remove them.
- `-All -RemoveData`: remove every installed QUILL product and all of its
  settings and data.
- `-RemoveModels`: with `-All`, also remove the offline speech, dictation and
  OCR models. Without it they are kept.
- `-IncludePortable`: with `-All`, also remove the portable copies it finds.
  Without it they are kept.
- `-PortableFolder <folder>`: also look for a portable copy in this folder.

With `-All`, you must choose one of `-KeepData`, `-BackupData` or
`-RemoveData`. The tool will not guess what to do with your settings.

## What it asks

The tool starts by saying what it is going to do. Then it searches, which
can take a minute. Then it lists everything it found, product by product. For
each product it says whether the product is installed, whether only
leftovers were found, where its folders are, whether it starts with Windows,
and whether it took over Notepad or any file types.

Then it asks its questions, one at a time:

1. For each product: remove it? Answer yes or no.
2. For the settings and data: keep them, back them up and then remove them,
   or remove them. The shared QUILL settings are asked about once, because
   most of the apps share them. If a product you are keeping uses them, the
   tool tells you before it asks.
3. For the offline models: keep them, or remove them? They can be large, and
   they can be downloaded again later. They are asked about separately.
4. For each thing a product took over in Windows: put it back? See the
   section Notepad and file types.
5. The shared QuillVille Runtime is offered for removal only when no product
   you are keeping needs it. If one does, the tool says so and keeps it.

Each question lists numbered choices. Type the number and press Enter. For a
yes or no question you can also type yes or no, and for the settings question
keep, backup or remove. If you type something that is not one of the choices,
the tool says so and asks the same question again.

Then you hear the full plan as numbered steps, and the tool asks once more
whether to go ahead. Nothing has been changed before this answer. If you
answer no, or close the window, nothing is changed.

## Keep, back up, or remove your settings

- **Keep**: your preferences, dictionaries, favourites, podcasts and
  autosaves stay where they are. If you reinstall later, the product finds
  them and carries on. Choose this if you are not sure.
- **Back up, then remove**: the tool puts your settings and data in a zip file
  on your Desktop, named `QUILL-backup-...zip`. It reads the zip back, and
  only when every file is in it does it remove the originals. If the backup
  does not succeed, your settings and data are kept, and the final report
  says so. The offline models are not put in the zip, because they can be
  downloaded again.
- **Remove**: your settings and data are deleted. They cannot be recovered.

## What it removes

Only what QUILL products put on your computer:

- The products, by running each product's own uninstaller silently first.
- Program folders, Start menu and Desktop shortcuts, and startup entries left
  behind.
- Scheduled tasks the apps created, such as Quill Weather's severe-weather
  check and Quill Radio's recording wake-up.
- The product's entries in Add or Remove Programs, if the uninstaller left
  them.
- If you choose, the settings and data, the offline models, the shared
  runtime, and the saved sign-ins and keys in Windows Credential Manager whose
  names begin with QUILL.

## What it never touches

- Your documents, wherever they are: anything you wrote, recorded, scanned or
  saved yourself. If you moved your QUILL data folder somewhere of your own,
  the tool removes only QUILL's own files from it and leaves the folder and
  everything else in it.
- Whole drives, your user folder, Documents, Desktop, Downloads or Program
  Files themselves. The tool refuses to delete any of them, even if something
  points at them.
- Anything reached through a shortcut-like folder link (a junction or symbolic
  link). The tool removes the link and does not follow it.
- Other programs' settings, including another program's Notepad setting or
  file types.

## Notepad and file types

Some QUILL products can take over parts of Windows. QUILL and QUILL Lite can
open in place of Notepad, they can be your default app for text files, and
several apps add commands to the right-click menu or to Send To. When a
product is removed, these should go with it. If they are left behind, Notepad
or a file type can stop working.

The tool finds each of these, explains it in plain words, and asks about each
one separately. For example:

> Notepad is set to open QUILL Lite instead
> (C:\Users\you\AppData\Local\Programs\QuillLite\QuillLite.exe, which is no
> longer installed).

What it can put back:

- **Notepad.** The tool removes only the setting the QUILL product added. It
  leaves Windows' own Notepad settings, and any other program's, exactly as
  they are. This setting applies to every user of the computer, so changing
  it needs administrator rights. The tool says so first, and then Windows asks
  for permission. Afterwards the tool checks again and tells you "Notepad opens
  Notepad again".
- **File types and Open With.** The tool removes the QUILL product from Open
  With and from Default apps. Where the product was your default app for a
  file type, the tool clears that choice, so Windows goes back to its own
  default, such as Notepad for text files.
- **Links**, such as those beginning `quillcast:`, stop opening the removed
  app.
- **Right-click commands and Send To** items of the product are removed.

If Windows does not let the tool clear a default-app choice, the tool tells
you which file type it is, and you can choose the default yourself: open
Settings, then Apps, then Default apps. Type the file type, such as `.txt`, in
the search box, and choose the app you want.

If you decline the administrator prompt, Notepad stays set to open the QUILL
product. The tool says so at the end. Run the tool again and allow
administrator rights, or ask an administrator to run it.

## Administrator rights

Most QUILL products are installed for you only, and the tool removes them
without administrator rights. A few things need them: QUILL for All installed
for all users, and the Notepad setting. When a step needs them, the tool tells
you which steps they are and asks first. If you agree, Windows asks for
permission, and a second PowerShell window runs only those steps. If you do
not agree, those steps are skipped, everything else still happens, and the
final report lists what was skipped.

## Antivirus warnings

Some antivirus programs warn about any PowerShell script that deletes files
and registry entries, especially one downloaded from the internet. This tool
does exactly that, so a warning is possible. The tool does not connect to the
internet, does not download anything and installs nothing. It is signed by the
QUILL family, and its source is the plain text file you downloaded, and you can read it in Notepad or any editor
before you run it. If your antivirus blocks it, you can allow it for this one
run, or ask whoever manages your computer.

## When it has finished

The tool reports what was done, what was skipped and anything that did not
succeed. If some files were in use and could not be removed, it offers to
remove them the next time you sign in to Windows. Last, it gives the address
of the QUILL releases page, where you can download products again, and the
place of the log file. If you need help, send the log file to the QUILL team.
