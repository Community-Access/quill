# Privacy Statement

This statement covers QUILL and every app in the QuillVille family: QUILL Lite, Quill Radio, QUILL Cast, QUILL Studio, Quill Weather, Quill Inkwell, Quill Converter, QUILL Transcribe, QUILL Scan, QUILL Capture, QuillBeacon, Quill Media Player and QUILL Social. Where it says QUILL, it means all of them unless it names one.

## Core privacy commitments

1. QUILL is local-first by design. Your documents stay on your computer; nothing you write, dictate or record is sent anywhere unless you choose an action that sends it.
2. QUILL saves Ask Quill writing sessions on your computer only, in the ai-sessions folder of its data folder, so you can resume and branch them. QUILL never sends those files anywhere, and deleting them removes the sessions.
3. **QUILL contains no tracking, analytics or advertising, and nothing reports that you installed it, opened it, or what you did in it.** The one exception is QUILL's free AI service, which is off until you turn it on: connecting a computer to it creates an account with no name on it (a device token, shown to you as a Support ID), and the service records how many requests that account makes, how big they were, which features you used and what they cost. It never records what you wrote or what came back. See "QUILL's free AI service" below.
4. QUILL does not store document content in API-key storage or credential vault records.
5. A few features do contact the internet before you press anything, and they are listed under "Network requests you did not press a button for" below. QUILL used to claim here that it sent no network request without explicit user action; that was not true of every app in the family, and an unverifiable promise is worth less than an accurate list.

## Network requests you did not press a button for

Every one of these can be switched off. In QUILL itself, Safe Mode (`--safe-mode`)
turns all of them off. In the other apps Safe Mode turns off everything except
an automatic update check where that app provides one; that check still runs on
its own schedule.

| What | Where it goes | Default | Switch |
|---|---|---|---|
| App update check, at most once a day at launch (QUILL, QUILL Lite, Quill Radio, QUILL Cast and QUILL Studio) | `community-access.github.io` (a signed list of releases), falling back to `api.github.com`. The request carries a generic User-Agent and no version, account or machine detail. On the Beta and Dev release channels, an update it finds is also downloaded in the background; it is never installed without asking | On by default in those five apps | In each app's Preferences; for example *Check for updates on startup* in QUILL and *Look for updates when QUILL Lite starts* in QUILL Lite |
| Quill Radio's station-catalogue refresh | `radio-browser.info` and the Icecast directory (`dir.xiph.org`) -- refreshes the local catalogue when the copy on disk is over six hours old, at launch and then daily. The built-in SomaFM source is retired in the unreleased shared code; previously published versions may differ | On | *Keep a local station catalogue* and *Check for station catalogue updates when Quill Radio starts* |
| Quill Radio's community play count | `radio-browser.info` -- when you play one of that directory's own stations, tells it so; sends the station's id and nothing about you | On | *Share play counts with the RadioBrowser directory* |
| Quill Radio's now-playing title | The station you are already listening to -- re-reads the current track title every 30 seconds. No third party is involved | On while playing | Stops with playback |
| Quill Radio's stream recovery | The failing station's own website, plus its provider's public address service -- only after a stream fails to play, once per station per session | On | *Recover failed streams from the station's website* |
| Quill Weather's alert watch | `api.weather.gov` -- checks the alerts for your saved locations every 10 minutes, and every minute while an alert is active; it keeps running in the tray after the window closes | On in the Quill Weather app once you add a location (off in the editor's weather features) | *Start Monitoring* / *Stop Monitoring* |
| QUILL Social's timelines and feeds | Each account's own server (Mastodon, Bluesky) at launch, and each RSS feed you follow, by default every 15 minutes; posts you scheduled are published at their time | On for the accounts and feeds you added | Remove the account or feed. QUILL Social has no Safe Mode, and its RSS requests name the app and its version in the User-Agent |
| Quill Radio's new-video check | `youtube.com` -- for each channel you asked to be told about, reads its five newest uploads on the podcast refresh schedule; sends nothing about you unless you turned on the browser sign-in | Off (per channel) | *Notify Me About New Videos* on the channel |

Quill Weather, Quill Inkwell, Quill Converter, Quill Media Player, QUILL
Transcribe and QUILL Capture do not check for app updates automatically at launch. They check
only when you choose **Help > Check for Updates**. QuillBeacon and QUILL Scan have
no in-app update check.

