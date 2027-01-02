# QUILL Social Keyboard Reference

This is the list **Help > Keyboard Reference** opens. It groups the keys by what you are doing and says which menu each command is on. **F1** (Help > Keyboard Guide (shortcuts)) lists the keys in effect now, including any you have changed. That list also shows F6, Shift+F6, Ctrl+1 to Ctrl+9 and Enter; those do nothing in this version.

## How keys work in QUILL Social

- **Every menu command has a key, and every menu row shows it** beside its name, so a screen reader reads the key as you arrow through the menu.
- **Every command also has its own letter in its menu.** Press Alt, the menu's letter, then the command's letter, one key at a time with nothing held down. No two commands in one menu share a letter. For example, Alt+D, then F opens Feeds > New Folder..., and Alt+L, then S stops listening.
- **Keys act on the focused post.** Reply, Quote, Favourite, Bookmark and the other item commands work on whichever row of the post list is focused. With no post selected, Favourite, Bookmark, Boost and Reply say so rather than doing nothing silently.
- **Changing a key.** Every key in this document can be changed by editing `keymap.json` in QUILL Social's data folder (`%APPDATA%\QuillSocial` on Windows, or the `data` folder beside a portable copy). Close QUILL Social first: it writes that file again when it closes. Example: to make Favourite answer Ctrl+J, change the line `"favourite": "Ctrl+F"` to `"favourite": "Ctrl+J"`, save, and start QUILL Social. Item > Favourite then shows Ctrl+J, Ctrl+J favourites the focused post, and F1 lists it. The names in the file are the command names F1 shows, with underscores for spaces (`listen_toggle` is Play / Pause, `delete_smart_folder` is Delete smart folder).
- **Limits of changing a key.** There is no window for this yet; it is the file or nothing. If two commands are given the same key, only one of them answers it, so give each its own. File > Exit stays on Alt+F4, which Windows owns.

---

## 1. Finding your place

| Key | Command | Menu | What you hear |
| :--- | :--- | :--- | :--- |
| **Ctrl+Shift+I** | Where Am I | Tools | Your workspace, account, network, and which post of how many you are on. |
| **Ctrl+Shift+P** | Command Center | Tools | A searchable list of commands; type part of a name, then Enter. |
| **Ctrl+L** | Search | Tools | Focus moves to the search box. Type, then Enter; results appear under Discover. |
| **F5** | Refresh | Tools | Fetches new posts from every active account and refreshes your feeds. |
| **F1** | Keyboard Guide (shortcuts) | Help | The in-app list of the keys in effect now. |

In the post list, **Up** and **Down** move between posts, **Left** and **Right** read the previous or next field of the focused post (author, text, time and the rest). The Details pane always shows the whole of the focused post; press **Tab** to read it. **Tab** and **Shift+Tab** move between the navigation tree, the search box, the post list and the details.

## 2. Reading and acting on a post

| Key | Command | Menu | What it does |
| :--- | :--- | :--- | :--- |
| **Ctrl+G** | Open conversation | Item | Opens the thread the focused post belongs to, from the posts already on your computer. |
| **Ctrl+O** | Open links | Item | Opens the links in the focused post in your browser. |
| **Ctrl+K** | Mark read | Item | Marks the focused post read. |
| **Alt+.** | Next unread | Item | Moves to the next unread post in this view. Past the last one it says "No more unread." |
| **Alt+,** | Previous unread | Item | Moves to the previous unread post in this view. Not Ctrl+Shift+., which is Next article in Listen. |
| **Ctrl+F** | Favourite | Item | Favourites (likes) the focused post, or takes the favourite off again. |
| **Alt+B** | Bookmark | Item | Bookmarks the focused post, or removes the bookmark; bookmarked posts gather under Bookmarks in the navigation tree. |
| **Ctrl+Shift+R** | Boost / Repost | Item | Boosts (reposts) the focused post to your followers, or undoes the boost. |
| **Ctrl+Enter** | Play media | Item | Opens the player for the focused post's audio or video. It cannot play sound in this version. |
| **Ctrl+Shift+G** | Flag for follow-up | Item | Flags the focused post so it gathers under Flagged, or takes the flag off again. |
| **F7** | Accessibility check | Item | Checks the focused post for missing image descriptions and other problems, and reads you what it found. |
| **Ctrl+Shift+Q** | Send to QUILL | Item | Saves the focused post and its whole conversation as a Markdown document for QUILL, in the exports folder of QUILL Social's data folder, and says where. |
| **Alt+Shift+F6** | Convert Linked Document with Scribe for Documents | Item | Converts a document the focused post links, through Scribe for Documents; the Convert dialog says what will be fetched before anything goes. |

## 3. Writing

