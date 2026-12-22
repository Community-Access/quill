"""Every reviewed outbound call site, and why each one is allowed.

Extracted from ``network_egress_audit`` under GATE-11 (extract, never
rebaseline), and it is a real seam rather than a convenient one: this file is
**data** -- which sites have been reviewed and the reasoning for each -- and it
grows every time a feature reaches the network. The tool that walks the source
tree looking for *unreviewed* sites is logic, and it changes almost never.

Adding an entry here is the review. The text is the record of what was checked:
what is sent, what comes back, what triggers it, and how it behaves in Safe Mode.
"""

from __future__ import annotations

from quill.tools.network_egress_entries_agents import AGENT_EGRESS, AGENT_HTTP_EGRESS
from quill.tools.network_egress_entries_cast import (
    CAST_EXTRAS_EGRESS,
    CAST_FIELD_CHECK_SUBPROCESS_EGRESS,
)
from quill.tools.network_egress_entries_command_key import COMMAND_KEY_EGRESS
from quill.tools.network_egress_entries_connect import CONNECT_EGRESS
from quill.tools.network_egress_entries_github import GITHUB_WORKBENCH_EGRESS
from quill.tools.network_egress_entries_quillins import QUILLIN_EGRESS
from quill.tools.network_egress_entries_quillville import QUILLVILLE_EGRESS
from quill.tools.network_egress_entries_radio import RADIO_EGRESS
from quill.tools.network_egress_entries_radio_finding import RADIO_FINDING_EGRESS
from quill.tools.network_egress_entries_radio_listening import RADIO_LISTENING_EGRESS
from quill.tools.network_egress_entries_scan import SCAN_EGRESS
from quill.tools.network_egress_entries_scribe import SCRIBE_EGRESS
from quill.tools.network_egress_entries_speech import SPEECH_EGRESS, SPEECH_MODEL_EGRESS
from quill.tools.network_egress_entries_weather import WEATHER_SOURCES_EGRESS
from quill.tools.network_egress_entries_wordpress import WORDPRESS_EGRESS