Everything else -- every directory search, every AI request, every file
transfer, every podcast feed -- happens because you asked for it, or because
you set a schedule yourself. Those schedules are all off until you set them:
checking podcasts for new episodes, downloading new episodes automatically,
and Quill Radio's resume-on-launch. Opening a window can also fetch what it
shows: Quill Radio's Browse Stations loads its directories, Weather Now
refreshes the forecast, and the free AI windows ask the service for your
remaining allowance.

Every outbound call site in the apps built from the `quill` package -- every app
except QUILL Social, which has its own code base -- is inventoried in a build gate
(`quill/tools/network_egress_audit.py`): a new network call that is not
reviewed and listed fails the build. That is the mechanism this statement rests
on, rather than a promise to be careful.

## AI interaction data

### QUILL's free AI service

The free AI help in QUILL, QUILL Lite and the other apps with an AI menu is off until you turn it on and agree to
what it sends. When you use it, the passage you ask about (or a few excerpts
QUILL picks on your computer, or only your question) goes over an encrypted
connection to QUILL's own service at `ai.community-access.org`, and from there
to OpenAI, which writes the answer. Connecting a computer creates an account
with no name on it; its token is kept in Windows Credential Manager. The service
keeps how many requests the account made, how big they were, which features
were used and what they cost, and nothing else: not what you wrote, not what
came back, not your name or email address. What OpenAI keeps is set by OpenAI's
own terms. If you use your own AI provider account instead, QUILL's service is
never involved.

### Other AI providers

When you use cloud AI providers, the prompt content you choose to send is transmitted to that provider. Provider-side storage, retention, and policy behavior are controlled by that provider's terms and settings, not QUILL.

QUILL saves Ask Quill writing sessions on your computer (see above); it does not save Writing Assistant interaction transcripts by default. If you explicitly copy output into a document, that content is then part of your document and saved according to your normal file and backup workflow.

## Dictation

Dictation in QUILL and QUILL Lite recognises your speech on your own computer.
The microphone opens only while dictation is on, or, if you switched on the
wake phrase, while QUILL is the window in front. No recording is kept, and
nothing is sent anywhere unless you choose a cloud speech engine: OpenAI with
your own key (below), or one of the providers on the Speech Providers page
(for example Azure, Google, Amazon, Deepgram, AssemblyAI, Speechmatics,
ElevenLabs, Gladia, Rev.ai, Groq, Mistral and IBM). Each asks first, the answer
is No unless you choose Yes, and all of them are refused in Safe Mode.

**OpenAI dictation, with your own key** (added October 2026). If you save your
own OpenAI key in Use My Own AI Key and then choose OpenAI as the dictation
speech engine, QUILL first asks, in plain words, whether your speech may be
sent; the answer is No unless you choose Yes, and you can take it back in More
Dictation Settings at any time. While dictation is on with that engine:

- each phrase you speak is sent to OpenAI (`api.openai.com`) over an encrypted,
  certificate-checked connection, and the words come back. Silence is not sent:
  only the speech QUILL's voice detector heard;
- the words in your My Words and Phrases list go with it, as words to expect,
  along with the dictation language;
- your key travels only in the request's authorization header. It is never
  logged, and QUILL's diagnostic bundles scrub anything that looks like a key;
- nothing goes through QUILL's servers, QUILL keeps no copy of the audio, and
  OpenAI bills your own account. What OpenAI keeps, and for how long, is set by
  OpenAI's own terms (openai.com/policies).

When More Dictation Settings opens on a computer with an OpenAI key saved,
QUILL asks OpenAI which speech models your key can use. That request sends
your key and nothing else. QUILL's free hosted AI is never used for dictation.
OpenAI dictation is refused in Safe Mode.

**Transcribe a Recording** (Shift+F5) suggests a model on this computer.
You can choose Google Gemini, OpenAI or Microsoft Azure with your own key.
Opening the model list can ask OpenAI which models your saved key can
access. This sends no audio. In Set Up Cloud Transcription, Test asks
before sending three seconds of generated silence with your key. This
may cost money. It does not approve any recordings.

Each recording requires a separate Yes. QUILL sends the audio over HTTPS
to the chosen provider, with the language and any requested speaker
options. Up to 1,000 entries from My Words and Phrases may go to Google,
200 to Microsoft MAI or 100 to OpenAI. Microsoft Fast gets no vocabulary.
OpenAI receives about a minute of speech per request. Google may receive
overlapping segments for speaker labels. Microsoft receives the file at
the selected Azure Speech resource. Your provider's terms apply. On
Google's free tier, people may review recordings and transcripts for
product improvement. Choose a local model for private material.