| Key | Command | Menu | What it does |
| :--- | :--- | :--- | :--- |
| **Ctrl+N** | New Post | Compose | Opens an empty composer for your default account. |
| **Ctrl+R** | Reply | Compose | Opens the composer as a reply to the focused post. Publish now sends it as a new post, not a reply, in this version. |
| **Ctrl+Q** | Quote | Compose | Opens the composer for a quote. The quote itself is not sent in this version, only your text. |

Inside the composer, the buttons carry their own access keys: **Alt+P** Publish now, **Alt+S** Schedule, **Alt+D** Save draft, **Alt+A** Add media, **Alt+T** Edit alt text, **Alt+G** Suggest alt text, **Alt+R** Remove media, **Alt+I** Insert template, **Alt+O** Add option and **Alt+V** Remove option. Escape closes the composer.

## 4. Finding text in the list

| Key | Command | Menu | What it does |
| :--- | :--- | :--- | :--- |
| **Ctrl+Shift+F** | Find Text | Tools | Asks for a word or phrase and a direction, then moves to the first row that contains it. |
| **F3** | Find Next | Tools | Moves forward to the next row containing the same text. |
| **Shift+F3** | Find Previous | Tools | Moves back to the previous row containing it. |

Example: in Unified Home, press Ctrl+Shift+F, type `release`, press Enter. Focus lands on the first post that mentions a release and you hear its position, such as "3 of 20". Press F3 for the next one. Find searches the rows of the list you are looking at, in every kind of view (posts, feeds, GitHub items, drafts); it wraps around at the end and says "not found" when nothing matches. It does not search other views or the full text of articles.

## 5. Feeds

| Key | Command | Menu | What it does |
| :--- | :--- | :--- | :--- |
| **Ctrl+Shift+N** | Add Feed | Feeds | Subscribe by feed address, or paste a site's address and pick from the feeds it offers. |
| **Ctrl+Shift+C** | Feed settings | Feeds | Title, refresh interval, how long to keep articles, and keyword rules for the selected feed. |
| **Ctrl+Shift+K** | Mark all read | Feeds | Marks everything in the current view read and says how many. |
| **Ctrl+Z** | Undo mark all read | Feeds | Puts back exactly the items the last Mark all read changed. |
| **Ctrl+Alt+F** | New Folder | Feeds | Asks for a name and makes a folder for feeds. |
| **Ctrl+Shift+M** | New smart folder | Feeds | Saves a search across your feeds as a folder that keeps itself up to date. |
| **Ctrl+Alt+M** | Edit smart folder | Feeds | Changes the name or search of the smart folder selected in the navigation tree. |
| **Ctrl+Shift+Delete** | Delete smart folder | Feeds | Asks first, then deletes the selected smart folder. The articles it matched are not touched. |
| **Ctrl+I** | Import OPML | Feeds | Subscribes to every feed in an OPML file, keeping its folders. |
| **Ctrl+E** | Export OPML | Feeds | Saves your subscriptions and folders to an OPML file. |
| **Ctrl+Alt+U** | Check for Updates | Help | Checks only QUILL Social's signed feed and verifies the offered download. |
| **Ctrl+Alt+Shift+U** | Unsubscribe from feed | Feeds | Asks first, then unsubscribes from the feed selected in the navigation tree and removes its cached items. |

The two keys that remove something both ask before they act, and answering No changes nothing.

## 6. Listening

| Key | Command | Menu | What it does |
| :--- | :--- | :--- | :--- |
| **Ctrl+Shift+L** | Listen to this view | Listen | Reads the unread articles in the current view aloud, one after another. |
| **Ctrl+Shift+Space** | Play / Pause | Listen | Pauses the reading, or carries on from where it paused. If nothing is being read yet, it starts Listen to this view. |
| **Ctrl+Shift+Period** | Next article | Listen | Skips to the next article. |
| **Ctrl+Shift+Comma** | Previous article | Listen | Goes back to the previous article. |
| **Ctrl+Shift+S** | Stop listening | Listen | Stops reading. |

Example: open a feed, press Ctrl+Shift+L, and the first unread article starts. Press Ctrl+Shift+Period to skip one you do not want, Ctrl+Shift+Space to pause while you answer the door and again to carry on, and Ctrl+Shift+S when you are done. The comma and period are the keys beside M, the same pair many players use for back and forward.

## 7. Planning posts (Studio)

| Key | Command | Menu | What it does |
| :--- | :--- | :--- | :--- |
| **Ctrl+Shift+D** | Drafts | Studio | Lists your saved drafts; open one to keep writing it. |
| **Ctrl+Shift+Y** | Agenda / Calendar | Studio | What is scheduled to publish, by day. |
| **Ctrl+Shift+U** | Queue schedule | Studio | Saves posting times. No post uses them in this version. |
| **Ctrl+Shift+W** | Approvals | Studio | A record of approvals. It does not hold a post back in this version. |

