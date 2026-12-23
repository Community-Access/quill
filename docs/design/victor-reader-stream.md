# Send to Victor Reader Stream: design

**Status:** Planned; not implemented. Deferred until after the QuillVille rollout (owner decision, 2026-12-23).
**Program issue:** [#5149, Send to Victor Reader Stream (planned program)](https://github.com/Community-Access/quill/issues/5149). The issue holds the phase checklist; this document holds the design.
**Researched:** 2026-12-14. **Field results added:** 2026-12-17, from a Stream V3 test run on 2026-12-15.
**Source:** the maintainer's planning notes of December 2026, moved here whole.

This is a design for one family verb, **Send to Victor Reader Stream...**, that puts episodes, documents, scans, recordings, books and music on a HumanWare Victor Reader card in the right bookshelf, with names that sort correctly and formats the model can play. None of it is built. Nothing in a user guide describes it, and nothing should until a phase ships.

## What exists today

Two shipped commands touch a Victor Reader. Neither is part of this plan, and neither changes because of it.

- **Quill Radio: Export for Victor Reader Stream...** (Station menu, Ctrl+Alt+Shift+F10, command `radio.export_victor`; issue #4930, closed). It lists Favorites in display order, preselects the ones with a usable HTTP or HTTPS address, and saves the chosen stations as an XSPF Internet Radio playlist to a folder or SD card the listener picks. Duplicate addresses are written once; Browse places, ooTunes-only entries, recordings, local files and unusable addresses are excluded. The result is spoken and kept in Activity with an Open Folder action. It is wired in `quill/apps/radio_menu_bar.py` and implemented in `quill/ui/radio/playlist_export_ui.py` over `quill/core/radio/playlist_export.py`. It has not been verified on Stream 2, Stream 3 or Trek hardware. It covers the Internet Radio bookshelf only, which this plan does not touch.
- **QUILL Cast: Copy Files** (Edit menu, Alt+Shift+F), **Copy All Files** (Alt+Shift+A) and **Copy Files to a Drive or Folder...** (Alt+Shift+D). The first two put the downloaded audio files of the selection, or of the whole list, on the clipboard for pasting in File Explorer; the third copies them into a chosen drive or folder in the background and skips a file already there with the same size. The commands are registered in `quill/apps/podcasts_file_commands.py` and implemented in `quill/ui/podcasts/copy_files.py`. They keep the downloaded file names, do not convert, and do not know about bookshelves: a listener copying to a Victor card has to open the right `$VR` folder first. Removing that step is what Send to Victor Reader Stream is for (see "App by app" below).

## Status

- **Plan:** in full below, from "Marking used throughout" onward.
- **Test kit:** held by the maintainer (a 49.6 MB zip), covering the plan's 15 hardware questions, numbered Q1 to Q15 and cited by number below. It has:
  - a README, a QUESTIONS.txt with steps for every question, and a results form;
  - a ready-to-copy SD card: 13 real QUILL Cast episodes, and test files that speak their own names;
  - files to add partway through the bookmark test;
  - four small PowerShell helpers.
- **Hardware tested:** one Stream V3, firmware `1.7.1_build 5108`, with a 32 GB card reported as `Generic Hierarchical`. Results are recorded below and incorporated into the plan as Stream V3 observations, not as model-wide facts.
- **Next, when the program resumes:** finish the remaining Phase 0 checks (long paths, rescan after copying, the clean-card position test, and the unclear Windows-1252 observations). Phase 1 can proceed for Stream V3 and card-reader transfers without waiting for Stream 2 or Trek; keep those models explicitly unsupported and unverified until separately tested. Then the editor and Scan, followed by the audio apps.

### Stream V3 field results (15 December 2026)

A volunteer tester reported the following on a Stream V3 running `1.7.1_build 5108`. This is one device run, not a guarantee for other firmware or Stream models.

- **Ordering:** unpadded numeric names were heard as `1, 10, 100, 11, 2, 20,
  3, 9`; zero-padded controls were heard in numeric order. Podcast episodes
  `Episode 1` through `Episode 12` sorted lexically (`1, 10, 11, 12, 2...9`).
  Letter-case order was `Apple pie, apple, BANANA bread, Banana, Cherry tart,
  cherry`. The reported accented-name order was `Apple, Eclair, Uber, Zebra,
  Angstrom with a ring, Eclair with an accent, Oresund with a slashed O, Uber
  with an umlaut`.
- **Position and bookmarks:** after adding Part 06, Part 03 restarted and its
  bookmark was lost; after adding podcast episode 006, episode 003 restarted;
  renaming Part 03 restarted it and lost its bookmark. Q7 also reports that
  the bookmark did not remain. Treat these as confirmed failures in this run;
  repeat with a controlled clean-card sequence to establish the exact trigger.
- **Audio:** listed and played: MP3 128 kbps stereo/44.1 kHz, MP3 VBR Q4,
  MP3 32 kbps mono/22.05 kHz, MP3 16 kbps mono/16 kHz, MP3 320 kbps
  stereo/48 kHz, AAC M4A 64 kbps, AAC M4B 64 kbps, FLAC 16-bit/44.1 kHz,
  Ogg Vorbis, WAV PCM 16-bit, MP3 8 kHz mono, and QUILL Cast's published
  24 kHz mono VBR. Opus 32 kbps was not listed; WMA was listed but garbled;
  Apple Lossless M4A was listed but silent. Q3 is headed “Skipped” in the
  response even though all results are supplied; repeat before marking the
  format matrix complete. In particular, a listed extension does not prove a
  codec plays.
- **Chapters:** the iPod/MP4 muxer variants spoke Chapter 1 but did not expose
  chapter navigation with keys 2/8. The no-chapters control and QuickTime-only
  variant had no chapter navigation. The Nero-only variant had no navigation,
  though Chapter 1 was spoken at playback start. Try MP3 chapterization next.
- **Playlists:** UTF-8 M3U with and without BOM listed all tracks and played
  Café. The relative-backslash playlist omitted track 4; the relative
  forward-slash playlist, no-header playlist, repaired absolute-drive-letter
  playlist, and root-relative playlist showed only tracks 1-3. `.m3u8` was
  not listed. The report does not consistently answer whether each playlist
  was reversed; do not infer ordering from listing alone.
- **Names and text:** Café crème, Japanese, Russian, smart quotes, dashes,
  and a 113-character name were spoken correctly and opened. The Greek name
  was read as Greek symbols and opened; the emoji name was not spoken. An
  accented/emoji audio file was not listed. UTF-8 with and without BOM and
  UTF-16 text were read correctly. In Windows-1252, `cafe` and `Café` sounded
  wrong, `naïve` was skipped, `résumé` and `jalapeño` sounded wrong, and
  `Zürich` and the euro sign were read wrong; smart quotes and dashes were
  read correctly. Confirm the exact `cafe`/`Café` outcomes on repeat.
- **Documents and USB:** HTML heading levels 1-3 were navigable and its image
  description was read. Word headings were navigable/read correctly. XHTML
  headings were navigable and its image description was read; the picture was
  not listed as a separate book. File Explorer showed `Stream V3`, `Internal
  Storage`, and `SD card`. The Q12 Encodings folder was already present and
  was replaced in less than a second; this is not a copy-speed result. No
  bookmark/position files were seen in internal memory and the bookmark did
  not remain. Whether new books appeared without restart and the requested
  `device-info.txt` were not provided.
- **Other observations:** “If you hear this” was found in `Other Books\QUILL
  Staging`; no others were found on the other bookshelves. Both Q10 files
  were listed and looked the same. The device itself saved a podcast under
  `Stream V3\2- sd card\$VRPodcasts\podcasts\AppleVis Podcast`. A Radio
  Recordings file was listed and played. The Stream V3 could not access media
  on the tested exFAT card; this conflicts with the published S3 exFAT
  support, so verify card formatting/recognition before making a general
  compatibility claim or recommending reformatting.
- **Not answered/tested:** Q6 long paths; Stream 2/Trek USB; device rescan
  without restart; 1.7 changes. No other Stream model was tested.

## Open question

1. **Other Victor Reader Stream models:** the volunteer tester has access to a Stream V3
   only. Stream 2 and Trek have not been tested. Phase 1 can use the cautious
   Stream V3 findings and avoid unsupported assumptions, but Stream 2 and Trek
   compatibility must remain unverified until hardware is available.

## Plan: Send to Victor Reader Stream

Researched 2026-12-14. **Marking used throughout:** **[F]** means a fact stated in a HumanWare document or another cited source. **[I]** means an inference that QUILL designs around but has not proved. **[U]** means unverified, and a real device must confirm it before code depends on it. Models: **S2** is the Victor Reader Stream second generation ("New Generation", model 503, firmware 4.8.x). **S3** is the third-generation Stream (firmware 1.4 to 1.7). **Trek** is the Victor Reader Trek (firmware 2.1).

## Sources

- S3 User Guide v1.6 (Jan 2026): https://www.humanware.com/wp-content/uploads/2026/02/EN-UG-Stream-V1.6.docx, and v1.7 (Sep 2026): https://www.humanware.com/wp-content/uploads/2026/09/EN-UG-StreamV1.7.docx. The bookshelf and specification text did not change between the two.
- S3 User Guide v1.4 (HTML): https://www.humanware.com/wp-content/uploads/2024/11/Victor-Reader-Stream-User-Guide.html
- S3 release notes: 1.4 https://www.humanware.com/wp-content/uploads/2024/11/Release-notes-1.4.docx, 1.5 https://www.humanware.com/wp-content/uploads/2025/06/Release-notes-1.5.docx, 1.5.1 https://www.humanware.com/wp-content/uploads/2025/08/Release-notes.docx, 1.6 https://www.humanware.com/wp-content/uploads/2026/02/Release-notes-1.6.docx. The index is at https://humanware.com/en-usa/support/victor_reader_stream_3/victor_reader_stream_3_software/release_notes
- S3 FAQ: https://www.humanware.com/support-training/victor-reader-stream-3-faq/
- S3 exFAT article: https://www.humanware.com/support-training/stream-3-formatting-sd-cards-in-exfat/
- S2 User Guide 4.8 (rev 49, 2021): https://www.humanware.com/wp-content/uploads/2024/11/CA-EN-UG-Stream503-4.8-Rev_23.docx
- S2 support page and 4.8 release notes: https://humanware.com/en-usa/support/victor_reader_stream_2 and https://www.humanware.com/wp-content/uploads/2024/11/Victor-Reader-Stream-4.8-Release-Notes.html
- Trek User Guide (rev 2020/10/29): https://www.humanware.com/wp-content/uploads/2024/11/Victor-Reader-Trek-User-Guide.html
- HumanWare Companion help (Rev 10, 2014): https://www.humanware.com/wp-content/uploads/2024/11/EN-HumanWareCompanion-Help-Rev10-1.docx
- Second Sense, "Two tips" for the S2: https://www.second-sense.org/?p=2726
- HumanWare "new Stream" page (S2 era): https://www.humanware.com/newstream
- RNIB Stream 3 listing: https://shop.rnib.org.uk/victor-stream-3-94322
- BARD unzip guidance (examples): https://maine.gov/msl/outreach/lbph/bardinfo.htm and https://nnels.ca/node/16240
- HumanWare USB vendor ID seen for braille products in brltty: https://third-party-mirror.googlesource.com/brltty/+/refs/heads/main/Programs/usb_devices.c

## What the device expects (research findings)

### 1. Card root layout and reserved folders

| Folder | Shelf | S2 | S3 | Trek | Rules |
|---|---|---|---|---|---|
| `$VRDTB` | Talking Books | yes | yes | yes | One subfolder per DAISY 2.02, DAISY 3 (NISO) or NIMAS book. A single-file book such as an EPUB may sit in the folder's root. Each book keeps its own position and bookmarks. [F] |
| `$VROtherBooks` | Other Books | yes | yes | yes | Non-DAISY audio. The lowest folder is the book, and every file in it plays in order with **one** position. Higher folders are optional categories. Up to 8 folder levels. A file in the root is a book on its own. Playback stops at the end of a book. [F] |
| `$VRMusic` | Music | yes | yes | yes | The whole tree is one "All Music" book, up to 8 levels deep. Each playlist file in the `$VRMusic` **root** becomes a further music book. Playlists must be **M3U** on S2 and Trek, and cannot link to other playlists. [F] The S3 guide says only "a text file containing a list" [F]. Assume M3U [I]. Shuffle and loop apply only to music. Music plays stereo only at normal speed. [F] |
| `$VRPodcasts` | Saved Podcasts | yes | yes | yes | **Every file is its own book**, with its own position and bookmarks, and playback stops at the end of each file. Folders mean "one folder per feed". The S2 guide shows `$VRPodcasts\Feedname`. The S3 guide shows `$VRPodcasts\podcasts\Feedname` [F]. That difference is unexplained [U]. Up to 8 levels. [F] |
| `$VRText` | Text | yes | yes | yes | Every file is its own book, up to 8 levels of folders. HTML and XML `<h1>`–`<h6>` tags and DOCX heading styles become navigation levels on keys 2 and 8. Image descriptions in HTML and XML are read. [F] |
| `$VRAudible` | Audible | yes | yes | yes | `.aax` (and Audible format 4 on S2 and Trek) only, with **no subfolders**. Audible Sync creates the folder and puts a hidden `.SYS` activation file in it. On S2 and Trek that file is **per SD card**. On S3 it is in **internal memory**, but S3 also reads `$VRAudible` on the card. [F] |
| `$VRNotes` | Notes | yes | yes | yes | Recorded by the device, with numbered names. Subfolders were forbidden on S2. S3 allows categories. Not a QUILL target. [F] |
| `$VRInternetRadio` | Radio Recordings | yes | yes | yes | The device's own radio recordings, each file a book. [F] |
| `$VRAudioBkm` | (none) | yes | yes | yes | Audio bookmark recordings. "You should not modify any files within this folder." [F] |
| `$VRLabel.txt` | (file) | yes | yes | yes | Optional spoken label in the card root, at most 50 characters, announced when the card goes in. It is **not** the Windows volume label. [F] |

Rules that apply to all of them:

- **Case and creation.** The names are case-insensitive: "Stream does not require mixed case". The Stream creates the `$VR` folders by itself on any writable card it sees. It "may create other file names or folders beginning with `$VR`", and removing or altering them "could result in unpredictable behavior". Other folders and files can share the card, and the Stream ignores anything outside `$VR` folders. [F]
- **No `$VRSystem`, `$VRNLS` or `$VRBookshare` folders.** None is documented for any model [F, by absence]. NLS BARD and Bookshare books downloaded over Wi-Fi go to **internal memory**, and key 3 moves them to the Talking Books shelf on the card, which is `$VRDTB` [F]. NLS decryption keys live in the firmware and arrive with software updates, so there is no key file to copy for NLS [F]. HumanWare lists **LGK** and **LKF** among supported formats [F], but this research did not establish what they are [U]. Some producers issue **KXO** authorization files, which Companion's Tools menu copies to the card. Their location on the card is [U].
- **Online bookshelves are not card folders.** The S3 and S2 online bookshelves (Podcasts, BARD, Bookshare, DAISY Online, Internet Radio) live in internal memory. The S3 FAQ says "The Stream saves bookmarks and reading position in its internal flash memory, not on the SD card." The second-generation internal memory holds about 2.5 GB when empty (Second Sense) [F]. The S3 internal size was not found [U].
- **USB flash drives.** S2 plays books from a USB flash drive that carries the same `$VR` folders [F]. The S3 guide says only that it cannot *update* from a flash drive. That suggests S3 also reads them [I/U]. QUILL could therefore target a USB stick as well as an SD card.
- **Firmware files.** Update files go in the card root: `.SWU` for S3 and `.UPG` for S2 [F]. QUILL must never delete them.

### 2. Formats, limits and file systems

| | S2 (4.8) | S3 (1.6–1.7) | Trek (2.1) |
|---|---|---|---|
| Talking books | DAISY 2/2.02, NISO Z39.86 2002/2005, NIMAS 1.1, unprotected EPUB 2, LGK; PDTB1 and PDTB2 DRM [F] | DAISY 2/2.02, NISO 2002/2005, unprotected EPUB 2, LGK; PDTB1 and PDTB2 [F] | Same as S2 [F] |
| Audio | AMR-WB+ (.3gp), MP3, MPEG2 (.mp2/.mpg), AAC in .mp4/.m4a/.m4v, OGG Vorbis, WAV ADPCM and PCM, Speex [F]. **No M4B, FLAC or Opus in the spec list.** The S2-era "new Stream" page does list FLAC, so the sources conflict [U]. | AAC (.mp4, .m4a, **.m4b**, .m4v), AMR-WB+, **FLAC**, MPEG2, MP3, OGG Vorbis, **Opus**, Speex, WAV PCM [F] | Like S2, without WAV ADPCM [F] |
| M4B chapters | Not documented [U] | Since **1.6.0**: "M4B files can be navigated by chapters if they are marked up properly" [F] | Not documented [U] |
| Text | bra, brf, DOCX, fb2, html, rtf, SES3, txt, xml, bes, LKF [F]. **No PDF.** EPUB goes on the DAISY shelf. | bra, brf (including bopf and **eBRF**, since 1.6), docx, fb2, html, lkf, **pdf**, rtf, txt, xml [F]. EPUB 2 goes on the DAISY shelf. | Like S2 [F] |
| WMA, EPUB 3, old .doc | Not listed: treat as unsupported [I] | Not listed [I] | Not listed [I] |
| SD card | "up to 32 GB SDHC" [F], so FAT32 with a **4 GB file limit** [I] | SD, SDHC, SDXC "up to 1 TB". exFAT supported ("formatting is not required"), and HumanWare publishes exFAT formatting steps. [F] | up to 32 GB SDHC [F] |
| Path length | 512 characters including the path. A longer path is **silently ignored** at scan time. [F] | Same [F] | Same [F] |
| Sort order | Not stated in the S2 guide | "Folders and files at the same level are always displayed alphabetically" [F]. Whether "10" sorts before "2" is [U]. | Not stated |
| Bit rate and sample rate limits | **Not documented** [U]. The device records MP3 at 44.1 kHz, 64–192 kbps [F]. | **Not documented** [U]. It records MP3 at 44.1 kHz, 32–320 kbps, plus WAV and FLAC [F]. | Not documented [U] |
| Text encoding | Not stated | The device detects the encoding, and there is a "Select encoding" override [F]. UTF-8 behaviour is [U]. | Not stated |
| Name characters | When the S2 copies a book from USB, it replaces `\ / : * < > \| .` in titles with `_` [F]. S3 note names allow "no special character", up to 50 characters [F]. | | |
| Bookmark database | "several thousand" entries. When full it reuses space from the least recently read book. [F] | Same (FAQ) [F] | |

### 3. How the Stream organises, orders and remembers

- **Book identity [F].** On Other Books, the lowest folder is the book. On Podcasts and Text, the file is the book. On Talking Books, the book folder is the book. Use keys 2 and 8 to pick a folder level and 4 and 6 to move within it. Other Books folders "are numbered in the order in which they are found". Holding 4 or 6 skips 10 items (S3).
- **Names over tags [F].** Navigation speaks **folder and file names**. ID3 and MP4 tags are spoken only when Where Am I is pressed twice, and only for MP3 and MP4. So **file names are the user interface** [I]. Tags still matter for Where Am I, for other players, and for M4B chapters.
- **Ordering [I].** Ordering is alphabetical at each level, so QUILL controls order with zero-padded number prefixes (`001 `) or ISO date prefixes (`2026-12-14 `). HumanWare's own FAQ recommends year-month-day prefixes for date order [F].
- **Observed S3 order (1.7.1).** Q1 confirmed lexical-looking order for unpadded numbers and `Episode 1`–`Episode 12`; the zero-padded control sorted numerically. Case and accented-name sequences were also recorded above, but are specific to this one device. Keep zero padding/date prefixes for generated sequences.
- **Where positions live [F].** Positions and bookmarks are kept per book in **internal flash, not on the card**. The card therefore holds no played state that QUILL can read.
- **What happens when files change.** The S3 1.6.0 release note "Bookmarks in podcasts should no longer be lost after moving episodes" [F] suggests a position is keyed to the path [I]. In the S3 1.7.1 field run, adding a file reset the tested Other Books part and podcast episode positions; renaming a part reset its position and lost its bookmark. Treat add/rename as position-loss risks and never overwrite or rename an existing device item. Repeat with a controlled clean-card test before attributing the cause.
- **Podcast playback [F].** A podcast file stops at its end. HumanWare's FAQ says: to play episodes back to back, put them in **one subfolder of Other Books**, where they share one position.
- **Scanning [F].** The Stream scans the card at insertion and at power-on. A file it cannot play is ignored silently: "The Stream ignores invalid content" (Second Sense).

### 4. How the Stream looks to Windows

- **S2 and Trek: USB mass storage [F].** The SD card appears "as a USB drive", but **only if the player is plugged in while off and then switched on**. If it is plugged in while already on, it only charges, and "the computer will not recognize [it] as a USB mass storage drive". The user must use Safely Remove before unplugging. Companion ends at the Safely Remove dialog, where the player is listed as "USB Mass Storage Device".
- **S3: MTP [F].** The USB-C port gives access "to the internal memory and/or the SD card using Media Transfer Protocol". Windows shows two folders, one for internal memory and one for the SD card, and Audible Sync sees it "as a portable device". This means **no drive letter**, so ordinary file APIs, `os.replace` and `shutil.disk_usage` do not work over the cable [I].
- **A card in a card reader [F]** is an ordinary removable drive for every model. HumanWare recommends this route as faster.
- **USB IDs [U].** HumanWare's braille products use USB vendor ID **0x1C71** (brltty). The Stream's own VID and PID, and its MTP friendly name and manufacturer string, are **undocumented** and must be measured on hardware.
- **Volume label [F].** The Stream does not set the Windows volume label, and `$VRLabel.txt` is unrelated to it. Detection must not rely on the label.
- **Recognising a card [I].** The reliable marker is a root holding one or more `$VR*` folders (`$VRDTB`, `$VROtherBooks`, `$VRMusic`, `$VRPodcasts`, `$VRText`, `$VRNotes`), or `$VRLabel.txt`. A brand-new card has none of these until a Stream has seen it.
- **Telling models apart from a card alone [I/U].** Weak hints exist: an `.SWU` or `.UPG` file in the root, a `$VRAudible` folder with a `.SYS` file (S2 and Trek), or exFAT or a card over 32 GB (S3 only). QUILL should ask once and remember the answer per card.

### 5. HumanWare Companion, and the pain points of copying by hand

**What Companion does [F]:**

- It has a separate Transfer window per bookshelf, and copies each selected item into **its own subfolder** of the right bookshelf.
- In the Talking Books and Other Books windows it **unzips** ZIP books ("Include ZIP files").
- It converts **.doc to HTML** (Office 2003 or later) or to TXT.
- It shows space now and space after the operation.
- It asks before replacing.
- It builds M3U playlists and can append to them.
- It writes `$VRLabel.txt`.
- It backs up and restores the card.
- It copies KXO authorization files.
- It updates firmware.
- It prompts for a folder name when copying from a CD.
- Companion 4.2.20 is current. Its English help dates from 2014.

**What Companion does not do:** [I, by absence from its help]

- It does not convert audio.
- It does not number files.
- It does not handle podcast feeds.
- It does not check formats against the model.

**Pain points users report:**

- **Wrong folder, so the files never appear.** The FAQ answers "All text files must be saved in the $VRText reserved folder" [F].
- **Unsupported formats skipped silently** [F, Second Sense].
- **Zipped BARD books copied without unzipping.** Library guides warn "Zipped books will not play" [F, maine.gov].
- **Playlists visible on the computer but not on the reader** [F, Second Sense].
- **Cards over 32 GB not recognised until reformatted** [F, user report].
- **Order broken by unpadded track numbers** [I, generic MP3-player reports, LibriVox wiki].
- **A filled internal memory and corruption** when the device is powered off mid-download (S2) [F].
- **Forgetting to turn the S2 off before plugging in** [F, guide].

## The experience, in listener terms

- **A card or a Stream arrives.** The QUILL app that is open says once: "Victor Reader card found in drive E, labelled 'Mum's books', 12 GB free." That label is the `$VRLabel.txt` text, or the drive name when there is none. A Stream 3 on the cable is announced as "Victor Reader Stream 3 connected, SD card 12 GB free, internal memory 3 GB free". Nothing is said for a card with no `$VR` folders. If the card is blank, QUILL says nothing until somebody uses Send, which then offers "This card has no Victor Reader folders yet. Prepare it for a Victor Reader?"
- **Send to Victor Reader Stream…** is one verb on whatever is selected: episodes, a podcast, a document, a scan, a recording, a book or an album. A short dialog shows the destination as words ("Saved Podcasts, folder 'The Daily', 5 episodes"), what will be converted and why ("2 episodes are Opus; the Stream 2 cannot play Opus, so QUILL makes MP3 copies"), and the space before and after. Enter sends. It never asks which `$VR` folder to use.
- **During the copy**, progress is spoken at the family's normal progress cadence. The copy runs off the UI thread and can be cancelled.
- **At the end**, there is one spoken and brailled summary: "Sent 5 episodes of The Daily to the Victor Reader card: 412 MB, 2 converted to MP3. 11.6 GB free. Card ejected; safe to remove." Eject when done is on by default, with a checkbox to change it.
- **Failures are named, never silent.** For example: "1 episode was not sent: the card is full. 4 were sent." "Drive E went away during the copy; nothing half-copied was left in your bookshelves."

## Shared design (one implementation, family rule 10)

Everything that knows about a Stream lives in wx-free core modules, with one shared dialog. Each app gets a thin adapter that turns its selection into `SendItem`s. **The adapters have no logic of their own.** A test asserts this, as it already does for the hosted-AI adapter.

1. **`quill/core/devices/vr_stream.py`** (wx-free, strict-typed, in mypy scope)
   - `Model` enum: `STREAM2`, `STREAM3`, `TREK`, `UNKNOWN`. Also a `Capabilities` table taken from the format tables above: audio extensions, text extensions, `m4b_chapters`, `exfat`, `max_card_bytes`, `max_file_bytes` (4 GiB on FAT32), `path_limit=512`, `max_depth=8`. Every row cites its source, and `[U]` rows are flagged so the UI can say "not confirmed on this model".
   - `Shelf` enum mapping to folder names: `DTB="$VRDTB"`, `OTHER="$VROtherBooks"`, `MUSIC="$VRMusic"`, `PODCASTS="$VRPodcasts"`, `TEXT="$VRText"`, `AUDIBLE="$VRAudible"`, `RADIO="$VRInternetRadio"`. The never-touch set is `$VRNotes`, `$VRAudioBkm`, `*.SWU`, `*.UPG` and `.SYS` files.
   - `recognise(root) -> CardInfo | None`. Matches `$VR*` folders case-insensitively, reads `$VRLabel.txt` (first 50 characters, tolerant of both UTF-8 and ANSI), gathers model hints, and gets the volume serial for the per-card profile.
   - Naming:
     - `stream_name(title, *, prefix, ext)` builds on `quill/core/safe_filename.py::safe_file_stem`. It adds the S2 copy rule (also replace `.` and `&`-style specials). Keep optional ASCII folding, removing emoji and symbols, on by default until device tests clear Unicode [U]. The S3 run opened most tested text names, but did not speak the emoji name and did not list the accented/emoji audio file.
     - Caps: 80 characters per file name and 60 per folder name.
     - `fits_path_limit()` checks the 512-character budget against the **device-side** path. That path starts at the `$VR` folder, not at `E:\`, so the budget uses device-relative length plus a margin [I].
   - Ordering:
     - `number_prefix(i, total)` zero-pads to at least 3 digits (4 if total > 999).
     - `date_prefix(dt)` gives ISO `YYYY-MM-DD`, plus `HHMM` when two items share a day.
   - `plan_destination(item, model, choices) -> Placement`. This is the single table of where each kind of thing goes (next section).
2. **`quill/core/devices/vr_transfer.py`** (wx-free). A transfer is planned first and then run, the same shape as `quill/core/audio/convert.py`'s `plan_jobs` and `run_conversion_batch`:
   - **Plan.** For each item: source, needs-conversion (and to what `ConversionSpec`), final device path, bytes, tags to write. Totals are checked against free space with a 2 percent margin, and against the 4 GiB FAT32 per-file limit.
   - **Convert** into a local temp folder through the Converter engine (`quill/core/audio/convert.py`, `presets.py`, `formats.py`).
   - **Tag.** Write tags through `quill/core/speech/audio_tags_core.py::write_tags`: title, artist or show, album or book, track number, date. Chapters go through `write_mp3_chapters` or the M4B route in `quill/core/speech/book_file.py`.
   - **Copy safely.** Stage to `<card>\QUILL Transfer\` in the card root. That folder is outside every `$VR` folder, so the Stream should ignore it [F, rule above]. Q9 found a `QUILL Staging` folder and an “If you hear this” file under Other Books; this is a warning not to stage inside a bookshelf. Re-test that the proposed card-root staging and manifest locations stay invisible. Then `os.replace` into place on the same volume, compare sizes, optionally compare a SHA-256 of a re-read, and flush. A small manifest makes interrupted transfers resumable and lets QUILL tidy up next time. This copies the pattern of `quill/core/data_location_copy.py`.
   - **Never overwrite** an existing book. A name clash gets a `(2)` suffix rather than a replacement, because replacing could lose the listener's place [I]. **Never rename** a file already on the card.
   - **Write `QUILL\stream-manifest.json`** in the card root (outside `$VR`) through `write_json_atomic`. It lists what QUILL put where, with the source identity (feed GUID, document path, hash). Sync and "remove what QUILL added" depend on it.
   - Outcome strings (all wording lives here, so every app speaks alike), using `quill/core/action_feedback.py` for success and failure feedback.
   - Error classes inherit `CodedError` (`QUILL-DEVICE-VRSTREAM-*`), which GATE-EC requires.
3. **`quill/platform/windows/removable_watch.py`**. Drive arrival and removal, as a wx-free background poll of `GetLogicalDrives` every 2 seconds on `QuillTaskManager`. That is simpler to test than hooking `WM_DEVICECHANGE` in every frame. Results go to the UI through `wx.CallAfter`. Free space and drive descriptions reuse `quill/core/volume_info.py` (`probe_volume`, `format_capacity`, `describe_volume`). It also gains `eject(drive)`, using `CM_Request_Device_EjectW` on the volume's parent device, falling back to the Shell "Eject" verb through pywin32.
4. **`quill/platform/windows/wpd_device.py`** (phase 5). Windows Portable Devices through `comtypes` (already a dependency, via `quill/platform/windows/comtypes_setup.py`). It enumerates devices whose manufacturer is HumanWare [U], lists storages (internal and SD), reads free space (`WPD_STORAGE_FREE_SPACE_IN_BYTES`), and copies with WPD object creation, or the Shell `IFileOperation` into the device's shell folder. There is no atomic rename over MTP. The fallback is to copy under the final name and then verify by size [I].
5. **`quill/ui/send_to_vr_stream.py`**. One dialog for every app:
   - It goes through `_show_modal_dialog` or the app's equivalent.
   - The Close button is bound with `bind_close_button`.
   - Each control's help is inline `SetHelpText` (the F1 gates).
   - No duplicate access keys (GATE-14).
   - Sizes go through `dip()`.
   - Announcements go through the announcement service, so braille parity holds (GATE-BRAILLE). It announces only outcomes and background arrivals, never focus or titles (GATE-13).
   - It must be reachable from an entry point (GATE-REACH).
   - There is **no network egress**, so there is no audit row.
6. **Per-card profile.** This is a small store keyed by volume serial, written with `write_json_atomic`. It records the model (asked once: "Which player is this card for? Stream 2nd generation / Stream 3 / Trek"), a friendly name, keep-N choices for each podcast, and "eject when done". A new setting goes through the settings-vocabulary gate and the settings-doc gate.

## Where each kind of content goes (the `plan_destination` table)

| Content (app) | Stream 3 | Stream 2 / Trek | Naming |
|---|---|---|---|
| Podcast episodes (Cast) | `$VRPodcasts\podcasts\<Show>\` is the path the tested S3 itself used when saving a podcast to SD. Every episode is its own book. | `$VRPodcasts\<Show>\` is shown in S2 documentation; Trek still needs confirmation. | Date-prefixed filenames sort oldest-to-newest alphabetically. Verify the S2/Trek path on device. Tags: TIT2 is the episode title, TALB the show, TDRC the date. |
| "Play straight through" choice (Cast) | `$VROtherBooks\Podcasts\<Show>\`, one position for the whole run | Same | `001 2026-12-14 Title.mp3` |
| Radio recordings (Radio) | `$VRPodcasts\Radio Recordings\<Station>\` by default. One tested Radio Recordings file was listed and played on S3; confirm that QUILL-created files are accepted before targeting `$VRInternetRadio`. | Same pending a device test. | `2026-12-14 1900 Programme.mp3` |
| Capture recordings (Capture) | `$VRPodcasts\Recordings\` | Same | Date and time prefix plus title |
| Studio / Converter audiobook | Keep the documented M4B-with-chapters target, but do not claim chapter navigation until a correctly marked M4B is tested. The tested iPod/MP4, Nero-only and QuickTime-only variants did not navigate by chapter. | Use the MP3-folder option as the cautious fallback; validate MP3 chapterization separately. | Zero-padded numbers and chapter titles. TRCK `n/total`. |
| Full-audio DAISY (Studio, later) | `$VRDTB\<Title>\` (DAISY 2.02, ncc + smil + mp3) | Same. This is the best chapter navigation on every model. | ncc title from the book |
| Documents (QUILL, QUILL Lite) | DOCX, HTML, TXT, RTF, BRF/eBRF and PDF are copied as they are, into `$VRText\` (or a chosen subfolder). Markdown, ODT, EPUB 3, .doc, PPTX and XLSX are converted to **HTML with real `<h1>`–`<h6>`**, because headings become 2/8 navigation [F]. Option: a **DAISY 2.02 text-only book** into `$VRDTB\<Title>\` through `quill/io/daisy.py::write_daisy_textonly`. The tested HTML and XHTML headings (levels 1-3) navigated; image descriptions were read. | Same, except **PDF is converted to HTML**, because S2 has no PDF. eBRF goes to BRF. | Document title. UTF-8 HTML with `<meta charset>`. Test app-generated output, not only fixture files. |
| EPUB 2 (any) | `$VRDTB\` root (single-file book) [F] | Same | |
| EPUB 3 | Convert to HTML in `$VRText`, or to DAISY text-only [I] | Same | |
| Scan results (Scan) | Text goes out as HTML (headings kept) to `$VRText\Scans\`. A searchable PDF can go as PDF on S3. The S3 HTML heading/image observations support this choice, but Scan output still needs its own test. | HTML only | Date plus first-line title |
| Music (Player, Radio local media) | `$VRMusic\<Artist>\<Album>\01 Title.mp3`. Playlists are written as `.m3u` in the `$VRMusic` root, using `quill/core/radio/local_media_files.py::export_m3u`. UTF-8 M3U with and without BOM both passed on S3; relative-path variants did not consistently include Café. Validate the exact exported playlist before relying on it. | Same, unverified on device | Track-number prefix |
| BARD / Bookshare / DAISY zip (any app with a file picker, Library) | Unzip with the zip-bomb guard (`quill/core/safe_archive.py`) to `$VRDTB\<Title>\`. Never copy the .zip itself. | Same | Book title from the ncc/opf |
| Audible `.aax` | `$VRAudible\` root only. Warn when the device or card has never been activated (no `.SYS` file found; on S3 activation is internal, so do not warn) [I]. | `$VRAudible\` on an **activated card** (`.SYS` present) | File name kept |

**Conversion policy.**

- Pass the file through untouched when the model plays it.
- When the model does not, convert with the Converter engine to **MP3 CBR at 44.1 kHz**. Speech uses 64 kbps mono (the `voice_memo` or `podcast` presets). Music uses 192 kbps stereo (`mp3_192`). This matches the device's own recording settings [F]. The real limits are [U].
- For the tested S3 1.7.1, the reported MP3 profiles, AAC M4A/M4B, FLAC, Ogg Vorbis and WAV played; Opus was not listed, WMA sounded garbled, and Apple Lossless M4A was silent. Until reproduced, plan an MP3 conversion fallback for Opus, WMA and ALAC on S3 despite extension-level documentation; do not infer codec support from `.m4a` alone. Keep FLAC passthrough for S3 as a tested observation.
- Convert WMA, FLAC and Opus on S2 and Trek only as the conservative fallback while their real-device support remains unresolved; do not encode the S3 results into those models' capabilities. Revisit thresholds with device tests.

## App by app

- **QUILL Cast.** "Send to Victor Reader Stream…" works on selected episodes, a whole show, or a playlist or queue. Episodes that are not downloaded yet use the existing "Preparing audio file for export" wait (`quill/core/podcasts/audio_export.py`). The audio file comes from `quill/core/podcasts/episode_audio_copy.py`. The show-and-episode naming extends `audio_export.suggested_filename`.
  - On S3, place saved podcasts under `$VRPodcasts\podcasts\<Show>` to match the path the device itself wrote. Keep date-prefixed filenames for order; do not rely on unpadded episode numbers.
  - Add a manual regression: play episode 003 partway, save a bookmark, add episode 006, then check resume; repeat separately by renaming Part 03. The field run lost position after adding and lost position/bookmark after renaming. Confirm no existing device files are overwritten or renamed; warn that Stream resume state may reset after library changes until retesting proves otherwise.
  - Test the published Cast 24 kHz mono VBR output on-device; this run listed and played it. Do not equate that result with support for every VBR/codec.
- **Cast's Copy Files** (the clipboard file-list command, on main since 15 December 2026) stays the generic "hand these files to Explorer or email" verb. It does not rename and cannot know the destination. Send to Victor Reader Stream is the verb that makes **pasting into a `$VR` folder unnecessary**: it picks the shelf, names, numbers, tags and converts. When a Stream card is present, Copy Files' success sentence can add one clause: "A Victor Reader card is in drive E; Send to Victor Reader Stream files them for you." This needs a review against GATE-13 chattiness. Both commands share `vr_stream.stream_name()`, so a name is never computed twice.
- **QUILL editor.** The command goes in the File menu next to Export. The shared command and core are reached through one small adapter; the chord follows the family rules (a key or a written reason, rule 8 or 9). Add a device test to QUILL's manual plan: send QUILL's actual HTML/text export to `$VRText`; verify it appears, opens, navigates headings 1-3, and reads image descriptions. The Stream V3 fixture passed for HTML/XHTML headings and image descriptions, and Word headings; test QUILL-generated output separately. Include UTF-8 with/without BOM and UTF-16 (passed on the fixture), and Windows-1252 (known errors; confirm `cafe`/`Café`). Keep the DAISY 2.02 text-only export as an option, but test its generated output on hardware.
- **QUILL Lite.** Make the same File-menu command and run the same Stream V3 acceptance cases against Lite's own generated HTML/text and DAISY output. Keep Lite at parity with QUILL in the same change; use its own thin adapter to the shared core, not a second implementation. Apply the same encoding and heading/image checks described for QUILL.
- **Scan.** Add "Send to Victor Reader Stream" on the result. Test generated HTML with headings under `$VRText\Scans\`; optionally test PDF only on S3. The current HTML/XHTML result supports the format choice but did not test Scan's own output.
- **Studio.** Add a "Victor Reader Stream" target in book export (M4B or MP3 folder by model). Test its generated M4B and MP3 chapterization on the S3: the tested MP4/iPod, Nero-only and QuickTime-only chapter files did not navigate by chapter. Do not claim chapter navigation until a correctly marked M4B or MP3 chapter set passes.
- **Converter.** Add a per-model "Victor Reader Stream" preset. Test formats it actually offers using 128 kbps stereo/44.1 kHz MP3 as a known passing baseline; test FLAC passthrough and MP3 fallback for Opus, WMA and Apple Lossless M4A on S3. Keep the model differences and codec-level result, rather than relying on filename extensions, in the test record.
- **Radio.** Add Send to Stream on recordings in the recordings list. One Radio Recordings file was listed and played in this run; test a QUILL-created recording and record format and path before selecting `$VRInternetRadio` as a supported destination.
- **Player.** Add Send to Stream on albums and books. Use the same audio-format matrix and playlist corpus. For M3U, test UTF-8 with and without BOM (both showed all tracks and played Café); do not rely on the tested relative-path, no-header, absolute-drive-letter or root-relative variants, which omitted track 4. A `.m3u8` file was not listed. Verify the exact `export_m3u` output and track order on the device.
- **Capture.** Add Send to Stream on a finished recording and test its generated audio like Radio; this report did not test Capture output.

## Sync (later phases)

- **"Keep on my Stream"** for a podcast in Cast: the newest N unplayed episodes. When a card is detected, QUILL adds new episodes and offers to remove from the card the episodes that **QUILL put there** (per the manifest) and that are either finished **in Cast** or no longer among the newest N. It only removes after the listener confirms, using the shared delete-confirmation wording.
- **Played state on the Stream itself cannot be read from the card.** Positions live in internal flash [F]. Whether the S3 internal memory exposes a readable bookmark store over MTP is a research spike [U]. Until then, "played" means played in Cast, or older than N.
- **Per-device profile:** model, label, keep-N per show, preferred shelf for podcasts (Podcasts or Other Books), eject-when-done, and an optional auto-offer on insertion ("Send 3 new episodes of The Daily?"). The auto-offer is off by default.

## Risks and unknowns that need a real device

1. **Partly resolved on S3 1.7.1:** unpadded numbers sort lexically in the tested sets; zero-padding worked. The exact case/accent sequences are recorded above. Confirm on other firmware/models and repeat before making a universal sort claim.
2. **Partly resolved on S3 1.7.1:** the tested add and rename operations reset positions; rename also lost a bookmark. Repeat on a clean card to isolate whether add, rescan, or test setup caused the loss. S2/Trek remain untested.
3. Do S2 and Trek play FLAC (sources conflict), M4B, Opus or VBR MP3? What are their rate limits? On S3, the field report lists Opus as not listed and reports WMA garbled and ALAC silent despite the M4A extension; reproduce before freezing capability decisions.
4. **Not resolved:** the S3 iPod/MP4, Nero-only and QuickTime-only chapter variants did not navigate by chapter. Test a properly marked M4B and the suggested MP3 chapterization.
5. **Partly resolved on S3:** UTF-8 M3U with/without BOM both passed all tracks, including Café; `.m3u8` was not listed. Several other tested playlist forms omitted track 4. Confirm exact encoding/path/header combination and whether ordering reverses.
6. **Partly resolved on S3:** most tested text names opened and were spoken correctly, but emoji was not spoken and an accented/emoji audio file was not listed. Long path cases A/B/C were unanswered; verify the 512-character limit and filename handling.
7. **Partly resolved on S3:** File Explorer showed `Stream V3`, `Internal Storage` and `SD card`; no bookmark files were seen and the bookmark did not remain. Device IDs, manufacturer, copy speed and rescan-without-restart remain unknown; `device-info.txt` was not supplied.
8. S2 and Trek mass storage: the VID and PID and drive description, so QUILL can say "Stream 2 connected" instead of only "card".
9. **Partly resolved:** Q9 found a `QUILL Staging` folder inside Other Books; this does not establish whether the proposed card-root `QUILL Transfer` and `QUILL` manifest remain invisible. Test those exact root paths and never stage inside a shelf.
10. **Resolved for S3:** the device's own podcast save path was `Stream V3\2- sd card\$VRPodcasts\podcasts\AppleVis Podcast`; use `$VRPodcasts\podcasts\<Feed>` for S3. S2/Trek paths remain unverified.
11. **Needs reconciliation:** the tested S3 could not access media on the exFAT card, despite HumanWare's published S3 exFAT support. Verify card format/recognition; do not format a user's card or claim support from this one test. S2/Trek exFAT behavior and FAT32 4 GiB handling remain untested.
12. **Partly resolved:** UTF-8 with and without BOM and UTF-16 passed; Windows-1252 had word errors. Clarify `cafe`/`Café` on repeat.
13. **Partly resolved:** HTML and XHTML heading levels 1-3 navigated and image descriptions were read; Word headings navigated. Test the HTML generated by QUILL and QUILL Lite themselves.
14. **Partly resolved:** one Radio Recordings file was listed and played. Confirm a QUILL-created recording is accepted before selecting that shelf as a destination.
15. The S3 1.7 change log (no English release notes for 1.7 were published) might change any of these.

## Test plan

- **Unit tests (core, no device).** All run against a fake card in `tmp_path`.
  - Recognition: case-insensitive matching, the label file (UTF-8, ANSI, and over 50 characters), blank cards.
  - `plan_destination` across the content and model matrix.
  - Naming: reserved names, S2 specials, the 512-character device path, ASCII folding, collision suffixes.
  - Ordering: a simulated alphabetical sort must reproduce the intended order for 9, 99, 999 and 1000 items.
  - Space and 4 GiB checks.
  - Conversion decisions per model (the capability table is frozen, so a change is deliberate).
  - The manifest round trip.
  - Resume after a simulated pull-out mid-copy: no partial file under `$VR`, staging cleaned up.
  - Never overwriting or renaming an existing book.
  - The never-touch set (`$VRNotes`, `$VRAudioBkm`, `.SWU`, `.UPG`, `.SYS`).
  - Zip-bomb and nested-folder BARD zips.
- **Adapter tests.** Each app's command calls the shared core. A test asserts the adapters hold no naming or format logic. Handler coverage is in place for QUILL Lite (GATE-LITE-COVER). Menu accelerators, F1 help, GATE-REACH and the dialog inventory all apply.
- **Platform tests.** The drive-poll diff logic uses a fake drive list. Eject runs through a fake. WPD runs through a comtypes fake. Anything touching a real device is marked `machine_global` and skipped without hardware.
- **Device matrix (manual, recorded in `docs/qa/`).** The volunteer tester's S3 1.7.1 run is an initial partial result, not a complete sign-off. Repeat remaining S3 cases on a clean test card, then test S2 on 4.8.15 and Trek if available. Each run uses a sort-order folder, format zoo, M4B/MP3 chapter variants, M3U variants, Unicode names, root-level and in-shelf staging checks, and controlled position tests (play midway, bookmark, add one file, reinsert/check; restore and separately rename). Screen-reader checks with NVDA and JAWS cover detection, dialog and summary plus braille output.

## Phases (smallest valuable first)

- **Phase 0, device spike (partially complete; remaining checks need hardware).** The volunteer tester's S3 1.7.1 run settles initial ordering, encoding, several formats, the S3 podcast path, and basic Radio Recordings playback. Finish unresolved S3 cases (Q3 repeat, long paths, MTP rescan/device-info, position sequence, exFAT discrepancy, properly marked chapters and app-generated files). S2/Trek checks require those devices. Record VIDs/PIDs and MTP names before using device-specific auto-detection.
- **Phase 1, Cast to an SD card in a reader or tested Stream V3.** This adds the core `vr_stream` and `vr_transfer` modules, drive polling and recognition, the arrival announcement, the shared dialog, the S3 podcast placement (`$VRPodcasts\podcasts\<Show>`), tested format passthrough and MP3 fallback, space check, safe copy, eject and spoken summary. Do not claim S2/Trek compatibility until their device matrix is run. **Apps: Cast.**
- **Phase 2, documents.** `$VRText` with HTML conversion and the optional DAISY text-only book, plus the "Prepare this card" command and `$VRLabel.txt` editing. **Apps: QUILL and QUILL Lite (same change), Scan.**
- **Phase 3, books, recordings and music.** M4B or MP3 folders by model, zip-book install to `$VRDTB`, music with M3U playlists, Audible copy. **Apps: Studio, Converter, Radio, Capture, Player.**
- **Phase 4, sync.** Per-card profiles, "Keep on my Stream" newest-N in Cast, removal of QUILL-added finished episodes, the optional offer on insertion. **Apps: Cast first, then Radio's scheduled recordings.**
- **Phase 5, Stream 3 over the cable.** WPD/MTP detection and copy, an internal-memory target, investigation of on-device played state, and a full-audio DAISY 2.02 build from Studio for chapter navigation on every model. **Apps: all of the above, through the same core.**

## Reuse points in the repository

| Need | Existing code |
|---|---|
| File names from untrusted titles | `quill/core/safe_filename.py` (`safe_file_stem`, `AUDIO_SUFFIXES`, `short_discriminator`) |
| Podcast name pattern and export wait states | `quill/core/podcasts/audio_export.py` |
| Getting an episode's audio file | `quill/core/podcasts/episode_audio_copy.py` |
| Drive kind, free space and capacity wording | `quill/core/volume_info.py` |
| Audio conversion engine and presets | `quill/core/audio/convert.py`, `presets.py`, `formats.py`, `convert_runner.py` |
| Chapter splitting and joining | `quill/core/audio/assemble.py` (`plan_chapter_split`, `run_join`, `safe_file_title`), `quill/core/audio/chapter_plan.py` |
| Chaptered MP3/M4B books | `quill/core/speech/audiobook.py`, `quill/core/speech/book_file.py` |
| Tags and MP3 chapters | `quill/core/speech/audio_tags_core.py` (`write_tags`, `write_mp3_chapters`); mutagen is the optional `mp3` extra in `pyproject.toml` |
| M3U writing | `quill/core/radio/local_media_files.py::export_m3u` (relative paths); `quill/core/radio/playlist_export.py` |
| DAISY 2.02 text-only book | `quill/io/daisy.py::write_daisy_textonly`, whose docstring already names the Victor Reader Stream |
| DAISY navigation parsing (reading titles from an ncc/ncx) | `quill/core/media/daisy.py` |
| Safe zip extraction | `quill/core/safe_archive.py` |
| Copy, verify and resume pattern | `quill/core/data_location_copy.py`; atomic JSON through `quill/core/storage.write_json_atomic` |
| Feedback wording channel | `quill/core/action_feedback.py` |
| COM / WPD access | `comtypes` and `pywin32` (both declared), `quill/platform/windows/comtypes_setup.py` |
| Scan text export | `quill/apps/scan_text_export.py` |
| BARD catalogue (titles only) | `quill/core/library/bard.py` |

No existing code detects removable-drive arrival, ejects a drive, or talks to a portable (MTP) device. Those are new, and they belong in `quill/platform/windows/`.
