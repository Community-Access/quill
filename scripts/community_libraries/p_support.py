from framework import Pack

helpdesk = Pack(
    key="help-desk-replies",
    name="Help desk and support replies",
    description="Greetings, questions, troubleshooting steps and closings for support tickets and chat, including assistive technology support.",
    who="Help desks, customer support staff, assistive technology trainers and anyone answering questions by email or chat.",
    convention="`;hd` and a short word: `;hdthanks`, `;hdclose`.",
    intro=(
        "Replies that name the customer ask for the name once and use it everywhere it appears. "
        "Fields with a starting value, such as `${field:Ticket number=}`, can be left empty."
    ),
    groups=[
        (
            "Opening",
            [
                (
                    ";hdhi",
                    "Hello ${field:Customer name},\n\nThank you for contacting ${field:Team name; remember}. ",
                    "Opening line of a reply; remembers your team name.",
                ),
                (
                    ";hdthanks",
                    "Thank you for getting in touch, and for the detail you gave. It helps a lot.",
                    "Thanks for a clear report.",
                ),
                (
                    ";hdsorry",
                    "I am sorry for the trouble this has caused, and thank you for your patience while we look into it.",
                    "Apology for a problem.",
                ),
                (";hdwait", "Thank you for waiting. ", "After a hold in chat."),
                (
                    ";hdgot",
                    "I have received your request and opened ticket ${field:Ticket number}. We will reply within ${field:Reply time=one working day}.",
                    "Acknowledge a new ticket.",
                ),
                (
                    ";hdlooking",
                    "I am looking into this now and will update you by ${field:Update by=the end of the day}.",
                    "Holding reply with a time.",
                ),
            ],
        ),
        (
            "Questions to ask",
            [
                (
                    ";hdwhich",
                    "So that I can help, could you tell me:\n\n- Which version of Windows you use (for example Windows 11 24H2)\n- Which program and version this happens in\n- Whether you use a screen reader or magnifier, and which version\n- What you expected to happen, and what happened instead\n",
                    "The standard set of questions.",
                ),
                (
                    ";hdsteps",
                    "Could you tell me the exact steps that lead to the problem, one per line, starting from when you open the program?",
                    "Ask for steps to reproduce.",
                ),
                (
                    ";hdwhen",
                    "When did this start? Did anything change around that time, such as an update, a new program or a new device?",
                    "Ask what changed.",
                ),
                (
                    ";hdmsg",
                    'If an error message appears, could you copy its exact words into your reply? With a screen reader, the reader\'s "read window" or "read dialog" command often reads it in full.',
                    "Ask for the exact error text.",
                ),
                (
                    ";hdsr",
                    "Which screen reader and version are you using, and which speech synthesizer or braille display?",
                    "Ask about the assistive technology.",
                ),
                (
                    ";hdkbd",
                    "Are you using the keyboard, a mouse, touch, speech input or a switch?",
                    "Ask how they control the computer.",
                ),
                (
                    ";hdother",
                    "Does the same thing happen in another program, or with another account on the same computer?",
                    "Narrow the problem down.",
                ),
                (
                    ";hdcontact",
                    "What is the best way and time to reach you: email, phone or a remote session?",
                    "Ask how to reach them.",
                ),
            ],
        ),
        (
            "Troubleshooting steps",
            [
                (
                    ";hdrestart",
                    "Please restart the computer (Start, then Power, then Restart), then try again. A restart clears many temporary problems.",
                    "Ask for a restart.",
                ),
                (
                    ";hdupdate",
                    "Please check for updates: open Settings with Windows+I, choose Windows Update, then Check for updates. Install anything offered and restart.",
                    "Windows Update steps.",
                ),
                (
                    ";hdversion",
                    "To find the version, open the program's Help menu and choose About. The version number is near the top.",
                    "How to find a version number.",
                ),
                (
                    ";hdcache",
                    "Please clear the browser's cache: press Ctrl+Shift+Delete, choose Cached images and files, then Clear data. Then reload the page with Ctrl+F5.",
                    "Clear browser cache (Chrome and Edge wording).",
                ),
                (
                    ";hdprivate",
                    "Could you try the same page in a private window (Ctrl+Shift+N in Chrome and Edge, Ctrl+Shift+P in Firefox)? That rules out an extension.",
                    "Rule out browser extensions.",
                ),
                (
                    ";hdscreenshot",
                    "If you can, please send a screenshot: press Windows+Shift+S, choose an area or the whole screen, then paste it into your reply with Ctrl+V.",
                    "How to take a screenshot.",
                ),
                (
                    ";hdremote",
                    "If you agree, I can connect to your computer to look at this with you. I will send a link and a code, and nothing happens until you accept it.",
                    "Offer a remote session.",
                ),
                (
                    ";hdreinstall",
                    "Please uninstall the program from Settings, Apps, Installed apps, restart the computer, then install the latest version from ${field:Download address=https://}.",
                    "Clean reinstall steps.",
                ),
            ],
        ),
        (
            "Status and hand-off",
            [
                (
                    ";hdescalate",
                    "I have passed this to ${field:Team=our specialist team}, who will contact you directly. Your ticket number is ${field:Ticket number}.",
                    "Escalation.",
                ),
                (
                    ";hdknown",
                    "This is a known problem, and our developers are working on a fix. I will let you know as soon as it is available.",
                    "Known issue.",
                ),
                (
                    ";hdworkaround",
                    "Until it is fixed, this works around it:\n\n${area:Workaround steps}",
                    "Offer a workaround.",
                ),
                (
                    ";hdfixed",
                    "Good news: this is fixed in version ${field:Version}, released ${date}. To get it, ${field:How to update=check for updates in the Help menu}.",
                    "Fix released.",
                ),
                (
                    ";hdcheckin",
                    "I wanted to check how things are going since my last message. Is the problem solved, or is there anything else I can do?",
                    "Follow-up check-in.",
                ),
                (
                    ";hdnoreply",
                    "I have not heard back, so I will close this ticket on ${date+7d:dddd, MMMM d}. Reply at any time and it will reopen.",
                    "No reply: closing in a week.",
                ),
                (
                    ";hdfeature",
                    "Thank you for the suggestion. I have passed it to the product team as a feature request. I cannot promise when or whether it will be added, but every request is read.",
                    "Feature request received.",
                ),
                (
                    ";hdaccessible",
                    "Thank you for telling us about this accessibility barrier. I have logged it as a bug, not a feature request, because the product should work with your assistive technology.",
                    "Accessibility bug report received.",
                ),
            ],
        ),
        (
            "Closing",
            [
                (
                    ";hdanything",
                    "Is there anything else I can help you with today?",
                    "Before closing a chat.",
                ),
                (
                    ";hdresolved",
                    "I am glad that is working now. I will mark this ticket as resolved; reply to this message if it comes back.",
                    "Resolved.",
                ),
                (
                    ";hdbye",
                    "Kind regards,\n${field:Your name; remember}\n${field:Team name; remember}",
                    "Sign-off; remembers your name and team.",
                ),
                (
                    ";hdsurvey",
                    "You may receive a short survey about this conversation. It takes about a minute, and every answer is read.",
                    "Survey notice.",
                ),
            ],
        ),
    ],
    notes=(
        '- `;hdcache` uses the Chrome and Edge wording ("Cached images and files"); Firefox calls it "Cached Web Content".\n'
        '- `;hdnoreply` types a date a week ahead with `${date+7d:dddd, MMMM d}`, for example "Tuesday, January 5".\n'
        "- `;hdmsg` describes screen-reader commands generically on purpose, without naming a product."
    ),
)