## 8. Everything else

| Key | Command | Menu | What it does |
| :--- | :--- | :--- | :--- |
| **Ctrl+Shift+A** | Add Account | File | Connects an account: Mastodon or a Mastodon-compatible server, Lemmy, or Bluesky. |
| **Ctrl+Comma** | Preferences | File | Announcement verbosity, high contrast and what each row speaks. |
| **Ctrl+Shift+F10** | Back Up Family Settings | File | Saves the settings of every QUILL app in one zip file. |
| **Ctrl+Shift+F11** | Restore Family Settings | File | Reads such a file back, after asking. |
| **Alt+F4** | Exit | File | Closes QUILL Social. Your reading place is remembered. |
| **Ctrl+Shift+H** | Catch Up | Tools | Opens Catch Up under Discover: recent posts, with repeats joined into one. |
| **Ctrl+Alt+I** | Insights / Analytics | Tools | Early: a report that mostly counts the demo account's posts. |
| **Ctrl+Alt+T** | Safety Center | Tools | Saves filters, mutes and blocks. They do not hide anything from your timeline in this version. |
| **Ctrl+Alt+P** | Notification policies | Tools | Saves quiet hours and notification choices. They change nothing you hear in this version. |
| **Ctrl+Alt+G** | Plugins | Tools | Lists plugins. None come with this version. |
| **Ctrl+Shift+B** | Outbox | Tools | Posts waiting to be sent. Nothing is put there in this version. |
| **Ctrl+Alt+R** | Summarize this feed (AI) | Tools | Who posted in this view and the first sentence of each post. It runs on your computer and uses no AI service. |
| **Ctrl+F1** | User Guide | Help | Opens the user guide in your browser. |
| **Ctrl+Shift+F1** | Keyboard Reference | Help | Opens this document. |
| **Alt+Shift+F1** | Product Requirements | Help | Opens the product requirements document. |
| **Ctrl+Alt+F1** | What's New | Help | Opens the notes for the version you have. |
| **Alt+Shift+F12** | Changelog | Help | Opens every version's changes, newest first. |
| **Alt+F1** | About | Help | The version of QUILL Social you have. |
| **Ctrl+Alt+F2** | Get Help from Support | Help | Writes a message to support in your own mail program. |

Rarely used commands, such as the Help documents and the settings-like Tools windows, have longer keys on purpose, so the short ones stay free for what you do every few minutes. Ctrl+Alt keys and keyboard layouts: where the right Alt key types accented letters, a Ctrl+Alt key may run its command instead of typing the letter while the search box has focus; the menu always works.

---

## 9. Scribe for Documents

The same keys as in Quill Media Player, Quill Converter, QUILL Studio, QUILL
Cast and Quill Beacon. (QUILL and QUILL Lite use these keys for editing, and
give their Scribe commands no key.)

| Key | Command | Menu | What it does |
| :--- | :--- | :--- | :--- |
| **Alt+Shift+F7** | Conversions on This Computer | Tools | Every Scribe for Documents job on this computer, and what it is doing. |
| **Alt+Shift+F8** | Documents in My Scribe Account | Tools | Your documents in your Scribe account, and the Trash. |
| **Alt+Shift+F9** | Scribe Status | Tools | Says what the running Scribe job is doing, once. |
| **Alt+Shift+F10** | Repeat Last Scribe Message | Tools | Says the last Scribe for Documents sentence again. |
| **Alt+Shift+F11** | Scribe for Documents Options | Tools | Sign in or out, your account, the download folder and how much is spoken. |

## AI menu

| Key | Command | Menu | What it does |
| --- | --- | --- | --- |
| **Ctrl+Shift+8** | Ask... | AI | Ask about the selected post or the open conversation. |
| **Ctrl+F5** | Describe a Picture... | AI | Choose a picture from this post to describe. |
| **Ctrl+F8** | Which AI Am I Using | AI | Hear the active connection. |
| **Ctrl+Shift+F8** | Choose Your AI... | AI | Review or change the connection. |

The composer has its own Suggest alt text button (Alt+G). Review the full suggestion before accepting.

## Planned, not yet in this version

These were in the original design and are not bound to anything today. They are listed so you know they are coming, not so you try them:

- moving between the major panes with one key, forwards and backwards (use Tab and Shift+Tab today);
- jumping straight to one of nine pinned destinations;
- switching to the previous or next timeline in order;
- moving to the previous or next post in the same conversation, or by the same author;
- a context menu of actions for the focused post;
- spell checking and saving a draft from the composer with dedicated keys (use the composer's Save draft button, Alt+D, today);
- GitHub-specific variants of Open conversation, Reply and Bookmark.