_REVIEWED_EGRESS: dict[str, str] = {
    "apps/social/adapters/rss.py::default_conditional_fetch": (
        "Social standalone (no editor Safe Mode) fetches the chosen HTTPS feed "
        "on subscription or refresh, including configured background refresh. "
        "Sends URL, user agent, compression and cached validators, no account "
        "credentials. Reads feed data or 304 with verified TLS and a timeout."
    ),
    **SCRIBE_EGRESS,  # Scribe for Documents (network_egress_entries_scribe.py)
    **CONNECT_EGRESS,  # Perspective Connect jobs (network_egress_entries_connect.py)
    **RADIO_EGRESS,
    **RADIO_LISTENING_EGRESS,  # scrobbling and AudD, beside it
    **RADIO_FINDING_EGRESS,  # Find Streams from a Website, beside it
    **SPEECH_EGRESS,
    **CAST_EXTRAS_EGRESS,
    **GITHUB_WORKBENCH_EGRESS,
    **WORDPRESS_EGRESS,
    **WEATHER_SOURCES_EGRESS,  # http_get and what it reaches
    **AGENT_HTTP_EGRESS,  # Ollama practice mode, loopback only
    **COMMAND_KEY_EGRESS,  # the Command Key's Jev call, beside this module
    **QUILLVILLE_EGRESS,  # the app list; it reuses the two sites below
    "core/audio/url_import.py::_default_download": (
        "The Universal Audio Converter's optional URL import (#1255 §4.6): "
        "downloads the best-audio stream of a user-pasted http(s) link via yt-dlp "
        "(YouTube and the many sites yt-dlp supports) so the converter can turn it "
        "into a local audio file. Reached only by an explicit user action — pasting "
        "a link into 'Convert from URL...' and accepting the consent + rights "
        "notice — and only after yt-dlp has been installed on demand (never "
        "bundled). yt-dlp performs the HTTP itself and reaches arbitrary media "
        "hosts by design; no QUILL credential is ever sent. Disabled in Safe Mode "
        "(url_import.download_audio refuses when QUILL_SAFE_MODE=1) and gated off "
        "when the future.url_import feature is disabled."
    ),
    "core/audio/url_collections.py::_default_extract": (
        "Quill Converter's Convert from URL for playlists and channels "
        "(2026-09-28): the same bundled yt-dlp as url_import, used first to read "
        "what a pasted link is without downloading media (flat listing: kind, "
        "title, count, which channel sections exist), then, after the user "
        "chooses how much to take in the Download a Playlist or Channel window, "
        "to fetch each video's best audio. Reached only by pasting a link into "
        "Convert from URL and confirming; never scheduled or repeated in the "
        "background. yt-dlp performs the HTTP itself; no QUILL credential is "
        "sent. Pauses between videos on long runs. Refused in Safe Mode "
        "(_refuse_in_safe_mode)."
    ),
    "platform/windows/live_stream_connection.py::_dial": (
        "Go live to an Icecast or SHOUTcast server, in QUILL Studio and QUILL Capture "
        "(Studio roadmap S2; Capture's Broadcast menu since 2026-12-10). One TCP "
        "connection (TLS when the person chose it) per server the person typed into "
        "the Go Live window: for SHOUTcast its address and port plus one, sending that "
        "server's stream password and the show's name; for Icecast its address and "
        "port, an HTTP PUT whose Authorization header carries the stream password "
        "(#4715 E1-8: Studio's own client logs in, so the password is on no FFmpeg "
        "command line). Then the encoded stream mix they chose. Started only by Go "
        "live after its spoken check, or by Test the connection (login only); never "
        "scheduled or silent. Reconnects only while that show is live. Broadcasting "
        "is not gated by Safe Mode, which "
        "covers AI, watch folders and Quillins: a live show is the person's own "
        "explicit action to their own server."
    ),
    "platform/windows/live_listeners.py::fetch_listeners": (
        "Who is listening, in QUILL Studio and QUILL Capture (drop.md G10). Only when the "
        "person presses it while live: one GET per server of that show, to the public "
        "statistics page the person's own Icecast (status-json.xsl) or SHOUTcast (7.html) "
        "server publishes for anyone. No password, login or cookie is sent; the agent "
        "string is a generic browser one, because SHOUTcast answers 7.html only to a "
        "browser. Never scheduled, never sent anywhere else."
    ),
    "platform/windows/live_stream_connection.py::update_title": (
        "The now-playing title for a live show, in QUILL Studio and QUILL Capture "
        "(Studio roadmap S3). One GET per server of that show, to the person's own "
        "Icecast or SHOUTcast server's admin address, with the title they typed in "
        "the live window or the first line of the now-playing text file they chose, "
        "while that show is live. Ogg streams on Icecast are skipped and said, not "
        "sent. Never sent anywhere else."
    ),
    "core/ai/image_generation.py::_send_image": (
        "Picture Maker sends one HTTPS POST after the person approves the named provider, "
        "model and destination. Generation sends the approved text. Revise this copy sends "
        "the approved visible PNG and edit instructions to the supported image-edit endpoint "
        "using the person's billing-enabled key. Safe Mode and AI Off block these actions."
    ),
    "core/ai/gateway_client.py::_urlopen_json": (
        "The family's free hosted AI (quill-ai-gateway-spec.md sections 12 "
        "and 14). The single "
        "outbound call for the whole feature: fetching the service's current "
        "limits, connecting this computer through the RFC 8628 device-code "
        "flow, reading how much of the monthly allowance is left, and sending "
        "one selected passage (or up to three locally-chosen excerpts and a "
        "question) to QUILL's own gateway, which holds the provider key and "
        "forwards to OpenAI. Never silent and never scheduled: every call is a "
        "Tools > AI command the user pressed or a sign-in they started, there "
        "is no polling and no launch-time check, and the whole feature lives "
        "behind the 'hosted_ai' switchable area which ships OFF -- an area "
        "that is off owns nothing, so an install that has not turned it on "
        "makes no call from here at all. No provider key ever passes through "
        "this code; the client holds only a QUILL-issued device token. TLS is "
        "verified (quill.core.net's system-store context, never relaxed) because what "
        "travels is that token and the user's own writing. What is sent is "
        "shown to the user in the AI Assistant window before Send, and the "
        "consent notice is the feature area's own description. The limits "
        "answer (/v1/config) also carries the service's feature catalogue -- "
        "labels and help sentences for tools this build does not have built "
        "in, validated as remote input in core/ai/gateway_catalogue.py -- read "
        "from that same fetch, so the catalogue adds no call and sends nothing."
    ),
    "core/library/http.py::fetch_bytes": (
        "Single egress site for the accessible book libraries (Part 4): keyword "
        "search of Project Gutenberg (Gutendex), Google Books, the NLS BARD "
        "public catalogue (api.nlsbard.loc.gov, a no-key POST JSON search), OPDS "
        "browsing (Standard Ebooks / Feedbooks), and downloading a chosen book's "
        "plain-text / EPUB file so it opens in QUILL's reader. Reached only by an "
        "explicit user action (searching the Library or downloading a book); no "
        "key or credential is ever sent. HTTPS-only over a verified TLS context "
        "with a bounded timeout and a size cap; disabled in Safe Mode."
    ),
    "core/ai/onboarding.py::pull_ollama_model": (
        "Streams Ollama's own /api/pull endpoint to download a model, the same "
        "call the 'ollama pull' CLI command makes. Reached only from the AI "
        "Setup Wizard's explicit Pull button on a curated-but-missing model row "
        "(Model step, local Ollama path). Defaults to http://localhost:11434 -- "
        "the same address every other Ollama call in this file already talks "
        "to -- and is user-overridable to a remote Ollama host via the wizard's "
        "own server-address field, matching that same existing pattern. Not "
        "HTTPS-enforced because localhost/LAN Ollama servers are plain HTTP by "
        "default (no TLS to verify); no secret travels in the request. Absent "
        "in Safe Mode along with the rest of AI setup."
    ),
    "core/publish/auphonic.py::_request": (
        "Single egress site for Auphonic post-production: preset list, account/"
        "credit check, production upload/start, status poll, result download. "
        "Reached only from the publish dialog's explicit buttons, the AI Hub "
        "Services tab's 'Check Account and Credits' button, and Quill "
        "Converter's Process with Auphonic (2026-10-15: its JSON-API create/"
        "upload/start, after one confirmation naming every file; its account "
        "check; and Auphonic Work Waiting's explicit Resume -- never at launch). "
        "2026-11-07, its post-MVP additions, every one a button press: the cover "
        "image uploaded with a production (named in that same confirmation); "
        "Auphonic Account's Check Account and Sign In (GET user.json, nothing "
        "uploaded); Production History's Refresh from Auphonic (GET "
        "productions.json, nothing uploaded) and Download Again. Opening either "
        "window contacts nobody. 2026-12-21, the credit check: just before each "
        "upload the same confirmed run reads the balance (GET user.json, nothing "
        "uploaded) and stops short of an upload the balance cannot cover. "
        "2026-12-21, multitrack timing and track files: the finished production's "
        "statistics are read from the same status poll (no new request), and, "
        "only when More Options asks for it, the zip of processed tracks is "
        "downloaded like any result and unpacked locally under path, count and "
        "size limits. "
        "2026-12-21, presets and audition, each a button press behind its own "
        "consent where it writes or bills: Presets and Audition's Read Preset "
        "Settings (GET preset/{uuid}.json, nothing changed); Save as Preset, which "
        "creates a preset (POST presets.json) or updates the chosen one (POST "
        "preset/{uuid}.json) only after a consent screen that defaults to No and "
        "names what is stored (settings only; never audio, tags, art or chapters), "
        "and which never deletes anything: Quill has no request that removes a "
        "preset or a production from the account; and Audition, a separate "
        "billable production of the first three minutes of each track, cut on "
        "this computer first (all or nothing, nothing uploaded if any sample "
        "fails), created, uploaded, started, polled and downloaded as a WAV like "
        "any production, after its own consent screen that defaults to No and "
        "names the credit it uses. "
        "2026-12-21, production reports and Production History: when a production "
        "the person started ends (finished or failed) the same confirmed run reads "
        "its details once (GET production/{uuid}.json, nothing uploaded) and keeps "
        "the plain-words report in history; Production Report does the same for one "
        "chosen entry on a button press; Load Older reads the next 100 account "
        "productions (GET productions.json?limit=100&offset=N) after a Refresh; and "
        "Download File lists a production's files (GET production/{uuid}.json) and "
        "saves the one chosen with Save As, never over an existing file. Each is one "
        "request through core/publish/auphonic_report.py and auphonic_account.py, "
        "which call this site. "
        "2026-12-21, video (no new request): a queued video file is uploaded whole, "
        "picture and sound, as a separate production's input, streamed in blocks and "
        "refused before any request over Quill Converter's own size ceiling (8 GB, or "
        "what the person set in Preferences, 1 to 64 GB); the one confirmation (default "
        "Cancel) says the video itself is uploaded, each video's size and least credit, "
        "and that Auphonic's terms decide how long it is kept. "
        "Converter downloads only sound files, captions, a transcript and that tracks "
        "zip from https://auphonic.com, and a video production's processed video. "
        "Requires the user's own API token from the OS credential vault "
        "(Windows Credential Manager / macOS Keychain; never settings); every "
        "use is an explicit publish action in a dialog "
        "that names the service; absent in Safe Mode. HTTPS-only, verified TLS, "
        "bounded timeout."
    ),
    "core/lyrics/lrclib.py::_fetch": (
        "Single egress site for song lyrics (LRCLIB, lrclib.net, a free keyless "
        "community catalogue), shared by Quill Radio and QUILL Player. "
        "CONSENT: a lookup happens only when the listener opens the Lyrics "
        "window or asks for lyrics -- never in the background, never as titles "
        "change -- and sends only the artist and title (plus, from the Player, "
        "the file's album tag and length). LRCLIB's etiquette is kept inside the "
        "module: a descriptive User-Agent naming the app, version and homepage; "
        "requests at least 250 ms apart; one honoured Retry-After on HTTP 429, "
        "then nothing; an identical lookup never asked twice. Results are cached "
        "in memory for the session only (lrclib.CACHE_ON_DISK is False), so "
        "nothing about what somebody listened to is written to disk. HTTPS-only "
        "over a verified TLS context with a bounded timeout and size; refused "
        "in Safe Mode via refuse_in_safe_mode."
    ),
    "core/metadata_lookup.py::_http_json": (
        "Single egress site for the Audio Studio's 'Look up book details' button "
        "(Open Library + MusicBrainz, both free and keyless). Reached only by that "
        "explicit button press; the UI names both services before the first call. "
        "Only the user-typed title/author is sent. HTTPS-only over a verified TLS "
        "context with a bounded timeout; MusicBrainz's 1-req/s courtesy limit is "
        "throttled in code. Disabled in Safe Mode with the rest of the Studio's "
        "network surfaces."
    ),
    "core/metadata_lookup.py::fetch_cover": (
        "Companion to the lookup above: downloads the chosen match's jacket image "
        "from covers.openlibrary.org (same free, keyless Open Library service) as "
        "cover.jpg next to the audio folder. Reached only after the user picks a "
        "match in the consented lookup flow and confirms the cover download. "
        "HTTPS-only over a verified TLS context with a bounded timeout. Disabled "
        "in Safe Mode with the rest of the Studio's network surfaces."
    ),
    "core/podcasts/download_queue.py::_fetch_chunked": (
        "Single egress site for downloading a podcast episode's audio file. "
        "Reached only via the dedicated download worker, itself only fed by "
        "explicit user actions (Download, auto-download on a show the user "
        "set to download mode) -- never a silent background fetch the user "
        "didn't opt into for that show. Public HTTP or verified HTTPS with a "
        "timeout and Range support. net_public checks each destination, pins "
        "direct connections and checks local answers behind configured proxies. "
        "Maximum five redirects. No HTTPS downgrade or cross-origin credentials."
    ),
    "core/podcasts/feed_reader.py::_fetch_once": (
        "Single egress site for podcast subscribing/refreshing: fetches one "
        "feed's raw RSS/Atom bytes (feedparser then parses locally, no "
        "further network activity). Reached only by explicit user actions "
        "(Add by Feed URL, iTunes search result subscribe, a scheduled/"
        "manual feed refresh for an already-subscribed show, and Feed Repair "
        "(Find New Address) reading each candidate once to "
        "verify it). A plain-http address is tried over https first "
        "(transport.attempts_for); a verified TLS context, a bounded timeout "
        "and response size. Sends the family User-Agent (http_client) and, "
        "for a show already read, the feed's own ETag/Last-Modified back as "
        "If-None-Match/If-Modified-Since -- values the host itself issued, "
        "nothing about the listener. Private-feed Basic-auth credentials come "
        "from the OS credential store, sent only to that host. Disabled in "
        "Safe Mode via refuse_in_safe_mode; _fetch_feed_bytes retries "
        "transient failures."
    ),
    "core/podcasts/opml_import.py::_probe_once": (
        "Single egress site for the OPML import reachability check: one "
        "bounded GET per imported feed, reading only the first 2 KB to learn "
        "whether the feed still answers. Never silent and never automatic -- "
        "reached only when the user checks 'Check that each feed is "
        "reachable' in Import OPML, which states that it makes one request "
        "per feed, shows live progress, and can be cancelled mid-sweep. "
        "Concurrency is bounded (8 workers) with a short timeout; a 401/403 "
        "that asks for a sign-in counts as reachable so a private feed is "
        "never reported dead. "
        "Refused entirely in Safe Mode (validate_feeds returns 'not checked' "
        "for every feed instead of connecting). Its purpose is the pruning "
        "report: which subscriptions died, so they can be pruned. probe_feed "
        "retries transient failures -- one 503 must not prune a live feed."
    ),
    "core/podcasts/chapters.py::_fetch_chapters_bytes": (
        "Single egress site for podcast chapter navigation: fetches one "
        "episode's Podcasting 2.0 JSON chapters document (parsed locally, no "
        "further network activity). Reached only when the user opens the "
        "Chapters view for an episode that has a chapters_url. HTTPS-only "
        "over a verified TLS context with a bounded timeout and response "
        "size. Disabled in Safe Mode via chapters.refuse_in_safe_mode."
    ),
    "core/community_picks.py::_fetch": (
        "Single egress site for the Community Picks catalogue: one HTTPS GET of "
        "https://quillforall.org/picks/v1/picks.json, a static file on QUILL's "
        "own GitHub Pages site. Nothing about the listener is sent -- no query, "
        "no identifier, no cookie, only the User-Agent -- and the response is "
        "parsed locally; nothing in it is fetched until the user picks it. "
        "Reached only when the user opens Community > Community Picks. "
        "Bounded timeout and response size over a verified TLS context, and a "
        "copy of the catalogue ships with the app, so refusing this call in "
        "Safe Mode (checked by the caller in community_picks_wiring) leaves the "
        "picker working from the bundled list rather than empty."
    ),
    # ui/radio/suggest_pick_dialog.py::_post_issue (a POST creating a GitHub
    # issue with the bundled token) was removed 2026-09-26: a suggestion is now
    # an email to support@community-access.org handed to the reader's own mail
    # program (support_dialog.send_by_mail), so Quill Radio sends nothing itself.
    "core/podcasts/acb_media_podcasts.py::_fetch_opml_bytes": (
        "Single egress site for the ACB Media podcast directory: fetches "
        "ACB's published OPML subscription list (parsed locally; feeds it "
        "names are fetched only when the user later refreshes those shows). "
        "Reached only when the user runs Podcasts: Subscribe to ACB Media "
        "Podcasts explicitly. HTTPS-only over a verified TLS context with a "
        "bounded timeout and response size. Disabled in Safe Mode via "
        "feed_reader.refuse_in_safe_mode."
    ),
    "core/podcasts/apple_podcasts.py::_fetch": (
        "Single egress site for browsing Apple Podcasts without a key: the "
        "public store-services genre tree (MZStoreServices .../genres?id=26), "
        "the per-storefront chart feeds (rss.marketingtools.apple.com), the "
        "per-genre chart feed (itunes.apple.com/<storefront>/rss/toppodcasts/"
        "limit=200/genre=<id>/json, requested by core/podcasts/"
        "apple_genre_charts.py through this same site when a genre folder is "
        "opened), and the "
        "lookup that turns a chart row's collection id into its RSS feedUrl. "
        "Reached only by an explicit browse action or by activating a show; the "
        "lookup is lazy, never a bulk pre-fetch. Genre tree and charts are "
        "cached on disk (core/radio/directory_cache.py) so re-opening a branch "
        "makes no request at all. HTTPS-only over a verified TLS context with a "
        "bounded timeout and response size. Disabled in Safe Mode via "
        "refuse_in_safe_mode. Apple remains the DEFAULT and the only keyless "
        "directory; the 2026-08-13 decision against Podcast Index was reversed "
        "on 2026-08-20 and it is now opt-in behind the listener's own key."
    ),
    "core/podcasts/itunes_search.py::_fetch_once": (
        "Single egress site for Add Podcast's search: iTunes' free, keyless "
        "podcast search API. Reached only by the explicit Search action in "
        "the Add Podcast dialog, or by Feed Repair's search (Find New Address, "
        "or a feed that has stopped working; the show's title, nothing else, "
        "and never for a private feed). HTTPS-only over a verified TLS context with "
        "a bounded timeout. Disabled in Safe Mode via refuse_in_safe_mode; "
        "_http_json retries transient failures rather than saying 'no results'."
    ),
    "core/podcasts/podcast_index.py::_fetch_once": (
        "The single Podcast Index site: the search and the catalogue "
        "(podcast_index_catalog -- a show's fact sheet, its episodes WITHOUT "
        "subscribing, trending, the taxonomy). Reached only by an explicit "
        "Search or by opening a Podcast Index branch, which Choose Browse "
        "Sources can switch off (hidden means never contacted); answers are "
        "cached. HTTPS-only, verified TLS, bounded timeout, retried once, "
        "refused in Safe Mode. CREDENTIALS (2026-08-23): the APP's own "
        "key/secret, baked in at build time into a gitignored module -- it "
        "identifies the app to a PUBLIC-data directory, authorises nothing, "
        "reads no account, sends no listener data. A listener's own key wins."
    ),
    "core/mastodon/client.py::_http_payload": (
        "Single egress site for QUILL's Mastodon support (both _http_json and "
        "http_json_list funnel through it). Reached only by an explicit user action "
        "-- adding an account (app registration + OAuth token exchange), the compose "
        "dialog's one-time unauthenticated instance-limit lookup, pressing Post, or "
        "the read/interact features (view a profile, follow/unfollow, see who "
        "favourited/boosted a post, manage lists and add a user to one, read "
        "filters) -- always to the user's own instance. HTTPS-only over a verified "
        "TLS context; the access token travels in the Authorization header, never "
        "the URL."
    ),
    "core/updates.py::fetch_update_manifest": (
        "Update check; gated by the user's update-check setting and shown in the "
        "update UI. Verified TLS."
    ),
    # One paged reader behind fetch_latest_release, fetch_releases and
    # fetch_app_releases since 2026-10 (release channels, Phase 0): the same
    # GitHub Releases endpoint as before, now asking for 100 a page (GitHub's
    # default 30 would hide Stable releases once betas share the repo) and
    # following at most two "next" links on the same host. No new endpoint.
    "core/updates.py::_fetch_release_json": (
        "Update check against the shared Community-Access/quill GitHub Releases "
        "list: QUILL's own check (Help > Check for Updates, or the startup check "
        "behind 'Check for updates on startup'), and each QuillVille app's check "
        "for THIS app's own asset (Quill-Radio-*, ...) from its Help menu or its "
        "throttled once-a-day launch check, gated by that app's own Preferences "
        "toggle and silent unless a genuine update is found; and QuillVille's one "
        "listing per check, shared by every app it lists (Refresh, or its background "
        "check while Check for Updates Automatically is on). Lists releases only; "
        "nothing about the user is sent. Verified TLS; redirected only by the "
        "QUILL_UPDATE_API_URL rehearsal override."
    ),
    "core/update_redirect.py::open_validating_redirects": (
        "User-chosen update download (download_release_asset); verified TLS, every "
        "redirect hop re-checked for https and a trusted GitHub host."
    ),
    # Release channels, Phase 2 (2026-10-03). The same update checks as
    # _fetch_release_json above, reading the signed per-app v2 list first.
    "core/updater/feed_fetch.py::http_get": (
        "Update check (QUILL, QUILL Lite, Quill Radio, QUILL Cast: Help > Check for "
        "Updates, or each app's once-a-day launch check behind its own Preferences "
        "toggle): one plain HTTPS GET of community-access.github.io/quill/updates/v2/"
        "<app>.json and its .sig -- no query string, no cookies, a generic "
        "'QuillVille-Updater/2' User-Agent with no version or OS. Nothing about the "
        "user is sent. Verified TLS and the trusted-host list; the "
        "QUILL_UPDATE_FEED_BASE rehearsal override changes only where to look. "
        "Not an AI or Quillin path, so Safe Mode leaves it as it leaves the old check."
    ),
    "core/updater/download.py::_default_opener": (
        "Downloads an update file named in the signed v2 list: when the person presses "
        "Update, or -- on the Beta and Dev channels only -- in the background after an "
        "automatic check, held on metered connections, in Quiet Hours and while Quill "
        "Radio records, and never installed without asking. Plain GET (with a Range "
        "header to resume) to github.com release assets, including the one rolling "
        "dev-builds release of Community-Access/quill for Dev builds; verified "
        "TLS, trusted hosts, and the list's SHA-256 checked before the file is kept."
    ),
    "core/companion_install.py::fetch_companion_asset": (
        "Lists the Community-Access/quill GitHub releases to find a sibling app's "
        "installer/portable asset, only after the user answers 'yes, get it' to the "
        "offer shown when they try to open a companion app (Quill Radio/Weather/Cast, "
        "or QUILL) that is not installed. Verified TLS; the asset bytes themselves go "
        "through the already-reviewed updates.download_release_asset path."
    ),
    "core/glow_updates.py::fetch_glow_manifest": (
        "Opt-in GLOW engine update check (GLOW-8); runs only when the user invokes "
        "'Check for GLOW Updates' or enables the GLOW auto-check setting. Fetches a "
        "signed manifest over a verified TLS context and host-allow-listed HTTPS URL."
    ),
    "core/ai/elevenlabs_tts.py::_client": (
        "Constructs the host-owned ElevenLabs SDK client (roadmap §4.1, audio "
        "export only). The SDK performs HTTP via httpx, so this construction is the "
        "reviewed egress marker. Only runs when the user has selected the ElevenLabs "
        "AI Voice provider, configured an 'ElevenLabs API key', and invoked Export "
        "Document as Audio; the key is passed explicitly (never from the environment) "
        "and the SDK talks only to api.elevenlabs.io. Optional 'elevenlabs' extra; "
        "Safe-Mode and consent are enforced by the AI Voice surface."
    ),
    "core/ai/chatgpt_http.py::_real_opener": (
        "Sign in with ChatGPT (2026-09-29): one JSON request to api.openai.com "
        "or auth.openai.com on the person's own ChatGPT plan -- the model list "
        "(GET /v1/models) after a sign-in or a Refresh Models press, and the "
        "OpenID configuration read once when the person chooses Sign Out so the "
        "refresh token can be revoked. Runs only after an explicit sign-in, "
        "only on a user action, never on launch or idle. Verified TLS; bearer "
        "token from the refresh token kept in the OS credential store; the "
        "sign-in itself posts through the reviewed oauth_poster site. Inert in "
        "Safe Mode because every AI command is."
    ),
    "core/ai/chatgpt_http.py::_real_stream_opener": (
        "Sign in with ChatGPT (2026-09-29): the one request that carries the "
        "person's text -- POST /v1/responses on api.openai.com with "
        "store=false and stream=true, which the plan-sharing preview requires. "
        "Sent only when the person presses Send in the AI pad, Enter in a "
        "conversation, or Ask in Ask About an Image, or approves one reviewed "
        "picture request (core/ai/plan_pictures.py, through the shared approval "
        "in ui/reviewed_picture_alt.py: Scan alt text, Describe and Ask About This "
        "Page, Capture Ask About a Moment, Converter safe-copy alt text), and only "
        "while this app is signed in with ChatGPT; the pad or the approval shows "
        "exactly what will be sent first. "
        "A picture goes as a validated data URL; web search is offered to the "
        "model only when the person has switched it on. Verified TLS, bearer "
        "token, nothing kept on OpenAI's side. Inert in Safe Mode."
    ),
    "core/ai/oauth_poster.py::_real_opener": (
        "OAuth 2.0 device-flow form POST (AI-19 accessible sign-in). Runs only "
        "when the user starts a provider/Copilot device login from the onboarding "
        "dialog; the device_login state machine itself stays poster-free so this "
        "is the single, explicit egress site. Verified TLS context; posts a "
        "urlencoded form to the provider's configured device/token endpoints and "
        "parses the JSON reply (including the OAuth error body on HTTP error)."
    ),
    "core/windows_dictation/openai_models.py::list_transcription_models": (
        "List available OpenAI models at api.openai.com/v1/models, with the person's "
        "saved OpenAI key only. More Dictation Settings and Transcribe a Recording "
        "use the list, the latter only while OpenAI is enabled for recordings. "
        "Authorization header over verified TLS, no writing or audio. Safe Mode refuses."
    ),
    "core/windows_dictation/openai_transcribe.py::transcribe_phrase": (
        "OpenAI /v1/audio/transcriptions, verified TLS, own key in the Authorization "
        "header. Safe Mode refuses. While dictating with windows_dictation_openai_consent "
        "send a short WAV per phrase, My Words and the optional dictation context. "
        "For gpt-transcribe recordings send about a minute of speech at a time with "
        "up to 100 vocabulary entries and no document context. Per-recording, versioned "
        "consent in Transcribe a Recording. Watch Folders requires AI and explicit "
        "profile consent. A Quillin requires host approval and its selected key. "
        "Both adapters cap inputs at 25 MB and recheck permission before retries. "
        "Redirects cannot forward the key. Separately confirmed Test uses three seconds "
        "of generated silence with no vocabulary, microphone or document."
    ),
    "core/windows_dictation/openai_transcribe.py::open": (
        "OpenAI dictation, own key only (2026-10-05), live: one WebSocket to "
        "OpenAI's Realtime transcription (wss://api.openai.com/v1/realtime) for "
        "the length of a dictation session with a live model "
        "(gpt-live-transcribe), opened when dictation starts and closed when it "
        "stops. Only speech the voice detector heard is appended; nothing while "
        "nobody speaks; the words and the dictation context go in the session "
        "setup, as with transcribe_phrase. Same gating: chosen engine, explicit "
        "consent, the person's own key, never in Safe Mode; verified TLS; the key "
        "only in the Authorization header."
    ),
    "core/assistant_ai.py::_fetch_models_from_endpoint": (
        "User-initiated model discovery: Use My Own AI Key's model list (any of its "
        "seven providers), Choose Your AI and AI Connection. Verified HTTPS context."
    ),
    "core/assistant_ai.py::_post_chat": (
        "AI generation against the user's explicitly chosen provider (AI-13): My own "
        "key's providers (decision 20: OpenAI, Claude, OpenRouter, Ollama Cloud, custom "
        "service, Ollama on this computer) and the advanced features, only on an explicit "
        "AI action. Verified TLS; cloud HTTPS enforced by _validate_endpoint_security. "
        "Pictures go this way too (vision.describe_image) on an OpenAI, Claude or local "
        "Ollama key: Ask About an Image, and QUILL Studio's Describe a Picture, Describe a "
        "Folder and Describe Again -- each picture fitted and re-encoded first (no EXIF "
        "block, so no location), behind the capability gate and the per-app picture "
        "consent, and a folder run only after one confirmation naming the count and the "
        "receiver."
    ),
    "core/assistant_ai.py::_post_chat_stream": (
        "Streaming variant of AI generation (AI-14). Same gating as _post_chat: "
        "only runs against the user's explicitly configured, non-off provider on "
        "an explicit assistant action, with HTTPS enforced for cloud endpoints by "
        "_validate_endpoint_security and a verified TLS context."
    ),
    "core/speech/yt_dlp_update.py::_default_fetch": (
        "Repair YouTube Support (Quill Radio's Station menu, and the one-time offer "
        "after a YouTube play fails for the stale-component reason): GET "
        "https://pypi.org/pypi/yt-dlp/json -- and, only when the new yt-dlp pins a "
        "different challenge solver, https://pypi.org/pypi/yt-dlp-ejs/<pin>/json -- "
        "to learn the newest pure-Python wheel and the SHA-256 PyPI publishes for "
        "it. Sends nothing but the fixed URL; no QUILL data or credential. The "
        "wheel itself then downloads through release_assets.download_verified "
        "(https, files.pythonhosted.org only, hash-verified before use). Emergency "
        "repair only: yt-dlp is bundled, and this runs solely on an explicit "
        "user action behind a confirmation. Refused in Safe Mode "
        "(engine_install.install_yt_dlp). Replaces the pip subprocess the repair "
        "used to run, which the shipped runtime and portable cannot do."
    ),
    "core/release_assets.py::_download_resumable": (
        "User-initiated on-demand fetch of a redistributable runtime component "
        "(currently the MIT whisper.cpp engine) from QUILL's own pinned, "
        "SHA-256-verified GitHub release asset (PRD 10.2.4). HTTPS enforced "
        "(refuses non-https), retry/resumable, bytes verified by SHA-256 before "
        "use, visible progress, blocked in Safe Mode. Supplements the installer "
        "bundling; capability never depends on it. Also the one path for "
        "dictation's optional speech models (2026-10-05, "
        "quill/core/windows_dictation/model_store.py via download_verified): "
        "huggingface.co files pinned to a commit and SHA-256. "
        "The person chooses Download in Speech Models and agrees to a question "
        "naming source, size, licence and folder (asked first on a metered "
        "connection). Retry in Progress can resume the approved job on an "
        "unmetered connection. A .part file retains an interrupted download. "
        "Sends nothing but the fixed URL; no audio or QUILL data ever leaves. "
        "Also QUILL Scan's Face in View model (2026-12-08, "
        "quill/io/scanning/face_model.py): OpenCV's 227 KB MIT YuNet from "
        "huggingface.co/opencv/face_detection_yunet, pinned to a commit and SHA-256, "
        "fetched only after the person chooses Face in View and agrees to a question "
        "naming source, size and licence; no picture or face data is ever sent. "
        "Also Find speakers' model (2026-12-16, model_catalog_speakers.py): NVIDIA "
        "Nemotron-3-Diarization's ONNX conversion from huggingface.co/onnx-community, "
        "OpenMDW-1.1, pinned to a commit and SHA-256 like the others; and, only where the "
        "app has no onnxruntime, the onnxruntime 1.32.0 wheel for this Python from "
        "files.pythonhosted.org, pinned by size and SHA-256 "
        "(quill/core/speech/onnxruntime_pack.py), fetched within the same consented "
        "Download. No audio is ever sent. (The earlier pyannote 3.0 and TitaNet small "
        "pair was retired on 2026-12-17 and is never fetched again; model_store.download "
        "refuses it.) "
        "Also Whisper with names (2026-12-17, model_catalog_hinted.py, speaker finding "
        "T12): MIT CTranslate2 conversions of Whisper base, small, Distil-Whisper "
        "large-v3 and large-v3-turbo from huggingface.co/Systran and "
        "huggingface.co/deepdml, pinned to a commit and SHA-256 like the others; and, "
        "only where the app has no ctranslate2, the ctranslate2 4.8.2 wheel for this "
        "Python from files.pythonhosted.org, pinned by size and SHA-256 "
        "(quill/core/speech/ctranslate2_pack.py), fetched within the same consented "
        "Download. The hint (show, episode, people, My Words) stays on the computer."
    ),
    "core/datalab_ocr.py::_default_opener": (
        "Consent-gated Tier-3 cloud OCR (Datalab Chandra Convert API; PRD §5.93). "
        "Reached ONLY from the Import/Convert escalation flow after an explicit "
        "per-upload consent dialog that names the service and warns about "
        "sensitive documents (filename heuristic adds a second warning). BYOK: "
        "the API key lives in the credential vault / DATALAB_API_KEY, never "
        "settings.json, and travels only in the X-API-Key header. HTTPS "
        "enforced (refuses non-https endpoints), verified TLS context, blocked "
        "in Safe Mode, cancellable while polling. Logs job state transitions "
        "and page counts only — never file contents, OCR output, keys, or "
        "response bodies."
    ),
    "core/speech/azure_fast_transcribe.py::_send": (
        "User-requested Fast/MAI-Transcribe-2 upload of one audio file to the user's own Azure "
        "Speech HTTPS endpoint; verified TLS, key in an unredirected header, Safe Mode blocks "
        "it before opening. Bounded retries on HTTP 429 and 503. Separate Test consent "
        "for three seconds of generated silence. Per-recording approval includes language, "
        "optional speakers and up to 200 vocabulary hints for MAI."
    ),
    "core/speech/cloud_transcribers.py::transcribe_rest": (
        "User-initiated cloud transcription via a Quillin-declared, host-vetted "
        "provider kind (#669: Groq, ElevenLabs, ...). HTTPS enforced (refuses "
        "non-https), verified TLS context, API key from the credential store, "
        "endpoint is always one of the vetted CLOUD_REST_SPECS (never arbitrary), "
        "blocked in Safe Mode, and only runs on explicit consented transcription."
    ),
    "core/lexical.py::_http_get_json": (
        "Consented online dictionary/thesaurus/encyclopedia lookups (DICT-1: Free "
        "Dictionary and Datamuse; #897: Wikipedia's keyless REST summary endpoint). "
        "Only runs when the user enables online lexical lookups; HTTPS with a "
        "verified TLS context, no API key, graceful offline fallback."
    ),
    "apps/beacon/server_client.py::__init__": (
        "Constructs the hosted QuillSync server client's requests.Session (the "
        "reviewable handoff marker for the session-based push/pull/hints calls "
        "below). No network call happens here; the Session is only exercised by "
        "the sync actions, each an explicit user-initiated QuillSync operation "
        "against the user's own account, authenticated with their device token."
    ),
    "apps/beacon/server_client.py::push": (
        "Hosted QuillSync push: POSTs the user's local sync commits/objects to "
        "their configured QuillSync server (self.session.post). Reached only from "
        "an explicit Sync action on an account the user signed into; the device "
        "bearer token travels in the Authorization header. Bounded timeout."
    ),
    "apps/beacon/server_client.py::pull": (
        "Hosted QuillSync pull: POSTs the client's 'have' set and downloads the "
        "server's newer objects (self.session.post). Reached only from an explicit "
        "Sync action on the user's own signed-in account; device bearer token in "
        "the Authorization header. Bounded timeout."
    ),
    "apps/beacon/server_client.py::hints": (
        "Hosted QuillSync hints: GETs lightweight sync hints from the user's "
        "QuillSync server (self.session.get) as part of an explicit Sync action. "
        "Device bearer token in the Authorization header; bounded timeout."
    ),
    # server_client.py also has request_magic_link/verify_magic_link, whose HTTP
    # verb is called on a locally-aliased ``s = session or requests`` name
    # (``s.post`` / ``s.get``); an AST scan cannot resolve that alias, so those two
    # sites are not discovered by the gate. They are the account sign-in exchange
    # (magic-link request + verify), reached only when the user explicitly signs
    # in to a QuillSync account, over the user-supplied server base URL, bounded
    # timeout. Documented here for auditability alongside the discovered sites.
    **QUILLIN_EGRESS,  # the Quillin net capability (network_egress_entries_quillins.py)
    # Support and crash reports (2026-09-26): NO egress by this app. feedback_hub
    # and the bundled GitHub "feedback token" are gone, and nothing files a
    # GitHub issue on the user's behalf. Three explicit-user-action paths hand
    # a mailto: URL to the reader's own mail program (ui.support_dialog
    # .send_by_mail -> webbrowser.open / wx.LaunchDefaultBrowser), which is not
    # egress by QUILL at all -- nothing leaves the machine until the person
    # presses Send in their own mail program:
    #   report_bug() (Help > Get Help from Support) -> open_support_message
    #   _send_crash_report() (Crash Recovery > Email Support) -> send_by_mail
    #   sys.excepthook -> quill.__main__._try_offer_crash_submit
    #       -> CrashReportDialog -> _act_on_crash_choice -> send_by_mail
    # Crash bodies are redacted (stability.redaction) before the mail program
    # sees them. There is deliberately no _REVIEWED_EGRESS entry: there is no
    # in-package call site to review.
    # Browser read-aloud (Experimental, opt-in): QUILL itself makes NO network
    # call here -- it writes a self-contained local HTML page (quill/core/
    # browser_reader.py) and opens it in the user's browser. The AST scan finds
    # no egress in quill/ for this feature, and there is no _REVIEWED_EGRESS
    # entry because there is no in-package call site. It is documented here for
    # auditability: when the user chooses one of the browser's "Online (Natural)"
    # voices, the *browser* (not QUILL) sends the selected text to the voice
    # service (e.g. Microsoft's Edge cloud voices) to synthesize speech. Path:
    #   read_document_in_browser() (gated behind edge_read_aloud_enabled AND
    #   experimental_acknowledged) -> write local page -> open_preview_url().
    # On-device voices stay fully local. The settings copy and docs/legal/PRIVACY.md both
    # disclose the cloud-voice behavior, and the page is deleted on app exit
    # (_cleanup_browser_reader_files) so no plaintext copy lingers.
    "io/http_transport.py::_open_direct": (
        "Open-from-URL action, in QUILL and QUILL Lite (the one hop opener of "
        "download_url; redirects are never followed by urllib, each hop is checked "
        "by _next_hop, and a host only a redirect named goes through "
        "core/net_public.py's public-only pinned opener instead). Triggered only by an "
        "explicit user action: File > Open from URL, or Open from Clipboard "
        "(Ctrl+Alt+Shift+Enter) when the clipboard holds a link. Fetches only the "
        "resource the user named, with a verified TLS context and the default "
        "_MAX_BYTES cap. The confirm callback asks the user, naming the host and "
        "the size, after the headers arrive and before any of the body is read; "
        "the download runs on the task manager with a visible progress window "
        "and a Cancel button (quill/ui/open_from_url.py), and the temp file is "
        "removed when the document is read or the tab closes."
    ),
    "io/s3_sigv4.py::signed_request": (
        "S3 transport. Triggered only by an explicit user action from the "
        "Remote Sites dialog (Open from / Save to / Save Copy to) against a "
        "user-configured S3 site. Uses AWS Signature V4 over a verified TLS "
        "context; cloud endpoints are HTTPS-only."
    ),
    "io/s3_sigv4.py::signed_streaming_download": (
        "S3 streaming download. Same gating and TLS guarantees as signed_request; "
        "streams the response body to a temp file with a visible progress callback."
    ),
    "io/webdav_transport.py::_request": (
        "WebDAV transport. Triggered only by an explicit user action from the "
        "Remote Sites dialog against a user-configured WebDAV site. Uses "
        "urllib with a verified TLS context; HTTP allowed only when the user "
        "explicitly opts in (LAN-only) and HTTPS by default for cloud endpoints."
    ),
    "io/webdav_transport.py::download": (
        "WebDAV file download. Same gating and TLS guarantees as _request; "
        "streams the response body to a temp file with a visible progress callback."
    ),
    "core/ai_chat.py::_send": (
        "The one sender behind the Ask AI dialog's two requests (#3845). The chat request "
        "(Alt+Q) runs on an explicit user action; so does Ollama /api/show, asked when Use "
        "My Own AI Key lists a local Ollama's models, to learn which can read pictures (no "
        "prompt, no key). The model list is fetched when the dialog opens or the user "
        "changes the provider. HTTPS enforced for cloud; local Ollama uses HTTP on "
        "localhost only. The reply is read with a ceiling. No silent background calls."
    ),
    "core/radio/icy.py::_read_icy_v1": (
        "Now-playing title for the station the user is playing, from an old server that "
        "answers 'ICY 200 OK' and so cannot be read by urllib (#3845). Same station URL, "
        "same one metadata block and same timeout as the urllib path it falls back from; "
        "TLS is verified for https. Nothing is sent but the request line and headers."
    ),
    "core/contributors.py::fetch_contributors": (
        "Developer tooling only — not called at runtime. The About screen uses the "
        "baked-in CONTRIBUTORS tuple; this function is only invoked manually by a "
        "developer running `python -m quill.core.contributors` to refresh that tuple. "
        "There is no silent runtime path."
    ),
    "core/ai/gemini_tts.py::request_speech_pcm": (
        "Google Gemini TTS speech synthesis. Triggered only by an explicit user "
        "action: AI Voice read-aloud or export with the provider set to Gemini. The user "
        "must have configured a Gemini API key. HTTPS-only (endpoint is a hardcoded "
        "generativelanguage.googleapis.com URL); the key travels in the x-goog-api-key "
        "header, never in the URL; no silent background calls."
    ),
    "core/ai/own_key_gemini.py::_open_stream": (
        "AI help on the listener's own Google Gemini key (qc.md X-07; Use My Own API "
        "Key in QUILL and QUILL Lite). Runs only on an explicit AI help request "
        "(Summarize, Rewrite, a question, a conversation turn) after the listener has "
        "CHOSEN Google Gemini as the provider and saved a Gemini key in that window -- "
        "the provider is never inferred from a model name and never falls back to "
        "another provider's key. HTTPS only to generativelanguage.googleapis.com with "
        "a verified TLS context (plain HTTP is refused except to loopback, which only "
        "tests use); the key travels in the x-goog-api-key header, never in the URL, "
        "and is scrubbed from every error sentence. Stoppable mid-stream."
    ),
    "core/ai/translation.py::_translate_libretranslate": (
        "LibreTranslate local/self-hosted translation. Triggered only when the user "
        "explicitly selects LibreTranslate as the provider in AI Hub Translation settings "
        "and invokes an AI > Translate command. Default URL is localhost:5000; the user "
        "must configure an external URL to make this a remote call, so consent is "
        "embedded in the provider configuration UI."
    ),
    "core/node_install.py::_fetch_node_zip_url": (
        "User-initiated Node.js LTS runtime download (Node Quillin support). Fetches "
        "a small SHASUMS256.txt index (~5 KB) from nodejs.org/dist/latest-v{N}.x/ over "
        "verified HTTPS to resolve the current win-x64 zip filename AND its SHA-256. "
        "Runs only on an explicit 'Download Node.js runtime' action in the Quillins "
        "settings panel; blocked in Safe Mode; Windows-only. No user data is sent. "
        "The zip itself is then fetched + SHA-verified through the shared "
        "release_assets.download_verified core."
    ),
    "tools/generate_emoji_catalog.py::_fetch": (
        "Dev-only maintainer tool, never imported by the shipped app (quill.core.emoji_data "
        "reads only the committed quill/data/emoji_catalog.json this script produces offline "
        "ahead of time -- no runtime network call exists for the emoji picker). Fetches "
        "Unicode's emoji-test.txt, CLDR's English annotations, and iamcal/emoji-data's "
        "emoticon table, run by hand by a maintainer regenerating the catalog for a new "
        "Unicode emoji version (roughly annual). HTTPS-only (enforced by the function itself)."
    ),
    "tools/chapter_eval_corpus.py::_download_audio": (
        "Developer measurement tool, never run by the app: a person typing chapter_eval_corpus "
        "build --with-audio downloads each corpus episode's enclosure for the silence tier. "
        "http(s) only, never a private host, size-capped; the feed, chapters and transcript "
        "go through Cast's reviewed fetchers. Corpus stays outside the repo (chapter-eval.md)."
    ),
    "tools/generate_emoji_catalog.py::_openai_batch_descriptions": (
        "Same dev-only tool as above, same never-shipped-at-runtime boundary. Sends batches "
        "of emoji names/categories/keywords (no user data, no document content) to the "
        "OpenAI chat completions API to generate original visual descriptions, only when a "
        "maintainer explicitly passes --api-key or sets OPENAI_API_KEY while running the "
        "script by hand; omitting the key skips this call entirely and falls back to a "
        "mechanical description with zero network calls."
    ),
    "core/github/items_provider.py::download_artifact_to_file": (
        "Reached only from GitHub Items' Actions... > View Artifacts... > Download "
        "Selected/All (user-initiated, requires a signed-in account -- the same gate as "
        "every other write/download action in that dialog). The one deliberate exception "
        "to 'every GitHub call goes through PyGithub': the artifact endpoint 302-redirects "
        "to a signed URL on a different host, and the Authorization header is dropped by "
        "hand for that second request (never forwarded to the redirect target) rather than "
        "trusting an auto-redirect-following opener or PyGithub's private Requester "
        "internals. HTTPS-enforced on both the initial URL and the redirect target."
    ),
    "core/spotify/auth.py::_token_request": (
        "Single egress site for Spotify's OAuth 2.0 Authorization-Code-with-PKCE "
        "sign-in: POSTs a urlencoded form to accounts.spotify.com/api/token to "
        "redeem the authorization code and to refresh the access token. Reached "
        "only from an explicit user sign-in (Connect Spotify) and the lazy token "
        "refresh that a subsequent explicit browse/play action triggers -- never "
        "a silent background poll. Gated behind the future.spotify feature flag "
        "(experimental), a one-time network-access consent, and Safe-Mode refusal "
        "(auth.refuse_in_safe_mode). No client secret exists (PKCE); the injected "
        "opener stays test-only and the default performs the real request over a "
        "verified TLS context (HTTPS enforced in code) with a bounded timeout. "
        "The code_verifier travels in the POST body, never a URL."
    ),
    "core/spotify/client.py::_request": (
        "Single egress site for the Spotify Web API (search, the signed-in "
        "profile, saved shows/episodes/tracks, and playlists -- the Radio/Cast "
        "browse surfaces). Reached only from explicit user browse actions after "
        "sign-in; same future.spotify flag + one-time consent + Safe-Mode gating "
        "as the token exchange above. HTTPS-only (api.spotify.com) over a verified "
        "TLS context with a bounded timeout; the access token travels in the "
        "Authorization: Bearer header, never in the URL. The injected opener is "
        "test-only; the lazy, lock-guarded token refresh goes through the already "
        "reviewed core/spotify/auth.py::_token_request site."
    ),
}