email = Pack(
    key="email",
    name="Email openings, closings and signatures",
    description="Greetings, everyday sentences, sign-offs and a signature with fill-in fields.",
    who="Everyone who writes a lot of email, at work or at home.",
    convention="`;em` and a short word: `;emhi`, `;emregards`.",
    intro=(
        "The signature entries remember what you typed the first time (`; remember`), so the "
        "form is already filled in from then on and Enter accepts it."
    ),
    groups=[
        (
            "Greetings",
            [
                (";emhi", "Hi ${field:Name},\n\n", "Informal greeting."),
                (";emhello", "Hello ${field:Name},\n\n", "Neutral greeting."),
                (";emdear", "Dear ${field:Name},\n\n", "Formal greeting."),
                (";emall", "Hello everyone,\n\n", "To a group."),
                (
                    ";emconcern",
                    "To whom it may concern,\n\n",
                    "When you do not know who will read it.",
                ),
                (";emmorning", "Good morning ${field:Name},\n\n", "Morning greeting."),
                (";emafternoon", "Good afternoon ${field:Name},\n\n", "Afternoon greeting."),
            ],
        ),
        (
            "Everyday sentences",
            [
                (";emhope", "I hope you are well.", "Polite opener."),
                (";emthanks", "Thank you for your email.", "Acknowledging a message."),
                (";emquick", "Thank you for the quick reply.", "Acknowledging a fast answer."),
                (
                    ";emfollow",
                    "I am following up on my email of ${field:Date sent}, about ${field:Subject}.",
                    "Polite follow-up.",
                ),
                (";emattach", "I have attached ${field:What is attached}.", "Attachment mention."),
                (
                    ";emforgot",
                    "Apologies, I forgot the attachment. Here it is.",
                    "The forgotten attachment.",
                ),
                (";emlet", "Please let me know if you have any questions.", "Invitation to ask."),
                (";emlook", "I look forward to hearing from you.", "Looking forward."),
                (
                    ";emconfirm",
                    "Could you confirm that this works for you?",
                    "Ask for confirmation.",
                ),
                (
                    ";emavail",
                    "I am available on ${field:Days and times}. Please let me know what suits you.",
                    "Offer times.",
                ),
                (";emdelay", "Sorry for the slow reply.", "Late reply."),
                (
                    ";emintro",
                    "I would like to introduce ${field:Person}, who ${field:Why you are introducing them}. I will let you take it from here.",
                    "Introducing two people.",
                ),
                (
                    ";emooo",
                    "Thank you for your email. I am out of the office until ${datefield:Back on=+7d}, with limited access to email. For anything urgent, please contact ${field:Colleague and address}.",
                    "Out-of-office reply.",
                ),
                (
                    ";emaccess",
                    "If you need this information in another format, such as large print, braille or an accessible document, please let me know.",
                    "Offer accessible formats.",
                ),
                (
                    ";emformat",
                    "I use a screen reader, so plain text or an accessible Word document works best for me. Scanned PDFs and images of text are hard for me to read.",
                    "Ask for accessible attachments.",
                ),
            ],
        ),
        (
            "Closings",
            [
                (
                    ";emregards",
                    "Kind regards,\n${field:Your name; remember}",
                    "Kind regards (common in UK and business).",
                ),
                (
                    ";embest",
                    "Best,\n${field:Your name; remember}",
                    "Short, friendly close (common in US).",
                ),
                (";emwishes", "Best wishes,\n${field:Your name; remember}", "Warm close."),
                (
                    ";emsincerely",
                    "Sincerely,\n${field:Your name; remember}",
                    'Formal close (US). UK letters to a named person use "Yours sincerely".',
                ),
                (
                    ";emfaithfully",
                    "Yours faithfully,\n${field:Your name; remember}",
                    'UK formal close when the greeting was "Dear Sir or Madam".',
                ),
                (";emthx", "Thanks,\n${field:Your name; remember}", "Informal close."),
                (";emcheers", "Cheers,\n${field:Your name; remember}", "Very informal close."),
            ],
        ),
        (
            "Signatures",
            [
                (
                    ";emsig",
                    "${field:Your name; remember}\n${field:Job title; remember}\n${field:Organization; remember}\n${field:Phone; remember}",
                    "Full signature, filled once and remembered.",
                ),
                (
                    ";emshortsig",
                    "${field:Your name; remember}\n${field:Phone; remember}",
                    "Short signature.",
                ),
                (
                    ";empronouns",
                    "${field:Your name; remember} (${choice:Pronouns|she/her|he/him|they/them})",
                    "Name with pronouns.",
                ),
            ],
        ),
    ],
    notes=(
        '- "Kind regards" and "Yours faithfully" are UK usage; "Sincerely" and "Best" are US. Notes say so.\n'
        "- `;emooo` asks for the return date with a date picker that starts a week from today."
    ),
)