The local queue keeps the source path, job options, vocabulary hints,
a record of the approval and the result location. QUILL saves completed
transcripts locally. A companion .quill-transcript.json file in the same
directory can contain the spoken words, source phrase times and names.
Changing a speaker in an imported transcript also creates a local companion
beside that file. For fetched captions a local edited copy stays under
transcript-edits, identified by a hash. It is readable text. Deleting a
record from Progress leaves the saved files in place. Delete both the
original and any companion if you intend to remove the transcript.
For downloaded episodes, Cast also keeps a searchable transcript, a timed
copy and local edits. A chapter has a separate copy. If you start the
optional speaker and summary task, the selected AI receives transcript
words and speaker labels. This task does not include the recording. Read
the proposal before applying it. A WordPress audio or video transcript uses
a temporary local copy of the selected media. Publishing media or text to
your site is a separate step.

The offline Watch Folder action keeps audio on the computer. The
**Transcribe audio (OpenAI)** action sends speech from each matching file
to OpenAI in short pieces after you allow it for the profile. The **Then
make** step can send the resulting transcript words to your chosen AI.
Read **AI consent details** before allowing the transfers. Changing the
folder, filters or requested action clears the agreement. A transcription
extension uses a host-controlled adapter only with permission for the
request. Saving a key alone does not approve audio transfers.

Speech Providers stores the Deepgram key for live dictation. Choosing
**Save** with a blank Key field can offer to move a key from the old AI Hub
store. QUILL verifies the copy before removing the matching old entry. It
does not use Deepgram to label speakers in local recordings.

The cloud setup file holds the Azure region or
approved endpoint and disabled services. It contains no API keys.
An interrupted job can resume after restart. Retry asks again. Safe Mode
blocks cloud setup and uploads.

**Tidy Dictated Text** sends the passage you choose, and your My Dictation
Instructions if you wrote any, to the AI service you use with your own key or
ChatGPT subscription, only when you press it.

## Key and credential handling

Installed copies keep API keys and sign-in tokens in Windows Credential Manager. Portable copies keep them in a DPAPI-encrypted `keys.enc` file in the portable folder, so they travel with it and can only be read by your Windows account. A key can also come from an environment variable you set yourself. If an installed copy cannot reach Credential Manager, the key is not saved at all; QUILL does not fall back to another store.

QUILL does not store API keys in plaintext.

## Local files QUILL may create

QUILL may create local settings and state files under your app data directory (for example `%APPDATA%\Quill\...`), including:

- editor and application settings
- onboarding state
- feature and UI preferences
- optional encrypted secret metadata

These files are local to your machine and are not uploaded by default.

### Developer Console history

If you use the QUILL Developer Console (QDC), each command you run is appended to `console\history.jsonl` in the app-data directory (up to 500 entries; oldest are removed first). Entries are passed through QUILL's redaction layer before being written, so API keys and tokens that match known patterns (GitHub PATs, OpenAI keys, AWS access keys, Slack tokens, and long alphanumeric tokens) are replaced with `[TOKEN]`, web tokens (JWTs) with `[JWT]`, and a user name and password written into a web address are removed.

If you believe sensitive data was stored before the redaction layer was active, you can delete the `history.jsonl` file from the app-data directory manually.

### GitHub temporary files

When you open a file from a GitHub repository using **File > Open from Remote** (GitHub Repository or GitHub File URL), QUILL downloads the file into a `github-temp` subdirectory of the app-data folder. When you exit QUILL, it deletes every file there that is not still open in a tab. The directory is local to your machine and is not shared or uploaded.

### Working copies of remote files

When you open a file over SSH or from a remote site, QUILL edits a copy of it on this computer: in an `ssh-temp` subdirectory of the app-data folder for SSH, and in your temporary folder for remote sites. QUILL deletes the copy when you close its tab, and at the latest when you exit QUILL. The one exception is a copy holding a save that never reached the server. QUILL keeps that copy, and tells you where it is, so your changes are not lost; delete it yourself once you no longer need it.

### Read Document in Browser (experimental)