# Egress inside SDKs, subprocesses and other external runtimes is not visible
# to the AST scan. Entries are keyed "<path>::<function>" at the integration
# point, and the audit test checks that each key still names a real function.
_NON_AST_EGRESS: dict[str, str] = {
    **SPEECH_MODEL_EGRESS,
    # The Copilot SDK native runtime and the commands a person approves for an agent.
    **AGENT_EGRESS,
    **SCAN_EGRESS,  # QUILL Scan's Granite Docling setup (uv) and offline runs
    **CAST_FIELD_CHECK_SUBPROCESS_EGRESS,  # the Cast field check's curl referee
    "core/lsp/client.py::start": (
        "None, by design: a note so nobody has to wonder. The language servers "
        "(tools/language-servers, run by the bundled tools/nodejs/node.exe, or "
        "clangd and PowerShell Editor Services when installed) are started over "
        "standard input and output with every network feature switched off in "
        "quill/core/lsp/servers.py: the JSON server fetches no schema "
        "(handledSchemaProtocols file only, schemaDownload off), the Markdown "
        "server follows no web link, and typescript-language-server runs tsserver "
        "with automatic type acquisition disabled, so npm is never run. They read "
        "the open document and its project folder and send nothing anywhere."
    ),
    "ai_packs/copilot.py::_make_invoke": (
        "The GitHub Copilot engine. The Copilot SDK 2 loads QUILL's pinned "
        "native runtime (tools/copilot/runtime.node) in-process and makes "
        "HTTPS calls to GitHub's Copilot service (api.github.com and the "
        "Copilot API hosts; gate G5 records the exact list). What is sent: the "
        "agent's instructions, the person's prompt and the document context "
        "they chose. Reached only when the person has chosen GitHub Copilot as "
        "the engine and runs an AI command; never in the background. The "
        "GitHub token is passed explicitly in the SDK's github.token option. "
        "No vendor tools are "
        "offered and every permission request is refused. Safe Mode turns AI "
        "off, so the engine never starts under it."
    ),
    "ai_packs/copilot.py::_tool_client": (
        "The same SDK 2 in-process native runtime, used for a multi-step agent "
        "task (Phase 4a). Same hosts and explicit github.token option as the "
        "entry above. What is sent: the agent's instructions, the person's "
        "instruction and follow-ups, and the results of the QUILL tools the "
        "agent calls (document text it reads); the session is offered only "
        "QUILL's own tools, every other permission kind is refused, and each "
        "edit is approved and reviewed in QUILL. Its working directory and "
        "state folder are empty per-app folders deleted after every task. "
        "Reached only when the person starts an agent task with GitHub "
        "Copilot chosen; never in the background; refused in Safe Mode."
    ),
    "core/ai/copilot_chat.py::_client": (
        "My GitHub Copilot as a hosted-AI route (codex.md 10A.12): single "
        "requests, conversations, the model list (models.list) and GitHub's "
        "quota count (account.getQuota). The client is made by the pack's own "
        "client_kwargs, so it loads the same bundled, SHA-256-pinned native "
        "runtime in-process and uses the same explicit github.token option, "
        "talking to the same "
        "GitHub hosts. What is sent: the person's prompt, the instruction text "
        "for the command (with the family text-only line), any earlier turns "
        "of the conversation kept in the app's window (resent each turn; "
        "nothing is kept by GitHub for QUILL), and any picture the person "
        "chose to ask about, as a base64 attachment. No vendor tools are "
        "offered and every permission request is refused. Reached only when "
        "My GitHub Copilot is the AI in use and the person runs an AI command, "
        "opens the model list or the Usage window; never in the background; "
        "refused in Safe Mode and on the UI thread."
    ),
}