keyboard = Pack(
    key="windows-keyboard-instructions",
    name="Keyboard instructions for Windows",
    description="Plain sentences that tell someone which keys to press in Windows 11, for training notes and support replies.",
    who="Assistive technology trainers, help desks, teachers and anyone writing keyboard instructions.",
    convention="`;kb` and the action: `;kbcopy`, `;kbsettings`.",
    intro=(
        'Each entry is one complete instruction, written the same way: "Press", the keys joined '
        "with plus signs, then what happens. Keys are for Windows 11 and work whether or not a "
        "screen reader is running; screen-reader commands are left out because they differ "
        "between products."
    ),
    groups=[
        (
            "Editing",
            [
                (";kbcopy", "Press Ctrl+C to copy.", "Copy."),
                (";kbcut", "Press Ctrl+X to cut.", "Cut."),
                (";kbpaste", "Press Ctrl+V to paste.", "Paste."),
                (";kbundo", "Press Ctrl+Z to undo.", "Undo."),
                (";kbredo", "Press Ctrl+Y to redo.", "Redo."),
                (";kball", "Press Ctrl+A to select everything.", "Select all."),
                (
                    ";kbselect",
                    "Hold Shift and use the arrow keys to select text. Add Ctrl to select a word at a time.",
                    "Selecting with the keyboard.",
                ),
                (";kbfind", "Press Ctrl+F to find text.", "Find."),
                (";kbsave", "Press Ctrl+S to save.", "Save."),
                (";kbprint", "Press Ctrl+P to print.", "Print."),
                (
                    ";kbclipboard",
                    "Press Windows+V to open clipboard history. The first time, Windows asks you to turn it on.",
                    "Clipboard history.",
                ),
                (";kbemoji", "Press Windows+Period to open the emoji panel.", "Emoji panel."),
                (";kbdictate", "Press Windows+H to start voice typing.", "Voice typing."),
            ],
        ),
        (
            "Moving around",
            [
                (
                    ";kbtab",
                    "Press Tab to move to the next control, and Shift+Tab to move back.",
                    "Tab order.",
                ),
                (";kbmenu", "Press Alt, or F10, to move to the menu bar.", "Menu bar."),
                (
                    ";kbcontext",
                    "Press the Applications key, or Shift+F10, to open the context menu.",
                    "Context menu.",
                ),
                (
                    ";kbpanes",
                    "Press F6 to move between the parts of a window, such as the address bar and the page.",
                    "Moving between panes.",
                ),
                (
                    ";kbtop",
                    "Press Ctrl+Home to go to the top, and Ctrl+End to go to the bottom.",
                    "Top and bottom of a document.",
                ),
                (
                    ";kbaddress",
                    "Press Ctrl+L, or Alt+D, to move to the browser's address bar.",
                    "Browser address bar.",
                ),
                (
                    ";kbbrowsertab",
                    "Press Ctrl+Tab to move to the next browser tab, and Ctrl+W to close the tab.",
                    "Browser tabs.",
                ),
                (";kbrefresh", "Press F5 to refresh the page.", "Refresh."),
            ],
        ),
        (
            "Windows and programs",
            [
                (
                    ";kbstart",
                    "Press the Windows key to open Start, then type the name of the program and press Enter.",
                    "Start a program.",
                ),
                (
                    ";kbswitch",
                    "Hold Alt and press Tab to switch between open windows.",
                    "Switch windows.",
                ),
                (";kbclose", "Press Alt+F4 to close the window.", "Close a window."),
                (
                    ";kbdesktop",
                    "Press Windows+D to show the desktop, and press it again to bring the windows back.",
                    "Show the desktop.",
                ),
                (";kbminimize", "Press Windows+M to minimize all windows.", "Minimize all."),
                (";kbexplorer", "Press Windows+E to open File Explorer.", "File Explorer."),
                (";kbsettings", "Press Windows+I to open Settings.", "Settings."),
                (";kbrun", "Press Windows+R to open the Run box.", "Run box."),
                (";kbtask", "Press Ctrl+Shift+Escape to open Task Manager.", "Task Manager."),
                (
                    ";kbtray",
                    "Press Windows+B to move to the notification area (system tray), then use the arrow keys.",
                    "System tray.",
                ),
                (
                    ";kbnotify",
                    "Press Windows+N to open notifications and the calendar.",
                    "Notification center (Windows 11).",
                ),
                (
                    ";kbquick",
                    "Press Windows+A to open Quick Settings, for Wi-Fi, Bluetooth and volume.",
                    "Quick Settings (Windows 11).",
                ),
                (
                    ";kbwinx",
                    "Press Windows+X to open the Quick Link menu, with Device Manager, Terminal and Power options.",
                    "Quick Link menu.",
                ),
                (
                    ";kbaccess",
                    "Press Windows+U to open the Accessibility settings.",
                    "Accessibility settings.",
                ),
                (";kblock", "Press Windows+L to lock the computer.", "Lock."),
                (
                    ";kbsnip",
                    "Press Windows+Shift+S to take a screenshot of part of the screen. It goes to the clipboard.",
                    "Screenshot.",
                ),
                (
                    ";kbvirtual",
                    "Press Windows+Ctrl+D to make a new virtual desktop, and Windows+Ctrl+Left or Right Arrow to move between desktops.",
                    "Virtual desktops.",
                ),
            ],
        ),
    ],
    notes=(
        "- Windows+N (notifications) and Windows+A (Quick Settings) are the Windows 11 meanings; in Windows 10 Windows+A opened the Action Center.\n"
        "- Ctrl+Y as redo is true in most Windows programs; some, such as browsers' text fields, use Ctrl+Shift+Z as well."
    ),
)

PACKS = [helpdesk, email, keyboard]