The optional **Read Document in Browser** feature (off by default, under **Settings > Experimental**) writes a self-contained reader page containing your document text to a `browser-reader` subdirectory of the app-data folder and opens it in your web browser. QUILL itself makes no network request for this feature, and the page is deleted when you close QUILL so no plaintext copy is left behind.

Be aware that the browser's speech voices are not all local. On-device voices (labelled "on this device" in the page's voice picker) synthesize speech locally. The browser's "Online (Natural)" voices synthesize in the voice vendor's cloud (for example, Microsoft Edge's online voices), which means selecting one sends the text being read to that service. Choose an on-device voice to keep everything local.

## YouTube in Quill Radio

Quill Radio uses YouTube API Services. By using its YouTube features you agree to the [YouTube Terms of Service](https://www.youtube.com/t/terms), and the [Google Privacy Policy](https://policies.google.com/privacy) applies to what Google does with your data.

**Without signing in.** Playing, searching, reading comments and reading live chat talk to YouTube directly, the way a web browser does. QUILL sends nothing about you beyond what any visitor to YouTube sends.

**Skip Sponsor Segments** (off until you turn it on) asks the community SponsorBlock service (`sponsor.ajay.app`) which parts of a video are sponsored. It sends only the first four characters of a scrambled (hashed) form of the video's id, so SponsorBlock cannot tell which video you are watching.

**Using your browser's YouTube sign-in** (off until you turn it on in Preferences). Quill Radio reads your browser's YouTube sign-in on your own computer each time it asks YouTube for something, so YouTube treats the request as coming from you. QUILL never sees your password. It saves only which browser you chose, or the location of a cookies.txt file, and never the sign-in itself. Sign-in data is removed from QUILL's logs and problem reports.

**Connect YouTube Account** (the official Google sign-in, when it is available). You sign in on Google's own page in your browser. QUILL asks Google for permission to read the channels and playlists you follow, and only if you then use a feature that needs it, to post comments, replies and live chat messages you write, to subscribe or unsubscribe, to rate videos, and to add videos to your playlists. QUILL does these things only when you press the button for them. The permission Google gives QUILL is kept in Windows' secure credential store, never in QUILL's own files and never on any server. QUILL has no servers that receive your data, and what it reads from YouTube stays on your computer. Disconnect YouTube Account forgets the sign-in on your computer and also removes QUILL's access at Google. You can also remove QUILL's access at any time from your Google account at <https://myaccount.google.com/permissions>.

QUILL's use of information received from Google APIs adheres to the [Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy), including the Limited Use requirements.

## Suggest My Location in Quill Weather

Quill Weather 3.0.3 can offer the town your internet connection appears to come
from, as a place you can add or ignore. It looks this up only when you press
**Suggest My Location** in Add Weather Location, and the first time it asks
first. It asks `ipapi.co`, and `ipwho.is` only if the first does not answer.
Those services see your internet address, as any website does; nothing else is
sent. Quill Weather reads only the town, region, country and coordinates from
the answer, never stores or logs your internet address, and keeps nothing at all
unless you add the place. With a VPN the answer is wherever the VPN is. Safe
Mode sends nothing.

## QUILL Scan

QUILL Scan reads pages on your computer. Scanning, the camera, page checks,
barcodes and QR codes, and every included reading model work offline: none of
them sends a page, a picture or its text anywhere. Scan has no update check.
It reaches the internet only for the things below, and each one asks first or
starts only when you choose it.

- **Optional downloads, after a question.** Extra reading models (from the
  address shown before you agree), the Tesseract installer (from UB Mannheim)
  and the small face-finding model for Face in View (from `huggingface.co`) are
  fetched only after you agree. The question names the source and the size.
  Nothing about you or your pages is sent to fetch them.
- **AI, only when you ask.** The AI menu is off until you choose an AI. Before
  anything goes, Scan says what will be sent and to whom: the page's text for
  Ask, the compared readings for Compare OCR Results with AI, or a picture of
  the page for Ask About This Page, Suggest alt text, Picture Maker and Revise
  this copy. Check AI Description sends one small sample picture of Scan's own.
  The picture is a new file with no hidden details, never the original. For a
  sensitive card side, such as the back of a driver's licence, no text and no
  picture is sent. You can tell Scan to stop asking first. In Safe Mode, or
  with AI turned off, nothing is sent.
- **Scribe conversion and Perspective Connect** are online services you sign
  in to yourself. Scribe conversion sends the file you chose to Pneuma
  Solutions, after a question naming both. Perspective Connect, a beta feature
  that is off unless you show beta features, only asks for your jobs until you
  claim one; claiming downloads that job's own files, and sending the
  result or failing the job sends what you chose to the person who sent it.
  Your other pages and files are never sent.
- **Receive from phone over Wi-Fi** is the one feature that listens for a
  connection. It listens only while its window is open, only on your own
  network (nothing on the internet can reach it), and only with a new six-digit
  code. It stops after twenty wrong codes or ten idle minutes, and is off in
  Safe Mode. It only receives the files you choose on the phone; it sends
  nothing out. The page uses plain `http`, so avoid using it on public Wi-Fi.

On your computer, Scan keeps a private recovery copy of unsaved work in
`%LOCALAPPDATA%\QuillVille\Scan\recovery` (the portable copy keeps it in its
own `data` folder) and removes it when you save, discard or close normally.
Pictures it makes go to `Pictures\QUILL Scan Pictures`.

## QUILL Capture

QUILL Capture records your screen, a camera, your microphone and app sound, but
only after you press Start, and only the sources you chose and reviewed. It
never uploads or shares a recording, and it looks for updates only when you
choose **Help > Check for Updates**. The only other network use is a live
broadcast, which you start yourself.

- **Where recordings go.** Each recording and rehearsal is saved on your
  computer, in the folder you chose (by default `capture-recordings` and
  `capture-rehearsals` in the app-data folder). Beside each recording Capture
  saves its check, as `<file>.verification.json` and `.md`: the file's length,
  its streams and whether picture and sound were found, never the picture or
  sound itself. Delete the recording and its check together to remove both.
- **What it remembers.** Small files in the app-data folder keep the devices
  you hid, your sound cues and tray choice, and, if you choose *Save choices as
  preset*, the recording mode, whether to include the microphone and the save
  folder. Which display, window, camera or microphone you chose is never saved,
  so nothing is recorded until you choose sources again and press Start.
- **Check last recording.** To check a recording, Capture copies a few moments
  of its picture into a private `capture-review` folder in the app-data folder
  and reads any words in them with Windows' own text recognition, on your
  computer. Nothing is sent, the recording is not changed, and the folder is
  deleted when you close the window.
- **Broadcasting live, only when you choose Go live.** Capture then sends the
  sound you put in the stream, and the show's title, description, genre,
  website and now-playing titles, to the Icecast or SHOUTcast servers you
  entered, and to no one else. QUILL Studio's Broadcast live works the same
  way and keeps its settings in `studio-streams.json`. Each server's password is kept in Windows
  Credential Manager, never in a settings file or log; server addresses and
  show details are kept in `capture-streams.json` in the app-data folder. The
  optional saved copy and its title list stay on your computer. Safe Mode does
  not turn broadcasting off, because nothing is sent unless you go live.
- **Who is listening, only when you ask, while live.** Capture asks each of your
  servers for its public listener count (Icecast's `status-json.xsl`, SHOUTcast's
  `7.html`), pages anyone can open. No password or login is sent, and the counts
  are spoken, not kept. QUILL Studio's command is the same.
- **Microphone and recording settings.** `capture-microphone.json` keeps your
  Microphone sound settings and `capture-recording.json` the sound-only file
  format. Marks you add are saved beside the recording as a `.cue` file.
  QUILL Studio keeps its Microphone sound settings with its other recording
  settings, in `studio-demo-recording.json`.
- **AI, only when you ask.** The AI menu is off until you choose an AI. **Ask**
  is told only the check's results, the words you asked it to look for and
  whether they were found; never the recording, a picture, a folder path, a
  window title or the words read from the screen (the recording's file name
  can appear in a result). **Ask About a Moment** sends one moment of the
  picture, as a new picture file with no hidden details, and your question, to
  the AI you chose, and only after Capture has shown you the company, the
  model and the picture's fingerprint and you have chosen Yes. The picture
  holds whatever was on your screen at that moment, so ask only about a moment
  you are happy to share. In Safe Mode, or with AI turned off, nothing is sent.

## Support messages

Help > Get Help from Support in each app prepares an email to
support@community-access.org in your own mail program, with the app's version
and your Windows version filled in so you can read them first. QUILL sends
nothing itself; the message goes only if you send it.

## User responsibility

You are responsible for reviewing AI-generated output before using, sharing, or publishing it. For sensitive content, use local models when possible and verify that cloud use meets your organization's security and compliance requirements.
