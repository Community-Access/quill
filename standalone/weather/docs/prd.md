# Quill Weather -- Product Requirements

**Distribution licensing:** Installed Weather editions use the QuillVille
Runtime, which includes PyMuPDF 1.28.2 under AGPL-3.0 through GLOW, although
Weather does not expose GLOW. The exact source of PyMuPDF, and of every other
GPL, LGPL or AGPL part, is published with each release
(`scripts/collect_copyleft_sources.py` writes the manifest), and portable
builds leave GLOW out. See the PyMuPDF licensing record and Licences and
Notices.

This is the complete, authoritative product-requirements document for the QUILL Weather feature set -- the weather code shared by the standalone **Quill Weather** app and **Quill Radio**, which carries the same Weather menu. It moved here from the Quill Radio PRD when Quill Weather became its own app, and 3.0.0 is that app's first public release. For what is specific to Quill Weather *as a standalone app* (its own process, tray, run-at-login, independent distribution), see the app-specific notes at the end of this document.

## Implementation status (3.2.0)

- **On-demand regional alert browsing** covers all NWS areas, individual U.S.
  states and territories, Canada, Norway, and supported MeteoAlarm countries.
  Point, postal-code, address, and zone lookup reuse the existing provider and
  coverage logic. Browsing does not enroll a place in the monitor.
- **Alert browser acceptance criteria.** Keyboard users can choose a scope,
  confirm an ambiguous match, filter alerts, inspect a hazard digest, open
  authoritative text, and copy it. Browser filters persist separately from
  monitoring filters. A provider error, partial result, or unsupported location
  must never be represented as a confirmed clear result. Earlier results kept
  after a failed refresh retain their original check time.
- **Location management.** The bundled country picker supports location discovery
  without a geocoding request. A forecast zone and a point at its centroid can
  coexist, while duplicate points or duplicate zone identifiers are rejected.
  Reordering preserves the selected place and the primary-place preference.
- **Report styles.** Compact formatting applies to hourly and daily views,
  Weather Center details, past-date display and copies, and Weather Around Me.
  Missing wind and incomplete nearby precipitation coverage are explicit.
  Screen-reader and physical Braille verification remain acceptance steps.

## Implementation status (3.0.0)

Quill Weather 3.0.0 is the first public release of the standalone app. The numbers 2.2.0, 2.2.1 and 2.3.0 were used while it was being built and were never released, so nothing in this document is "shipped in 2.x": it describes 3.0.0 and what is planned after it. Requirement ids are unchanged. Where a section below describes more than 3.0.0 builds, a **Status in 3.0.0** note says what exists and what does not, and section 33 maps this specification onto the code as it now stands.

**Delivered in 3.0.0:**

- **Weather Center** (Weather > Weather Now..., Ctrl+Shift+W) with active alerts, current conditions, the NWS period forecast (up to 14 periods), the **Hourly forecast** (up to 48 hours, United States places), the extended **Daily outlook** (up to 16 days), air quality, a locally-computed **moon almanac** (phase, illumination, moonrise, moonset), and a **two-clock time summary** (`render.time_summary`) that speaks the local time **at the searched location**, the local time **where the reviewer is**, and **when the reading was checked** -- collapsing to a single clock, with "the same time zone", when both share a UTC offset.
- **Saved friendly names in reports** -- Current conditions, Quick Weather, and local-time text use the listener's saved name for a place, with the resolved place name as the fallback. The Location chooser and alert monitoring use the same label.
- **One alert pipeline for four services** (section 33.3): the National Weather Service for the United States, Environment Canada for Canada, MET Norway for Norway and MeteoAlarm for the countries of Europe it covers, plus a National Weather Service **forecast zone or county** watched directly by its code (such as MDZ013 or MDC031). A service is asked only about places it covers. A failed check is never reported as "no alerts". A place no service covers is said to be uncovered.
- **Alert Choices** (Weather > Alert Choices...) and **Watch This Place** -- which saved places are watched, which alerts are told (Everything, Essentials, Safety or Custom, with Extreme always told unless turned off), how they are delivered, an alert sound per severity, quiet hours, and per-place snooze, watch-until, schedule and groups (section 33.4).
- **Alert Feed Status** (Weather > Alert Feed Status...) and the health tracking behind it: per place, per alert service and per data feed, so that "nothing to report" and "could not reach the service" are never the same sentence (section 33.5).
- **Open-Meteo extras and the keyless forecaster sources**: rain or snow starting soon, the next four hours at a glance, daylight against yesterday, pollen (Europe) and sea conditions (coast), **Report Fields**, **Weather Around Me**, **Next Few Hours**, and the **Forecast Sources** submenu -- the station reading, the forecasters' own discussion and hazardous weather outlook, UV, warmer or colder than usual, the severe storm outlook and tropical storms (section 33.6).
- **Weather History and Weather on a Past Date** (Weather > Weather History..., Weather > Weather on a Past Date...): the same date over up to 85 years, a date range, or one past day hour by hour; US station records and 1991-2020 normals from RCC-ACIS; cached permanently and kept inside Open-Meteo's free allowance (section 33.7).
- **Wind in the unit the country's forecasters use**, until the listener chooses one (section 33.8).
- **Damaged-settings recovery**: a Weather settings or alert-watch file that is not valid JSON, or has numbers the app cannot use, is kept beside itself, the app starts safely, and says so once (section 33.9).
- **FUX-09 and FUX-13 wording**: a first-place line shown while there is no saved place, and a failed refresh that says what the window still shows and from when (section 33.10).
- **Weather Guardian (§5.2)** -- background monitoring that **speaks newly-issued watches and warnings** (interrupting speech for Urgent and above, quiet speech for the rest, unless Alert Choices say otherwise; the severity floor and hidden events in Settings hold back speech, sound and toast too), says when the alerts it told have cleared, shows a system-tray toast, keeps running while minimized to the tray, and resumes on launch. A **severe-weather mode** tightens the check while an alert is active (default 60 s, never below the 30-second courtesy floor) and relaxes afterward -- the free-API approximation of push latency. **Pause/Resume Alert Checks** snoozes it without turning it off. The watch covers **every saved location at once** by default, one monitor state per place, with a single combined baseline summary; which places are watched is chosen in Alert Choices > Places.
- **Announcement delivery on multiple channels** -- announcements travel through the shared announcement service, reaching speech, a connected **braille display** (with burst coalescing and sticky errors), and the status line's message slot, with each channel isolated from the others' failures. **Repeat Last Announcement** and **Announcement Self-Test** are in the Command Palette (Help > Command Palette..., Ctrl+Shift+P); Help also has **Activity...** (Shift+F9) and **Repeat Last Result** (F9) (§"Standalone Quill Weather app" item 9).
- **Runs while the app is closed** -- the standalone **Quill Weather** tray app (`apps/weather.py`) runs the watch as its own process; **Options > Start Quill Weather with Windows** (per-user Run key, with **Start minimized when Windows starts**) watches from login; and an **OS-scheduled background check** (Options > Check for alerts in the background; `platform/windows/scheduled_task.py` + `core/weather/headless_check.py`) runs a short-lived `quill-weather --check-once` with **no persistent process**, toasting new alerts under the same Alert Choices.
- **An alert sounder** -- a bundled chime with settings to disable it, choose a custom `.wav` (with Play preview), set the repeat count (1-10), and, in Alert Choices, a different sound per severity -- plus a **Test Alert** that previews the whole experience (text, sound, tray, dialog), marked as a test.
- **AI, text only**: Ask... and Should I Go Out? in the AI menu, with the Weather Service's own alert words always put in front of the answer (never paraphrased by a model).
- **Tutorials** (Help > Tutorials..., twenty-five lessons in four tracks) and **every Weather verb by name** in the Command Palette.
- **Two complete Windows editions** -- a shared-runtime installer and a self-contained portable ZIP. Both contain current Weather code and bundled documentation; Check for Updates chooses the matching edition.

**Still planned / not shipped:** the full **Voice Studio (§9)** -- per-feed voices, pronunciation dictionaries and earcons beyond the single alert cue; **Weather Channels (§5.3)** and continuous generated audio; the **QUILL Alert Relay (§17)** NWWS push source (evaluated and deferred -- it needs per-user NWS credentials and an XMPP feed for only a marginal gain over the shipped fast check); condition-change monitoring (announce "now raining"); a pure OS-level *service* (no process at all until an alert); the **Alert Center** as a searchable history with a revision graph, acknowledgment and delivery history (§5.4, §10.5, §19.3); location groups as spoken feeds and a combined spoken scan (§6.7), and Travel mode (§6.8); a local SQLite database (§16 -- 3.0.0 keeps small JSON files); QuilleSync and macOS; alerts for places outside the United States, Canada, Norway and the MeteoAlarm countries; settings search (§19.5); a Weather-specific diagnostic package and raw data inspector (§21.2, §21.3); and extension-contributed alert sources inside Quill Weather (the registry exists in the shared code, but the app does not host Quillins in 3.0.0). The sections below remain the authoritative specification for those.

## QUILL Weather
### Product Requirements Document

**Working title:** QUILL Weather  
**Ecosystem:** QUILL / QuillVille  
**Document status:** Product definition and working specification; revised for Quill Weather 3.0.0, the first public release  
**Version:** 1.0 (specification), as implemented in Quill Weather 3.0.0  
**Date:** July 19, 2026; revised November 30, 2026  
**Primary platforms:** Windows first; macOS next; iOS considered in later phases  
**Product posture:** Accessibility-first, screen-reader-first, keyboard-first, local-first, provider-based, safety-conscious

---

## 1. Executive Summary

QUILL Weather transforms official weather data into an immediate, understandable, highly configurable, and delightfully accessible weather experience.

It is not merely a weather screen. It is a persistent **Weather Guardian**, an accessible **Weather Center**, a flexible **audio weather channel generator**, a location-aware **Alert Center**, and a deeply configurable **Voice Studio** built on the QUILL speech framework.

A user should be able to:

1. Add a home, work, family, travel, event, or temporary location in seconds.
2. Hear current conditions immediately.
3. Receive watches, warnings, advisories, updates, and cancellations as soon as QUILL receives them.
4. Continue receiving alerts while the main QUILL window is closed, provided QUILL Weather Guardian is running.
5. Assign different voices, engines, rates, volumes, earcons, verbosity levels, and interruption rules to different weather feeds and alert scenarios.
6. Build continuous generated audio channels from authoritative weather data.
7. Listen to a live community NOAA Weather Radio stream when one is available.
8. Understand where every piece of weather information came from, when it was issued, when it was last checked, and whether it may be stale.
9. Use every major feature without sight, without a mouse, and without needing to interpret a visual map.

The initial primary data provider will be the United States National Weather Service at `api.weather.gov`. The NWS API provides forecasts, hourly forecasts, observations, alerts, zones, stations, and grid data as open government data. It is cache-aware, supports conditional requests, and requires an identifying User-Agent. NWS recommends requesting alert updates no more frequently than every 30 seconds.

For faster alerts, a later QUILL Alert Relay can subscribe to the NOAA Weather Wire Service Open Interface. NWS describes NWWS as its fastest method for receiving text alerts and weather products, generally within 10 seconds of issuance. The relay will reconcile those pushed products with the public NWS alerts API and deliver normalized updates to subscribed QUILL clients.

QUILL Weather must never imply that it replaces Wireless Emergency Alerts, a physical NOAA Weather Radio, local emergency instructions, or other official safety channels. It is an additional accessible delivery and interpretation tool.

---

## 2. Product Vision

### 2.1 Vision statement

> Weather should never be hidden behind a map, buried in a dashboard, delayed by an inaccessible workflow, or spoken in a voice the user cannot understand.

QUILL Weather meets people where they are. It provides as much or as little weather information as the user wants, in the voice they choose, for the places and people they care about.

### 2.2 Product promise

QUILL Weather makes five promises:

#### Everything can be reached

Every location, alert, forecast period, setting, history item, source status, and audio control is keyboard accessible and represented through native or predictably accessible controls.

#### Important state is never hidden

An alert’s status, severity, urgency, certainty, effective time, expiration, affected area, source, update history, and delivery state are available as text and speech. Color, icon, animation, and screen position are never the only means of conveying meaning.

#### Official information remains official

QUILL preserves the source alert, its identifiers, its lifecycle, and its authoritative text. QUILL may organize or deterministically summarize information, but it will not silently rewrite emergency instructions.

#### The user controls the voice

Different weather content can use different QUILL speech providers, voices, rates, pitches, volumes, pronunciation dictionaries, earcons, and interruption behaviors.

#### Fast does not mean careless

QUILL prioritizes alert speed while using deduplication, update reconciliation, source freshness, delivery logging, and transparent fallback behavior.

---

## 3. Goals

### 3.1 Primary goals

1. Provide fast access to official current conditions, forecasts, and alerts.
2. Keep monitoring selected locations while QUILL Weather Guardian is running.
3. Deliver new, updated, escalated, downgraded, extended, and cancelled alerts without forcing the user to open the main window.
4. Allow unlimited saved locations, subject only to practical local storage and service limits.
5. Support location groups and multi-location weather feeds.
6. Generate highly configurable spoken weather channels from structured data.
7. Provide per-feed, per-content, per-location, and per-alert speech scenarios.
8. Integrate naturally with the existing QUILL speech provider and voice framework.
9. Preserve raw provider data and normalize it into a stable internal weather model.
10. Work without a QUILL account in local mode.
11. Use QuilleSync optionally for encrypted synchronization of saved locations, feed definitions, voice mappings, alert rules, and preferences.
12. Support live NOAA Weather Radio stream catalog entries without making live audio a prerequisite for weather or alert availability.
13. Provide strong diagnostics and a human-readable event history.

### 3.2 Success measures

QUILL Weather will be considered successful when:

- A new user can add a location and hear current conditions within 30 seconds of launching the feature.
- A returning user can hear the primary location’s current conditions within 3 seconds when fresh cached data is available.
- The alert monitor operates while the main window is closed.
- A new alert is announced within one polling cycle in local API mode.
- A relay-delivered alert is normally announced within 15 seconds of relay receipt.
- Alert updates do not produce duplicate announcements unless the user has chosen repeat behavior.
- Every alert action can be completed with a keyboard and screen reader.
- Voice routing works independently for routine weather, watches, warnings, emergency instructions, and system status.
- Source freshness and failure states are always understandable.
- No emergency alert content is replaced by an unmarked generative summary.

---

## 4. Non-Goals

The initial product will not:

1. Claim to be a certified emergency warning receiver.
2. Replace Wireless Emergency Alerts, local emergency management, a physical NOAA Weather Radio, or instructions from public safety officials.
3. Activate the Emergency Alert System.
4. Generate meteorological predictions independent of official providers.
5. Use generative AI to rewrite life-safety instructions as the only presented version.
6. Promise a live NOAA audio stream for every city or transmitter.
7. Require an account, subscription, or cloud relay for basic weather access.
8. Require visual map interaction.
9. Attempt to provide global forecast coverage in the first release.
10. Store continuous precise-location history by default.
11. Treat all provider values as equally current or equally reliable.
12. Infer missing observations or alert instructions and present the inference as source data.

---

## 5. Product Components

### 5.1 QUILL Weather Center

The main accessible weather workspace.

Primary sections:

- Weather Now
- Active Alerts
- Forecast Timeline
- Hourly Conditions
- Weather Details
- Saved Locations
- Location Groups
- Weather Feeds
- NOAA Weather Radio Explorer
- Alert History
- Voice Studio
- Settings
- Source and System Status
- Diagnostics

The Weather Center will use a simple semantic structure with predictable headings, lists, property views, and command menus. Users can choose a compact view or detailed view.

> **Status in 3.0.0.** The Weather Center is one window, opened by Weather > Weather Now... (Ctrl+Shift+W) or, with focus on the alerts, by Weather > Active Alerts... (Ctrl+Shift+Alt+A). From the top it holds a **Location** chooser with **Refresh** (Alt+R), **Add Location...** (Alt+A), **Remove Location** and **Settings...** (Alt+S) buttons; the **Active Alerts** list with the selected alert's full official text beneath it; **Current conditions**; the **Forecast** list with the selected period's detail; the **Hourly forecast**; the **Daily outlook (extended)**; and a read-only source and freshness status line. Each list keeps the reader's row across a refresh. In the Quill Weather app (and in Quill Radio, which carries the same Weather menu) it is an ordinary window listed in the Window menu; a host with no Window menu shows it as a dialog. Saved Locations is the Location chooser, and Source and System Status is Weather > Alert Feed Status.... Location Groups as a section, Weather Feeds, Alert History, Voice Studio, Diagnostics and a compact/detailed switch are planned and not shipped.

### 5.2 Weather Guardian

A lightweight background process responsible for:

- Alert monitoring
- Forecast refresh scheduling
- Tray presence
- OS notifications
- Speech and earcon delivery
- Feed refreshes
- Relay connectivity
- Network recovery
- Stale-data detection
- Alert lifecycle reconciliation
- Delivery history

Weather Guardian starts with the user only when explicitly enabled. It does not require administrator privileges.

Closing the Weather Center does not close Weather Guardian. Exiting Weather Guardian requires an explicit Exit Monitoring command.

> **Status in 3.0.0.** Closing the Weather Center never stops the watch. In Quill Weather the Weather Guardian is the app itself: its Close button tucks the window into the tray and keeps monitoring while **Options > Close button keeps monitoring in the tray** (Ctrl+Alt+C) is checked (it is by default), **File > Minimize to Tray** (Ctrl+W) does the same on request, and only **File > Exit** (Ctrl+Q), or the Close button while that option is off, quits it. Turning the watch off without quitting is **Weather > Stop Weather Monitoring** (Ctrl+Alt+Shift+M). It starts with Windows only when **Options > Start Quill Weather with Windows** (Ctrl+Alt+W) is checked, and never needs administrator rights. Relay connectivity and delivery history, in the list above, are not built.

### 5.3 Weather Channels

A Weather Channel is a generated audio feed assembled from selected structured content.

Example channel:

1. Channel identification
2. Active critical alerts
3. Current conditions
4. Next six hours
5. Today and tonight
6. Extended forecast
7. Hazardous weather outlook
8. NOAA Weather Radio transmitter information
9. Last-update status
10. Repeat after a configured interval

Channels can be played on demand or continuously. New alerts can interrupt or queue according to the channel’s alert policy.

> **Status in 3.0.0.** Not shipped. Quill Weather has no generated audio channel; what it says is routed through the user's screen reader and braille display by the shared announcement service.

### 5.4 Alert Center

A complete, searchable history and current-state view for all monitored locations.

It distinguishes:

- New alert
- Updated alert
- Escalated alert
- Downgraded alert
- Extended alert
- Area changed
- Instructions changed
- Corrected alert
- Cancelled alert
- Expired alert
- Test message
- Unknown lifecycle event

The Alert Center preserves alert revisions and clearly identifies what changed.

> **Status in 3.0.0.** The shipped counterpart is the Weather Center's **Active Alerts** list (one line per alert: event, area, tier) with the full official text under it, and Weather > Alert Feed Status..., which keeps the last alerts each service provided, marked last known when old. A new alert and a cleared alert are the only lifecycle events Quill Weather distinguishes in 3.0.0. A searchable history, revisions and the other lifecycle events in the list above are planned.

### 5.5 Voice Studio

The configuration surface for weather speech scenarios.

Voice Studio allows the user to assign voices and behaviors by:

- Feed
- Location
- Location group
- Content type
- Alert event
- Alert severity
- Alert urgency
- Alert certainty
- Alert lifecycle event
- Language
- Time of day
- Foreground or background state
- Headphones or speakers, where supported
- Routine, important, urgent, or critical priority

> **Status in 3.0.0.** Not shipped as a Voice Studio. Alert Choices (section 33.4) decide *whether and how loudly* an alert is told -- speak and interrupt, speak quietly, sound only, or list only, with a different sound for each severity -- but the voice itself is the user's screen reader's.

### 5.6 NOAA Weather Radio Explorer

A searchable transmitter and stream catalog containing:

- Call sign
- Transmitter city and state
- Frequency
- Counties served
- SAME codes
- Coverage notes
- Operational status
- NWS office
- Community audio stream, when available
- Stream provider
- Stream last verified time
- Stream health
- Official or community provenance
- Receiver-node information, when applicable

> **Status in 3.0.0.** Weather > Find your Local NOAA Weather Radio Station (Ctrl+Alt+N) and Weather > Update NOAA Weather Radio Directory (Ctrl+Alt+Shift+N) are shipped, through the WeatherIndex directory of section 18.5; both, and their Command Palette rows, belong to the **NOAA Weather Radio** area of Options > Customize Features... and disappear when it is off. Quill Weather has no audio engine, so Find says which station is nearest the primary place and sends the listener to Quill Radio to play it (Quill Radio's own row says Listen and plays it). The searchable Explorer itself is Quill Radio's Browse tree.

QUILL must clearly differentiate:

- Official NWR transmitter metadata
- Official NWS data
- Community-operated audio streams
- QUILL-generated weather audio

---

## 6. Core User Experiences

### 6.1 First launch

On first launch, QUILL Weather asks one accessible question:

> Which location would you like to use first?

Available methods:

- Enter city and state
- Enter ZIP code
- Enter an address
- Use current location
- Enter latitude and longitude
- Search by county
- Search by NOAA Weather Radio call sign
- Skip and explore sample data

The user reviews resolved choices before saving. QUILL announces ambiguities such as multiple cities with the same name.

After selection, QUILL immediately presents:

- Location name
- Current conditions
- Active alert count
- Next forecast period
- Data source
- Last update time

The user is then offered an optional, clearly explained choice to enable Weather Guardian at sign-in.

> **Status in 3.0.0.** While there is no saved place, the main window shows a line above its buttons -- "No weather location yet." followed by the Add Location key (Alt+A) and what it needs -- and takes launch focus (FUX-09); the first saved place hides it. A tray-started app with no place speaks the line once. Add Location accepts a ZIP code, city, county, address, a bare `latitude,longitude`, or a zone or county code; it presents the matches, and the first place saved becomes primary. Sample data, "current location" and NOAA call-sign search are not built. While no watch setting has ever been saved, the alert watch starts by itself for a saved place, whether it was saved before launch or is the first place saved in the running app; a watch the listener has turned off stays off. Start Quill Weather with Windows stays off until the listener checks it.

### 6.2 Quick Weather

A configurable global command speaks:

- Location
- Temperature
- Feels-like temperature, when meaningful
- Current condition
- Wind
- Active alert count
- Next meaningful forecast change
- Data age

Example:

> Phoenix. 108 degrees, feels like 112. Mostly sunny. Southwest wind 8 miles per hour. One Excessive Heat Warning is active. Conditions were updated 6 minutes ago.

The quick response must be deterministic and configurable.

> **Status in 3.0.0.** Weather > Quick Weather (Ctrl+Shift+Q) speaks one line for the primary place without opening a window; with no place it opens Add Location. What the line includes is chosen in Settings under "Quick Weather line includes": feels-like temperature, wind, humidity (off by default), active alert count and data age. The alert count and the most urgent alert follow the same severity floor and hidden events as Weather Now. The data age comes last ("This reading is from just now.", "This reading is 12 minutes old."), from the station's own observation time when there is one. The local time at the place is added when "Current local time at the location" is on. It skips the hourly pull.

### 6.3 Active alert arrival

When a new alert arrives:

1. Weather Guardian validates and normalizes it.
2. The alert is matched against monitored locations and alert rules.
3. QUILL deduplicates it against existing revisions.
4. QUILL determines its priority scenario.
5. The configured earcon plays.
6. The configured voice announces the headline.
7. An accessible OS notification appears when enabled.
8. The system tray state changes.
9. The Alert Center records receipt and delivery.
10. The user can open details, repeat, acknowledge, snooze allowed repeats, or move directly to instructions.

Example spoken sequence:

> Weather Warning. Tornado Warning for Pima County, including the Tucson area, until 4:45 PM. Take shelter now. Press the configured Alert Details command for the complete official message.

For warnings where the official message contains instructions, the user must be able to hear those instructions immediately without navigating through unrelated details.

> **Status in 3.0.0.** When the watch finds a new alert it plays the alert sound for its severity, speaks "New weather alert for <place>: <event> for <area>. <headline>" (interrupting for Urgent and above; several new alerts are spoken as a count and the most urgent), shows a tray toast titled "Weather alert: <event>", and updates the tray tooltip. The full official text, instructions first, is in the Weather Center's Selected alert box. Acknowledge, Snooze repeats, "Alert Details" and "Repeat" commands per alert are not built; **Help > Repeat Last Result** (F9) and the Command Palette's Repeat Last Announcement repeat what was said, and a *place* can be snoozed in Alert Choices.

### 6.4 Alert update

An update must not be treated as a duplicate merely because the event name is unchanged.

QUILL compares:

- Headline
- Severity
- Urgency
- Certainty
- Effective, onset, expiration, and end times
- Area description
- Geometry and geocodes
- Description
- Instruction
- Response type
- Event codes
- References
- Parameters
- Sender and issuing office

The announcement can say:

> Update to the Tornado Warning for Pima County. The warning now expires at 5:15 PM. The affected area has expanded eastward. Instructions remain unchanged.

A user can choose:

- Headline only
- Changes only
- Changes plus instructions
- Entire updated alert
- Silent log for low-priority updates

> **Status in 3.0.0.** An alert is recognised by its identifier: an update that carries a new identifier is announced as a new alert, and a repeat of one already told is not announced again. Field-by-field comparison and the announcement styles above are not built.

### 6.5 All-clear behavior

When an alert is cancelled or expires:

- The Alert Center updates immediately.
- The tray state is recalculated.
- The user’s configured all-clear scenario runs.
- QUILL never says “all clear” unless the source explicitly supports that interpretation.
- Default wording is factual:

> The Severe Thunderstorm Warning for Maricopa County has expired. Two other advisories remain active.

> **Status in 3.0.0.** When every alert the listener was told about has gone and none remain, the watch says "Weather alerts for <place> have cleared. No active alerts now." Alerts that Alert Choices or the Settings filters held back are never counted, and a failed check never produces it (section 33.5). The summary after the watch starts says "No active alerts right now." for places with nothing active; Quill Weather never says "all clear".

### 6.6 Continuous weather channel

A user starts “Home Weather Radio.”

QUILL generates a continuous audio experience using a selected program clock. Routine content repeats at user-defined intervals, but only changed content needs to be spoken on every cycle.

A new warning can:

- Interrupt immediately
- Finish the current sentence, then interrupt
- Finish the current segment, then interrupt
- Queue behind current content
- Announce headline only and offer details

Critical alerts default to immediate interruption, but the user retains control.

> **Status in 3.0.0.** Not shipped (see section 5.3).

### 6.7 Multi-location monitoring

A user creates a group named “Family” containing:

- Home
- Keri
- David
- Brian

The group can use:

- One shared voice profile
- A unique location-identification voice
- A critical-alert voice
- Different quiet-hour rules
- A combined scan feed

Example:

> Family Weather Scan. Phoenix has one warning. Tucson has no active alerts. Austin has a Heat Advisory.

> **Status in 3.0.0.** Multi-location *monitoring* is shipped; spoken group feeds are not. Every saved place is watched unless switched off. In Alert Choices > Places, a place can be given **groups** (such as Family or Travel) that can be watched or stopped together, and the combined start summary names the places and how many alerts each has ("Weather monitoring on for 3 places: Tucson, Boston, and Reno. No active alerts right now."). Shared voice profiles, quiet hours per group and a spoken scan are planned.

### 6.8 Travel mode

Travel mode can monitor:

- The current OS-provided location
- A destination
- Saved locations
- A configurable corridor or set of waypoints in a later release

Current location is sampled only with permission. Precise location history is not retained unless the user explicitly enables it.

> **Status in 3.0.0.** Travel mode as such is not built. The nearest shipped features are Alert Choices > Places > **Watch the selected place until** (a switched-off place is watched for a while and then ends by itself and says so once) and the schedule per place. Quill Weather never reads the operating system's location.

---

## 7. Location Model

### 7.1 Location types

QUILL supports:

- Fixed point
- Address
- City
- ZIP code
- County
- NWS forecast zone
- Fire weather zone
- Marine zone
- State or territory
- Current location
- Temporary location
- NOAA Weather Radio transmitter
- Custom latitude and longitude
- Location group

> **Status in 3.0.0.** Shipped as saved places: a city, ZIP code, county or address (through the search), custom latitude and longitude, and a United States **forecast zone or county** typed as its code (two letters, Z or C, three digits: MDZ013, MDC031). Fire and marine zones, state or territory, current location, temporary location, NWR transmitter and location group as place types are not separate types in 3.0.0.

### 7.2 Location record

Each saved location includes:

```json
{
  "id": "loc_uuid",
  "display_name": "Home",
  "resolved_name": "Phoenix, Arizona",
  "latitude": 33.4484,
  "longitude": -112.0740,
  "timezone": "America/Phoenix",
  "country": "US",
  "state": "AZ",
  "county_name": "Maricopa",
  "county_zone": "AZC013",
  "forecast_zone": "AZZ543",
  "fire_zone": null,
  "marine_zone": null,
  "nws_office": "PSR",
  "grid_x": 159,
  "grid_y": 57,
  "forecast_url": "...",
  "hourly_forecast_url": "...",
  "grid_data_url": "...",
  "observation_station_ids": [],
  "nwr_transmitters": [],
  "source_resolved_at": "2026-07-19T17:00:00Z",
  "privacy_classification": "precise",
  "sync_enabled": false
}
```

Actual provider URLs are stored as provider-owned metadata and can be refreshed.

> **Status in 3.0.0.** A saved place (`weather_locations.json`) holds an id, the friendly name, the resolved name, latitude and longitude, state, what was typed, an optional `zone_id` and an ISO country code. The country code picks the default wind unit (section 33.8); the zone id makes the alert check ask for the whole zone or county. Time zone, office, grid and station metadata are looked up on each report rather than stored. Places keep their order, one is primary (the one Quick Weather, the Weather Center and the Open-Meteo commands start from), and the Weather Center's Location chooser picks the primary.

### 7.3 Location resolution

The NWS API requires latitude and longitude for point metadata and does not provide general address geocoding. QUILL therefore uses a pluggable Geocoder Provider interface.

Resolution sequence:

1. Use exact coordinates when supplied.
2. Use OS location services when requested.
3. Use the configured geocoder for addresses, cities, and ZIP codes.
4. Present ambiguous results for user selection.
5. Resolve coordinates through the NWS `/points/{lat},{lon}` endpoint.
6. Cache point-to-grid metadata because it changes infrequently.
7. Discover forecast URLs, zones, office, grid, and nearby stations.
8. Resolve NWR transmitter coverage separately.

> **Status in 3.0.0.** The geocoder is OpenStreetMap's keyless Nominatim search, worldwide, with ambiguous matches listed for the listener to choose; a bare `latitude,longitude` is used as typed with no request; a zone or county code is looked up once at the Weather Service. Forecasts for places in the United States come from the Weather Service point lookup; everywhere else the Open-Meteo forecast is used, and the report says which source it came from in its status line. Alerts come from whichever service covers the place (section 33.3).

### 7.4 Location privacy

- No current-location access without explicit permission.
- No continuous location history by default.
- Saved precise coordinates are classified as sensitive application data.
- Local protection uses operating-system secure storage where appropriate.
- QuilleSync synchronization is optional.
- A future encrypted sync design must avoid exposing precise locations to the sync operator.
- Users can sync a coarse county or zone instead of an exact point.
- Removing a location offers to remove its weather history and cached coordinate metadata.

> **Status in 3.0.0.** Local-first with no account; no continuous location history; saved places are plain data in the user's data folder, not in operating-system secure storage. Removing a location (the Weather Center's **Remove Location** button, or Delete in the Location list) asks first -- "Remove <place> from your saved locations?", with **No** as the default, so Enter and Escape both keep it and "Kept the location." is said -- and does not yet offer to remove cached history.

### 7.5 Suggest My Location (3.0.3)

Owner decision, 2026-12-10, adapted from the BTSpeak edition's Current Location:
offer the town an internet connection appears to come from as a **suggestion**,
never a decision. BTSpeak looks the place up and makes it the default in one
keystroke, with no question and no review, and caches the internet address and
provider; the Windows edition does neither.

- **Only on a press.** A **Suggest My Location** button (Alt+M) in Add Weather
  Location, beside Search. Never automatic, never at launch. The first-run line
  and the Weather Center's empty state name it.
- **Ask first.** Before the first lookup, a native question says what is sent
  and to whom, with **Don't Look Up** the default (Enter and Escape both decline)
  and a **Don't ask me again** box, the shape of QUILL Scan's ask-before-sending
  question. The choice is the setting `suggest_location_ask_first` (default on),
  shown as **Ask before each Suggest My Location request** in Settings, General.
- **What is sent, to whom.** One HTTPS GET to `https://ipapi.co/json/`, then
  `https://ipwho.is/` only when the first fails, refuses (403 or 429) or reports
  a rate limit under HTTP 200. Both are keyless; the request carries the app's
  normal User-Agent and nothing else. Both go through Weather's one reviewed
  HTTPS chokepoint (`_http.http_json`), so the egress audit's existing row covers
  them, with the hosts named in its reason. Six-second limit per service.
- **What is read and kept.** Only latitude, longitude, city, region and country.
  A reply without usable coordinates (missing, out of range, not finite, or 0,0)
  gives no suggestion. The internet address and provider in the reply are never
  read; nothing is cached, stored or logged unless the person adds the place.
- **How it is offered.** As an ordinary search result at the top of Results,
  selected, labelled "<city>, <region>, <country> (approximate)", with focus moved
  to it so the screen reader reads it; the app then says only "Suggested from
  your internet address. Add Selected saves it." (GATE-13). Adding it saves a
  normal place, named by the Friendly name or by the town without
  "(approximate)". A saved place within 25 km is named instead of offered again.
- **Failures** are one plain sentence each, and leave the window as it was:
  offline, both services busy, or no usable place. Safe Mode refuses before any
  request; the button stays reachable and says so. Neither button is ever left
  disabled, and the Suggest button is never disabled, so focus never jumps.
- **Acceptance.** Tests cover both providers' replies, the rate limit under 200,
  fallback, offline, busy, unusable replies, Safe Mode, declining, Don't ask me
  again, a nearby saved place, the saved name, and that the address is never kept.

---

## 8. Weather Feed Model

### 8.1 Feed definition

> **Status in 3.0.0.** Weather Feeds (sections 8 and 9) are specification only: nothing in Quill Weather 3.0.0 builds a feed, segment, per-feed voice or speech scenario. The shipped reports (Weather Now, Quick Weather, Next Few Hours, Weather Around Me, the Forecast Sources) are the content that segments would later reuse.

A feed is a named weather experience containing one or more locations and one or more content segments.

Example feed types:

- Quick Weather
- Home Weather Radio
- Morning Briefing
- Evening Outlook
- Family Alert Scan
- Travel Watch
- Severe Weather Only
- Marine Weather
- Fire Weather
- NOAA Radio Stream
- Custom

### 8.2 Feed record

```json
{
  "id": "feed_uuid",
  "name": "Home Weather Radio",
  "locations": ["loc_home"],
  "segments": [
    "identity",
    "critical_alerts",
    "current_conditions",
    "next_six_hours",
    "today_tonight",
    "extended_forecast",
    "hazardous_outlook",
    "source_status"
  ],
  "repeat_interval_minutes": 15,
  "speak_only_changes_after_first_cycle": true,
  "alert_interruption_policy": "critical_immediate",
  "voice_profile_id": "voice_home_radio",
  "output_device_id": "default",
  "live_stream_fallback_policy": "generated_audio",
  "enabled": true
}
```

### 8.3 Content segments

Supported segment types include:

- Feed identification
- Location identification
- Active alert summary
- Critical alert details
- Current conditions
- Observation details
- Feels-like conditions
- Today
- Tonight
- Next period
- Next 3, 6, 12, or 24 hours
- Hourly precipitation timeline
- Temperature trend
- Wind trend
- Visibility
- Humidity and dew point
- Sunrise and sunset, through an appropriate provider
- Extended forecast
- Hazardous weather outlook
- Text products
- Marine forecast
- Fire weather forecast
- Air quality, through an appropriate provider
- NWR transmitter details
- Live stream
- Source and freshness status
- Custom deterministic template

Every segment exposes:

- Source
- Issue/update time
- Valid time range
- Data age
- Missing-field behavior
- Speech template
- Voice scenario
- Repeat policy
- Change detection policy

---

## 9. Voice and Speech Scenario Framework

### 9.1 Design principle

The QUILL speech framework is not merely a text-to-speech output switch. For QUILL Weather it becomes a **scenario router**.

A scenario answers:

- What is being spoken?
- Why is it being spoken?
- For which feed and location?
- How important is it?
- Which provider and voice should speak it?
- At what rate, pitch, volume, and language?
- Which pronunciation rules apply?
- What should it interrupt?
- Should an earcon play?
- Should the full source text or a concise deterministic version be spoken?
- Can it repeat?
- What happens if the selected voice is unavailable?

### 9.2 Speech scopes

Rules can be assigned at these levels, from broadest to most specific:

1. Global QUILL default
2. QUILL Weather default
3. Output device
4. Feed
5. Location group
6. Location
7. Content type
8. Alert priority
9. Alert event type
10. Alert lifecycle event
11. Language
12. Temporary session override

The most specific enabled rule wins. The resolved rule is inspectable.

### 9.3 Voice scenario record

```json
{
  "id": "scenario_uuid",
  "name": "Critical Warning Voice",
  "match": {
    "content_domain": "alert",
    "severity": ["Extreme", "Severe"],
    "urgency": ["Immediate", "Expected"],
    "event_types": ["Tornado Warning", "Flash Flood Warning"],
    "feed_ids": ["*"],
    "location_ids": ["*"]
  },
  "speech": {
    "provider_id": "sapi5",
    "voice_id": "Microsoft David Desktop",
    "rate": -1,
    "pitch": 0,
    "volume": 100,
    "language": "en-US",
    "pronunciation_dictionary_id": "weather_terms",
    "number_style": "natural",
    "time_style": "local_explicit",
    "units_style": "spoken_full"
  },
  "presentation": {
    "earcon_id": "warning_critical",
    "earcon_before": true,
    "earcon_after": false,
    "priority": "critical",
    "interruption": "immediate",
    "duck_other_audio_percent": 80,
    "repeat_policy": "until_acknowledged_or_changed",
    "repeat_interval_minutes": 5,
    "maximum_repeats": 3
  },
  "fallbacks": [
    "weather_default_voice",
    "system_default_voice",
    "screen_reader_announcement"
  ]
}
```

### 9.4 Recommended built-in scenarios

QUILL ships with editable defaults:

- Routine Conditions
- Forecast Narrator
- Watch Announcement
- Warning Announcement
- Immediate Life-Safety Warning
- Alert Update
- Alert Cancellation or Expiration
- Location Identification
- Source and Freshness Status
- System Error
- Live Stream Identification
- Spanish Alert
- Test Alert

### 9.5 Per-feed voices

A user can make each generated feed sound distinct.

Example:

- Home Weather Radio: Piper voice A
- Family Alert Scan: SAPI voice B
- Travel Watch: eSpeak NG voice C
- Tornado and Flash Flood Warnings: high-clarity SAPI voice D
- System and source errors: QUILL system voice
- Spanish CAP content: Spanish-capable provider voice

A feed may also use multiple voices internally:

- Announcer voice for headings
- Forecast voice for routine content
- Warning voice for urgent content
- Location voice for each city
- Status voice for source and freshness messages

### 9.6 Speech rendering rules

The renderer must correctly handle:

- Temperature symbols
- Units
- Decimal values
- Percentages
- Wind directions
- Cardinal and intercardinal abbreviations
- Time zones
- UTC versus local time
- SAME and NWS codes
- Call signs
- County and parish names
- Highway names
- Coordinates
- Acronyms
- Meteorological abbreviations
- VTEC codes in expert mode
- Repeated punctuation
- URLs, which are omitted from routine speech unless requested

Examples:

- `WSW 8 mph` becomes “west southwest wind at 8 miles per hour.”
- `40%` becomes “a 40 percent chance.”
- `AZC013` is normally spoken as “Maricopa County,” with the code available in details.
- `KPHX` can be spoken as “K P H X” or “Phoenix Sky Harbor,” based on context.

### 9.7 Pronunciation dictionaries

Weather Voice Studio supports:

- Global dictionary
- Provider-specific dictionary
- Voice-specific dictionary
- Location dictionary
- Feed dictionary
- Alert dictionary

Users can correct local names without modifying source text.

### 9.8 Voice failure behavior

If a selected voice or engine fails:

1. Try the configured fallback voice.
2. Try the QUILL Weather default voice.
3. Try the system default voice.
4. Send an accessible screen-reader or OS notification.
5. Log the failure.
6. Never silently discard a critical alert.

---

## 10. Alert Architecture

### 10.1 Alert sources

#### Initial source: NWS Alerts API

Default endpoint patterns include:

- Active alerts for a point
- Active alerts for a county or forecast zone
- Active alerts for a state
- Individual alert retrieval
- Alert type metadata

The default local polling interval is 30 seconds, matching NWS guidance not to request alert updates more frequently.

> **Status in 3.0.0.** The 30 seconds is a floor, not the default. Quill Weather checks every **10 minutes** (the watch settings file keeps the interval, 5 to 120 minutes; no window sets it, and the start summary says it as "every 10 minutes") and, while any alert is active, every **60 seconds** (the start summary says "every minute"; never below 30 seconds). The OS-scheduled background check follows the same interval. Active alerts for a point, and for a county or forecast zone by code, are shipped; alerts for a state, individual alert retrieval and alert type metadata are not used.

#### Sources in 3.0.0

Quill Weather asks only the services that cover a place (`quill/core/weather/coverage.py`), in this order, and shows each one's required credit in About, in the alert's own details and in the user guide:

| Source | Covers | Words and format | How often |
| --- | --- | --- | --- |
| National Weather Service (`nws.py`) | The United States and its territories, and a forecast zone or county typed as a code | CAP fields as issued; Extreme, Severe, Moderate, Minor | Every watch check |
| Environment Canada (`eccc.py`) | Canada (a coarse outline of the border) | The alert's words exactly as issued, English or French by the system language; severity from the alert's colour and stated impact | Remembered for a minute |
| MET Norway (`met_no.py`) | Norway, Svalbard and Jan Mayen | Norwegian or English by the system language, with each alert's CAP file fetched once | Never faster than every 10 minutes (its terms) |
| MeteoAlarm (`meteoalarm.py`) | Europe's national services, except Norway | The issuer's own words in the language chosen, naming the national service and when it was issued, with the MeteoAlarm disclaimer | Every 5 minutes while a MeteoAlarm place is watched, and only while Quill Weather is running |

A shared CAP 1.2 reader (`cap.py`, using the safe XML parser) turns every non-NWS message into the same alert the National Weather Service produces; test and exercise messages, cancellations and expired alerts are never shown as live. The merging and the failure rules are in section 33.3.

#### Optional fast source: QUILL Alert Relay

The relay can receive NOAA Weather Wire Service products through NWWS-OI, which requires NWS-issued credentials and an XMPP client. The relay:

- Receives pushed products
- Parses CAP and text products
- Normalizes alert messages
- Matches zone subscriptions
- Pushes updates to clients
- Reconciles against the NWS API
- Falls back to public API polling
- Reports relay status and latency

#### Future source: FEMA IPAWS

A future provider may add FEMA IPAWS for non-weather and broader all-hazards alerts, subject to access requirements, agreements, testing, and explicit provenance.

### 10.2 Local-first and relay modes

#### Local mode

- No account required
- Client communicates directly with official NWS endpoints
- Alert polling no more frequent than every 30 seconds
- Uses conditional requests and provider caching guidance
- Best privacy
- Slight polling delay

#### Relay-assisted mode

- Optional
- Uses coarse zones or opaque subscriptions where possible
- Receives server-pushed alert changes
- Falls back locally if relay is unavailable
- Does not require the relay to store exact addresses
- Shows connection and last-message status

#### Hybrid mode

Recommended default after the relay is production ready:

- Relay for speed
- NWS API for verification and reconciliation
- Local cache for continuity
- Independent periodic checks to detect missed messages

> **Status in 3.0.0.** Local mode only. There is no relay, no relay mode and no hybrid mode; the shipped fast check (section 10.1) is the approximation. No account is needed for any of it.

### 10.3 Alert normalization

The normalized alert model must preserve at least:

```json
{
  "provider": "nws",
  "source_id": "official-alert-id",
  "status": "Actual",
  "message_type": "Alert",
  "scope": "Public",
  "sent": "...",
  "effective": "...",
  "onset": "...",
  "expires": "...",
  "ends": "...",
  "event": "Flash Flood Warning",
  "sender": "...",
  "sender_name": "...",
  "headline": "...",
  "description": "...",
  "instruction": "...",
  "response": "Shelter",
  "urgency": "Immediate",
  "severity": "Severe",
  "certainty": "Observed",
  "area_description": "...",
  "geometry": {},
  "geocodes": {},
  "affected_zones": [],
  "references": [],
  "parameters": {},
  "language": "en-US",
  "raw_payload_hash": "...",
  "received_at": "...",
  "normalized_at": "..."
}
```

Raw payloads are retained according to the user’s history setting so developers and users can verify interpretation.

### 10.4 Alert matching

An alert can match a location through:

- Direct point query result
- Point-in-polygon calculation
- County or zone code
- Forecast zone
- Fire zone
- Marine zone
- State or territory
- NWR SAME code
- Explicit user rule

Where geometry and zone matching disagree, QUILL records the discrepancy and follows a configurable conservative policy. Default behavior favors notifying the user rather than suppressing a potentially relevant warning.

> **Status in 3.0.0.** A saved point is matched by asking the service for the alerts that cover that point (the Weather Service by point; Environment Canada by testing the point against each alert's areas; MeteoAlarm by the area codes of the place's country, found once and remembered); a place saved as a zone or county code is asked by that code. SAME codes, fire and marine zone matching and a discrepancy record are not built. Where the Weather Service says a point is out of bounds (near the Canadian border the coarse outlines overlap), that is read as "not covered", remembered for a month, and never shown as a failure.

### 10.5 Alert lifecycle and deduplication

QUILL uses:

- Official alert ID
- Message type
- References
- Event code
- Sender
- Sent time
- Payload hash
- Geometry/geocode changes
- Expiration changes

A revision graph links all related alert versions.

A repeated provider response with no meaningful change is not reannounced unless the user selected periodic reminders.

> **Status in 3.0.0.** Alerts are deduplicated per place by the issuer's identifier, and the first check after the watch starts is a silent baseline that is summarised once. The list of alert ids already told is saved (`weather_notified.json`) so the OS-scheduled check never toasts an alert the window already spoke. There is no revision graph and no periodic reminder.

### 10.6 Alert priority model

QUILL does not reduce urgency, severity, and certainty to a single hidden number. It preserves all three.

For delivery, QUILL computes a transparent priority tier:

- Critical
- Urgent
- Important
- Advisory
- Informational
- Test

Users can inspect why a tier was selected.

The default mapping considers:

- Event type
- Severity
- Urgency
- Certainty
- Response type
- Observed versus forecast condition
- User rules
- Location role
- Time of day
- Lifecycle event

> **Status in 3.0.0.** The tier is computed by `WeatherAlert.tier` from severity and urgency alone and never suppresses: **Critical** (Extreme and Immediate or Expected), **Urgent** (Severe and Immediate or Expected), **Important** (other Extreme or Severe), **Advisory** (Moderate) and **Informational**. The Active Alerts list is ordered by it and shows it on each row. There is no Test tier; the Test Alert command marks itself in words. Event type and the user's choices act on delivery through Alert Choices, not on the tier.

### 10.7 Notification actions

An accessible notification can offer:

- Hear headline
- Hear official instructions
- Hear full alert
- Open Alert Center
- Acknowledge
- Repeat
- Snooze reminders
- Copy official text
- View source details
- Switch to affected location
- Start the related weather feed

> **Status in 3.0.0.** The notification is a Windows toast with the event as its title and the headline as its text, shown by the tray app and by the background check; the actions above are not offered on it. The window and the Active Alerts list are the way to the full text.

### 10.8 Quiet hours and interruption safety

Users can configure:

- Routine quiet hours
- Advisory quiet hours
- Watch quiet hours
- Warning behavior
- Critical override
- Headphone-only behavior
- Earcon-only behavior
- Notification-only behavior
- Repeat limits

Default behavior:

- Routine weather respects quiet hours.
- Advisories are logged and optionally notified.
- Watches use the configured important-alert policy.
- Severe and extreme immediate alerts are allowed to interrupt.
- The user can change every default.

A “Silence all critical alerts” action requires explicit confirmation, states the consequence, and can be time-limited.

> **Status in 3.0.0.** Quiet hours are in Alert Choices > Quiet hours (start and end in 24-hour time, spanning midnight if need be). Alerts held back during them stay in the list, and **Let Extreme alerts break through quiet hours** is checked by default. Turning that off, or turning off **Always tell me about Extreme alerts**, asks a plain-words question first ("Silence Extreme alerts during quiet hours?"), with the default answer No. A place that is snoozed or outside its schedule is quiet in exactly the same way. The confirmation is not time-limited. Headphone-only, earcon-only and repeat limits are not built.

### 10.9 Authoritative text and summaries

For life-safety alerts:

1. The official headline and instructions are always available.
2. QUILL can create a deterministic “changes only” summary.
3. Optional plain-language assistance must be labeled as a QUILL interpretation.
4. Generative AI may not replace, suppress, or alter official instructions.
5. The user can always access the raw source message.

> **Status in 3.0.0.** The alert text shown and spoken is the issuer's own, in the Selected alert box and the toast; the feed status keeps the last alerts. Deterministic "changes only" summaries are not built. The AI menu's Should I Go Out? puts each active alert's own words ahead of the model's answer and forbids rewording it; no AI is involved in the alert watch.

---

## 11. Weather Data Architecture

### 11.1 Primary NWS data flow

For each point location:

1. Resolve latitude and longitude.
2. Request NWS point metadata.
3. Cache office, grid, zones, and provider URLs.
4. Retrieve forecast periods.
5. Retrieve hourly forecast periods.
6. Retrieve gridpoint data for detailed time-series values.
7. Retrieve nearby stations.
8. Select observations using freshness and availability rules.
9. Retrieve active alerts.
10. Retrieve optional text products.
11. Normalize all values.
12. store source time, receipt time, and freshness.
13. Render views and speech.

> **Status in 3.0.0.** For a place in the United States the Weather Center's fetch (`nws.fetch_report`) resolves the point (the lookup is cached, because it changes rarely), then asks for the forecast periods, the hourly forecast (up to 48 hours), the nearest observation and the active alerts, and adds the Open-Meteo extended daily outlook; each sub-request that fails becomes a note on the status line rather than blanking the window. For any other place the whole report comes from Open-Meteo, and alerts come from the service that covers the place. Gridpoint time-series data and a stored list of nearby stations are not used; the station reading (Forecast Sources > Right Now at the Station) tries the nearest stations in order and the first one that reports a temperature wins. The Area Forecast Discussion and Hazardous Weather Outlook are fetched only when asked for.

### 11.2 Provider interfaces

```text
WeatherProvider
  get_capabilities()
  resolve_point_metadata()
  get_forecast()
  get_hourly_forecast()
  get_grid_data()
  get_observation_stations()
  get_latest_observations()
  get_alerts()
  get_alert()
  get_zones()
  get_text_products()
  get_source_status()

GeocoderProvider
  search()
  reverse_geocode()
  normalize_result()

AlertPushProvider
  connect()
  subscribe()
  unsubscribe()
  receive()
  acknowledge_cursor()
  get_status()

NwrMetadataProvider
  search_transmitters()
  get_county_coverage()
  get_transmitter_status()
  get_same_codes()

WeatherAudioStreamProvider
  search_streams()
  resolve_stream()
  verify_health()
  get_provenance()
```

Providers register capabilities through stable contribution points. Provider provenance is available in text and speech.

> **Status in 3.0.0.** The interfaces above are a design target, not classes. The shipped providers are functions in `quill/core/weather/` (section 33.1), each wx-free, strict-typed, HTTPS-only through one shared request chokepoint (`_http.py`), refused in Safe Mode, and each with a recorded health. Quill Weather does not host Quillins, so there is no contribution point for alert sources: every alert comes from the built-in services (#3933).

### 11.3 Normalized weather model

QUILL stores:

- Raw source value
- Source unit
- Normalized SI value
- Display value
- Display unit
- Valid time interval
- Source update time
- QUILL receipt time
- Quality or status metadata
- Provider identity
- Missing or null reason, when known

### 11.4 Time-series understanding

NWS gridpoint data may represent values across ISO 8601 time intervals rather than one record per hour. QUILL’s interval engine must:

- Expand intervals only when needed
- Preserve original valid intervals
- Avoid creating false precision
- Merge identical adjacent values for speech
- Select the value valid at a requested time
- Handle gaps explicitly
- Convert to the location’s time zone
- handle daylight-saving transitions
- distinguish issue time from valid time

### 11.5 Units

QUILL supports:

- Fahrenheit and Celsius
- Miles per hour, kilometers per hour, knots, and meters per second
- Inches, millimeters, and centimeters
- Miles, kilometers, feet, and meters
- Inches of mercury, millibars/hectopascals, and pascals

The user can set units globally, by feed, or by content type.

The source value is never destroyed when converted.

> **Status in 3.0.0.** Settings holds one global **Temperature unit** (Fahrenheit or Celsius) and one **Wind unit** (mph, km/h, kts or m/s). Rainfall, snowfall, distance and similar values follow the temperature choice: Fahrenheit is United States units, Celsius is metric. Units are not chosen per feed or per content type. The wind unit starts from the country of the first place saved (section 33.8). The history cache stores metric and converts for display, so changing a unit never empties it.

### 11.6 Observations

Observation station selection considers:

- Distance
- Data freshness
- Missing values
- Station availability
- Quality-control status when exposed
- User preference
- Airport or station identity

QUILL states the observation source and age.

It must distinguish:

- Reported observation
- Forecast value
- Derived display value
- Missing value

### 11.7 Freshness and staleness

Every view and speech response can expose:

- Issued time
- Updated time
- Valid time
- Retrieved time
- Age
- Next refresh
- Source status

Default stale thresholds are content-specific.

Example:

> Current conditions were last observed 47 minutes ago and may be stale. The forecast was updated 18 minutes ago.

QUILL must not hide stale data behind a generic “updated” label.

> **Status in 3.0.0.** The Weather Center's status line gives the source (the Weather Service office, or "Open-Meteo forecast"), the zone, the observing station and any note, and the current conditions end with "Observed <time>". The local-time line says when the reading was checked (FUX-13). The alert feed treats data older than 15 minutes as needing an "as of" time. The Quick Weather line includes the age of the data unless that is turned off.

### 11.8 Caching

QUILL honors:

- Cache-Control
- Last-Modified
- ETag, when available
- If-Modified-Since
- If-None-Match
- Retry-After

The client avoids cache-busting query parameters.

Point-to-grid mapping is cached long-term and refreshed on provider errors, source changes, or a scheduled maintenance interval.

> **Status in 3.0.0.** A small shared cache (`source_cache.py`, `weather_source_cache.json`, at most 400 entries and about 900 KB, written atomically, a damaged file reading as empty) lets a background check that is a new process every few minutes avoid asking again for what the last one knew. An entry past its age is *stale* and is still available, so a source can say "as of 3:12 PM" when the service cannot be reached. Environment Canada is remembered for a minute; MET Norway's feed for at least ten minutes and each CAP file once; MeteoAlarm's areas once per country and a place's area codes once; a point the Weather Service called out of bounds for a month. Open-Meteo is held to **2,500 calls a day** per install (a request for many places counts once per place) and, after a "too many requests" answer, nothing more is sent until the back-off ends (the service's own Retry-After, else 15 minutes, doubling up to six hours); both refusals are spoken as "could not reach", never as "no data". Weather History keeps every day permanently (section 33.7). Conditional requests (ETag, If-Modified-Since) are not used; MET Norway's Expires is honoured.

### 11.9 Failure and fallback

When a request fails:

1. Keep the last successful data.
2. Mark it stale.
3. Attempt a bounded retry with exponential backoff and jitter.
4. Use a secondary provider only when configured.
5. Announce source changes when they affect meaning.
6. Never merge conflicting provider values without attribution.
7. Keep alert monitoring prioritized over routine refreshes.
8. Record errors in diagnostics.

> **Status in 3.0.0.** The last successful report stays on screen after a failed refresh, with a sentence that says it is not current: "Could not load weather for <place>: <reason>. Still showing the earlier reading, checked at <time>. Refresh (Alt+R) tries again." (FUX-13; it names the other place when the window still shows one). A failed alert check is recorded as a failure and changes nothing else -- no alert is cleared and no all-clear is said -- and the next check comes on the normal schedule; there is no exponential back-off for alerts, and no secondary provider is used to fill a gap. When several services cover a place, one failing does not hide the others' alerts.

---

## 12. System Tray and Background Experience

### 12.1 Tray states

The tray item has an accessible name reflecting state:

- QUILL Weather: no active alerts
- QUILL Weather: 2 active alerts, highest priority warning
- QUILL Weather: critical alert
- QUILL Weather: data stale
- QUILL Weather: offline
- QUILL Weather: monitoring paused
- QUILL Weather: relay disconnected, local monitoring active

Visual icons may differ, but text state is authoritative.

> **Status in 3.0.0.** The tray tooltip is honest text from the alert feed: "Quill Weather: alert checks working", "Quill Weather: cannot reach <service>. Alerts may be missing", "Quill Weather: last alert check failed, trying again", "Quill Weather: network checks are off (Safe Mode)" or "Quill Weather: no alert check yet". It does not yet carry the alert count or a paused state; the main window's status line says "monitoring is on" or "off" and for how many places.

### 12.2 Tray menu

Keyboard-accessible commands:

- Speak Quick Weather
- Active Alerts
- Repeat Last Alert
- Open Official Instructions
- Open Weather Center
- Start or Stop Current Weather Feed
- Choose Location
- Choose Location Group
- Mute Routine Speech
- Snooze Non-Critical Notifications
- Pause Monitoring
- Source Status
- Last Successful Update
- Settings
- Exit Monitoring

Destructive or safety-relevant commands include confirmation and a clear status announcement.

> **Status in 3.0.0.** The tray menu is: **Monitoring: on** or **off** (a disabled readout), **Show the Weather Report**, **Quick Weather**, **Start Monitoring** or **Stop Monitoring** (when the Alert Monitoring area is on), and **Watched Places** (a submenu with a check mark on each watched place; choosing one switches it on or off and says who is now watched). It has no cross-app launcher rows. Pause, Source Status, Settings and Exit are on the app's own menus, not the tray menu.

### 12.3 Accessible notifications

Notifications must:

- Use plain, concise titles
- Identify location
- Identify alert type
- State expiration when relevant
- Expose useful actions
- Avoid icon-only meaning
- Avoid rapidly replacing an unread notification
- Link to the exact alert revision
- remain represented in Alert History

### 12.4 Global commands

Global commands are opt-in and configurable.

Suggested defaults:

- Speak Quick Weather
- Open Active Alerts
- Repeat Last Weather Message
- Silence Current Speech
- Open Weather Center

QUILL checks for conflicts and allows reassignment.

### 12.5 Startup and shutdown

Settings include:

- Start Weather Guardian at sign-in
- Start minimized to tray
- Restore last feed
- Speak startup status
- Check alerts immediately
- Continue monitoring after Weather Center closes
- Confirm before exiting monitoring
- Resume pending alert speech after restart

> **Status in 3.0.0.** Shipped: Start Quill Weather with Windows, Start minimized when Windows starts, Start minimized to the tray, Close button keeps monitoring in the tray, check alerts immediately (the baseline check runs as the watch starts), and the OS-scheduled background check. Portable Weather must not register a startup entry or a scheduled task on its host; its menu choices say so and show their actual disabled state. Not built: Restore last feed, Speak startup status as a setting, Confirm before exiting, Resume pending alert speech.

---

## 13. Settings

> **Status in 3.0.0.** Settings are spread over six surfaces, each with F1 help written beside its controls: **Weather > Settings...** (Weather Settings, in six categories -- General, Report and Forecast, Current Conditions, Quick Weather, Alerts, Alert Sound: units and the startup view, the forecast lengths, which current-conditions details show, the Quick Weather line, the plain severity floor and hidden events, the alert sound); **Weather > Alert Choices...** (section 33.4); **Weather > Report Fields...**; **Options** (startup, tray, background check, Customize Features, App Sounds); **File > Show and Hide Key...**; and the family AI menu. The lists below are the specification; the subsections say which of them exist. The Weather settings file is `weather_settings.json`; its portable export leaves out the alert sound file, which is a file on this computer.

### 13.1 General

- Primary location
- Default location group
- Start at sign-in
- Start minimized
- Default Weather Center section
- Compact or detailed mode
- Time format
- Unit system
- Language
- Data retention
- History retention
- Offline cache size
- Diagnostic logging level

> **Status in 3.0.0.** Shipped: primary location (the Weather Center's Location chooser), start at sign-in and start minimized (Options), unit system (Temperature unit, Wind unit). Time format, language (alerts follow the system language; `QUILL_LANGUAGE` overrides it), default section, compact mode and retention settings are not exposed.

### 13.2 Location

Per location:

- Friendly name
- Location role
- Monitoring enabled
- Forecast enabled
- Alerts enabled
- Alert radius or zone policy
- Time zone override
- Observation station preference
- NWR transmitter preference
- Sync behavior
- Privacy precision
- Quiet hours
- Voice profile
- Alert profile

> **Status in 3.0.0.** Per place: the friendly name (Add Location), monitoring on or off, a snooze, a watch-until time, a weekly schedule, groups, and its own alert preset -- all in Alert Choices > Places. The place's zone policy is its saved zone or county code. The rest are not built.

### 13.3 Alerts

- Polling interval, constrained by provider rules
- Relay enabled
- Local fallback enabled
- Event filters
- Severity filters
- Urgency filters
- Certainty filters
- Test alert behavior
- Update announcement style
- Repeat intervals
- Acknowledgment behavior
- Expiration behavior
- Quiet hours
- Critical override
- OS notifications
- Speech
- Earcons
- Tray flashing or animation, when accessible
- Alert history retention

> **Status in 3.0.0.** Shipped: event filters and severity filters (Alert Choices, and the plainer Alert severity to show and Hide these alert events in Settings), test alert behaviour (the Test Alert command), update announcement style (none: see 6.4), quiet hours, critical override (Let Extreme alerts break through quiet hours), speech, sound (a bundled chime, your own .wav, a repeat count of 1 to 10, and a different sound per severity), OS notifications (the toast). Not built: relay settings, urgency and certainty filters, repeat intervals, acknowledgment, tray flashing, history retention. The Settings window's severity floor and hidden events apply first: an alert they exclude is left out of Weather Now and Quick Weather and is held back from speech, sound and toast, staying in the alert list and in Alert Feed Status; Alert Choices then decide what is told of the rest. **Refresh every (minutes)** re-fetches an open Weather Center on that interval (1 to 180, 15 to begin with), quietly: it speaks only if the alerts changed. **Show detailed forecast text** shows or hides the selected period's detail box.

### 13.4 Speech

- Default provider
- Default voice
- Per-feed voices
- Per-location voices
- Per-alert voices
- Rate
- Pitch
- Volume
- Units speaking style
- Time speaking style
- Wind speaking style
- Alert verbosity
- Routine verbosity
- Heading announcements
- Earcons
- Audio ducking
- Interruption policy
- Pronunciation dictionaries
- Fallback chain
- Output device
- Screen-reader-only mode
- Self-voicing mode
- Combined mode

> **Status in 3.0.0.** None of these exist. Quill Weather has no speech engine of its own (section 2.2, "The user controls the voice"): it announces through the screen reader and braille display the listener already uses. **Options > App Sounds Play On...** and the shared App Sounds switch choose where its sounds play.

### 13.5 Feeds

- Segment selection
- Segment order
- Repeat interval
- Changes-only mode
- Alert interruption
- Voice profile
- Location sequence
- Silence between segments
- Intro and closing
- Source identification
- Freshness announcement
- Live stream preference
- Generated fallback
- Playback speed
- Output device
- Resume behavior

> **Status in 3.0.0.** Not built (section 5.3).

### 13.6 Privacy and sync

- Local-only mode
- QuilleSync enabled
- Items to sync
- Exact versus coarse location sync
- Current-location use
- Location history
- Clear history
- Export settings
- Delete cloud copy
- Relay subscription privacy

> **Status in 3.0.0.** Quill Weather is local-only; no settings are synced by it, and there is no cloud copy. The family's Data Folder setting moves where its files live, and Export Settings is the shared portable export.

### 13.7 Advanced

- Provider selection
- Provider priority
- Raw data inspector
- Request diagnostics
- Cache controls
- NWWS relay status
- Alert matching strategy
- Conservative matching
- Station selection
- Geocoder provider
- Developer mode
- Simulated alert testing
- Import/export

> **Status in 3.0.0.** The only item present is Weather > Alert Feed Status... (the request diagnostics, by service and by place) and the Test Alert preview, which does not touch the network or the watch's state. Provider selection, raw data, cache controls and a developer mode are not built.

---

## 14. Accessibility Requirements

### 14.1 Foundational requirements

- Full keyboard operation
- Predictable tab order
- Native controls whenever practical
- Correct accessible names, roles, states, values, and descriptions
- No unlabeled controls
- No custom-drawn control without a complete accessibility implementation
- No color-only, icon-only, position-only, or sound-only meaning
- Screen-reader browse and focus behavior tested
- High contrast support
- Text scaling
- Reduced motion
- Accessible error recovery
- Logical headings and landmarks
- Reviewable, selectable alert and forecast text

### 14.2 Screen-reader behavior

- Routine background refreshes do not constantly interrupt the user.
- New alert announcements use an explicit priority model.
- Changes in alert count are announced only when meaningful.
- Focus is never stolen merely because data refreshed.
- Opening a notification places focus on the alert heading.
- Alert instructions have a direct command and heading.
- Tables provide useful row and column context.
- Charts always have equivalent lists, summaries, and data tables.
- Maps are optional visual enhancements, not required navigation surfaces.

### 14.3 Keyboard behavior

Every context menu is reachable through keyboard commands and Shift+F10 where applicable.

List items support:

- Arrow navigation
- First-letter navigation
- Search
- Sort
- Filter
- Details
- Context menu
- Multi-select where meaningful

### 14.4 Audio accessibility

- Earcons are optional and never the sole signal.
- Speech can be repeated.
- Speech can be paused or stopped without dismissing the alert.
- Critical alert text remains available if audio fails.
- Volume can be configured separately from routine QUILL speech where the platform allows.
- Headphone removal does not silently lose alerts; a fallback rule applies.
- Audio ducking is configurable.
- Every continuous feed has a Stop command that is always available.

### 14.5 Cognitive accessibility

- Compact summaries
- Plain labels
- Consistent alert structure
- Changes-only views
- Optional definitions
- No unnecessary meteorological codes in default mode
- One-action access to official instructions
- Time expressed with context, such as “until 4:45 PM today”
- Clear distinction between current, forecast, and historical information

> **Status in 3.0.0.** What is enforced by the repository's gates rather than by intent: every control has an accessible name and F1 help written beside it (GATE-WEATHER-HELP, `quill/tools/weather_help_audit.py`); no two controls in one window share an access key (GATE-14 -- Weather Settings, for one, leaves most of its check boxes without a letter rather than share one); every menu item shows a working key (`test_menu_accelerators.py`); sizes are DPI-aware (GATE-DPI); announcements are also brailled (GATE-BRAILLE) and never repeat what the screen reader already says (GATE-13); a window's Close button is bound so it works whether the window is modal or not. Weather Settings keeps its body scrollable with OK and Cancel pinned beneath, so a small or high-DPI screen never pushes them off the bottom. Weather Center lists keep the reader's row on refresh, and a refresh never takes focus. No chart or map exists; Weather Around Me is the spoken stand-in for radar.

---

## 15. Safety, Trust, and Integrity

### 15.1 Safety notice

QUILL Weather displays a concise notice during onboarding and in About:

> QUILL Weather is an additional accessible weather information tool. Delivery can be delayed or interrupted by network, device, provider, or software failures. Do not rely on QUILL Weather as your only source of emergency information.

> **Status in 3.0.0.** The notice is in the user guide. It is not yet in About or shown during first launch; About carries the credits each service's licence requires instead.

### 15.2 Source attribution

Every weather object has:

- Provider
- Issuing organization
- Source identifier
- Issue/update time
- Retrieval time
- Validity
- Original text or raw data access

Generated audio identifies itself as QUILL-generated weather using official data.

> **Status in 3.0.0.** Every non-Weather-Service alert shows who issued it and any text its licence requires beside it (Environment Canada, MET Norway and MeteoAlarm; section 33.3), and the Weather Center's status line names the source of the report. Weather History and Past Date credit Open-Meteo, Copernicus ERA5 and NOAA RCC-ACIS under their results.

### 15.3 No silent transformation

QUILL does not silently:

- Shorten official instructions
- Change an alert’s severity
- Replace source wording with AI wording
- Merge two conflicting alerts
- Convert an expiration into an all-clear
- Hide a stale source
- suppress a warning because a visual geometry calculation failed

### 15.4 Test and exercise alerts

Test alerts are clearly identified through:

- Spoken prefix
- Text prefix
- Unique earcon
- Notification title
- History classification

Users can choose to announce, log, or ignore provider-designated tests, but development simulation mode cannot impersonate an actual alert without a persistent simulation label.

> **Status in 3.0.0.** Weather > Test Alert (preview sound, tray, and dialog) (Ctrl+Alt+Shift+T) rehearses an alert: it plays the alert sound, speaks "Test weather alert. This is a TEST of Quill Weather alerts. No action is needed." with interruption, shows a tray toast titled "[TEST] Weather alert" and a dialog titled "Test Weather Alert" that says it is a test and shows sample values. It does not use the network or the watch's real state. Alert Choices > Preview and Test Alert say what *would* happen to a sample alert under the current choices. A unique earcon and a history classification are not built; provider-designated tests are never shown as live alerts (the CAP reader drops them).

---

## 16. Data Storage

### 16.1 Local database

> **Status in 3.0.0.** There is no SQLite database. Each piece of state is a small JSON file in the data folder, written atomically (a temporary file, then a rename) so a crash cannot leave half a file: `weather_locations.json` (places and the primary), `weather_settings.json`, `weather_monitor.json` (whether the watch is on, its interval, the places switched off), `weather_alert_choices.json`, `weather_place_watch.json` (snoozes, watch-until times, schedules, groups), `weather_notified.json` (alert ids already told), `weather_feed_health.json`, `weather_source_health.json`, `weather_data_feed_health.json`, `weather_source_cache.json`, `weather_recent_dates.json`, `weather_tutorials.json` (lesson progress), and one history file per place under `weather_history/`. A file that cannot be read starts that part from safe defaults (section 33.9). Everything below is the specification.

SQLite is recommended for:

- Locations
- Location groups
- Feeds
- Feed segments
- Voice scenarios
- Alert rules
- Alert revisions
- Delivery history
- Acknowledgments
- Provider metadata
- Observation and forecast cache
- NWR metadata
- Stream health
- Diagnostic events

### 16.2 Suggested entities

- `locations`
- `location_groups`
- `location_group_members`
- `provider_point_metadata`
- `weather_snapshots`
- `forecast_periods`
- `time_series_values`
- `observation_stations`
- `observations`
- `alerts`
- `alert_revisions`
- `alert_location_matches`
- `alert_deliveries`
- `alert_acknowledgments`
- `feeds`
- `feed_segments`
- `voice_profiles`
- `voice_scenarios`
- `pronunciation_entries`
- `nwr_transmitters`
- `nwr_coverage`
- `weather_streams`
- `stream_health_checks`
- `source_status_events`
- `settings`

### 16.3 Retention

Defaults:

- Active alert revisions: retained while active
- Expired alert history: 30 days
- Delivery logs: 30 days
- Forecast cache: provider-driven plus bounded history
- Observations: 7 days
- Raw payloads: 7 days or user-selected
- Location history: off
- Diagnostics: 14 days

All are configurable within safe storage limits.

> **Status in 3.0.0.** Retention is by bound rather than by age: the source cache holds at most 400 entries, the feed trackers keep the most recent 50 places and 25 alerts per place, the recent-dates list the last ten dates, and the history cache keeps days for good (the newest seven days are fetched again after six hours, station records after 30 days). No retention setting exists.

---

## 17. QUILL Alert Relay

### 17.1 Purpose

> **Status in 3.0.0.** Not shipped; there is no QUILL Alert Relay, and Quill Weather neither connects to one nor holds NWWS credentials. Section 17 stays the design for a later phase.

The relay exists to improve speed, scalability, and resilience—not to make local weather dependent on the cloud.

### 17.2 Responsibilities

- Maintain NWWS-OI connection
- Receive CAP and related NWS products
- Parse and validate
- Deduplicate
- Normalize
- Maintain revision graph
- Index by zones, states, offices, and event types
- Push to subscribed clients
- Reconcile with NWS API
- Expose relay health
- Record end-to-end latency
- Avoid retaining precise client coordinates
- Apply backpressure and retry
- Support multiple relay regions later

### 17.3 Subscription privacy

Clients preferably subscribe using:

- County zone IDs
- Forecast zone IDs
- Fire zones
- Marine zones
- State codes
- Opaque server-derived subscription sets

Exact addresses are not sent.

For point-specific polygon matching, options are:

1. Match locally after receiving relevant coarse-zone alerts.
2. Send a short-lived encrypted or coarse point token.
3. Use privacy-preserving regional subscriptions.

The first option is the preferred initial design.

### 17.4 Client connection

Recommended protocol:

- Secure WebSocket for live updates
- HTTPS reconciliation endpoint
- Monotonic event cursor
- Resume after disconnect
- Heartbeats
- Signed message envelope
- Schema version
- Compression
- Rate limiting
- Anonymous client mode
- Optional authenticated QuilleSync mode

### 17.5 Reliability

The client continuously knows:

- Relay connected or disconnected
- Last heartbeat
- Last alert received
- Local fallback status
- Last successful official API check
- Current subscription set

A relay failure automatically activates local polling if enabled.

---

## 18. NOAA Weather Radio and Community Audio

### 18.1 Metadata

QUILL imports and normalizes official transmitter information:

- Station call sign
- Transmitter location
- Frequency
- State
- NWS office
- County coverage
- SAME code
- Partial-county information
- Power, when available
- Status: normal, degraded, or out of service
- Last metadata refresh

### 18.2 Stream catalog

A stream record includes:

```json
{
  "id": "stream_uuid",
  "call_sign": "WXL30",
  "transmitter_name": "Phoenix",
  "stream_url": "...",
  "provider_name": "Community Receiver Operator",
  "provider_type": "community",
  "official_noaa_stream": false,
  "codec": "MP3",
  "bitrate": 32,
  "last_verified": "...",
  "health": "online",
  "terms": "...",
  "redistribution_allowed": true
}
```

### 18.3 Stream rules

- Do not scrape or redistribute streams contrary to provider terms.
- Verify stream health.
- Clearly identify community sources.
- Never use stream silence as the only alert detector.
- The structured alert engine remains independent.
- Allow a warning to interrupt the live stream.
- Offer generated weather audio when the live stream is unavailable.

### 18.4 Receiver network

A later QUILL Community Receiver program may provide:

- Documented receiver hardware
- RTL-SDR or radio line-in support
- Secure stream publishing
- Receiver status
- Silence detection
- Audio-quality checks
- Volunteer attribution
- Geographic gap analysis
- Automated failover among receivers

### 18.5 Delivered implementation: WeatherIndex integration (Quill Radio 2.1.1)

The NWR directory-and-streams portion of this section shipped in Quill Radio
2.1.1, powered by the **WeatherIndex API** (`https://api.wxindex.org`) -- a
curated, no-auth JSON directory of NWR transmitters plus internet re-stream
URLs, organized by state, county/SAME, and NWS Weather Forecast Office.

- **Data layer** (`quill/core/radio/wxindex.py`, wx-free): `list_states`,
  `stations_for_state`, `search_stations(county/state/same/callsign)`,
  `station_detail`, `local_stations(lat, lon, county)`, and
  `to_radio_station` adapting each transmitter to the existing playable model,
  so Favorites, recording, and scheduling required no new code. `WxStation`
  carries call sign, frequency, state, county/SAME coverage, WFO, coordinates,
  and the ordered re-stream feed URLs (best first) -- the metadata set of §18.1
  as far as the upstream directory provides it.
- **Resilience**: a three-tier resolver -- live API (short timeout, HTTPS-only,
  Safe-Mode-blocked, registered in the network-egress audit), app-data cache of
  the last successful pull, bundled snapshot
  (`quill/data/noaa_directory.json`, 1,035 transmitters, regenerated by
  `scripts/snapshot_wxindex.py`) -- so browse, search, and local-station
  resolution work fully offline and survive the API disappearing. A corrupt or
  missing snapshot logs and yields an empty directory rather than raising.
- **Surfaces**: Browse's Weather / NOAA branch is a lazy State -> Station tree;
  unified search routes SAME codes (6 digits), call signs, and "County, ST" /
  state names to the directory; Weather menu > Listen to your Local NOAA
  Weather Radio resolves the saved Weather location (county/SAME match first,
  nearest covering transmitter by coordinates as fallback); Weather menu >
  Update NOAA Weather Radio Directory refreshes the cache tier on demand,
  never overwriting the bundled floor.
- **Still future** (per §18.3-18.4 and §26 phases): alert interruption of the
  live stream, generated weather audio as a stream fallback, stream-health
  verification, and the community receiver network.

### 18.6 Radio Reading Services (delivered in Quill Radio 2.1.1)

Radio reading services -- the audio information services affiliated with IAAIS
(the International Association of Audio Information Services) that read
newspapers, magazines, and local print aloud for people who are blind or
print-disabled -- are a natural companion to community NWR audio and shipped
alongside it:

- A **Radio Reading Services** Browse category and a unified-search blend
  (name, tag, or state match), implemented in
  `quill/core/radio/reading_services.py` and `directory_search.py`.
- **20 vetted services bundled** in `quill/data/reading_services.json` (WRBH
  88.3 Reading Radio, Sun Sounds of Arizona, CRIS Radio / The Chicago
  Lighthouse, Connecticut Radio Information System, KPBS and WKAR reading
  services, WUFT RRS, Down East RRS, Recording Library of West Texas, Audible
  Local Ledger, Owl Radio, Voice Corps, 95alive, ACB Media 1-5, NFB Radio
  Network, and the American Council of the Blind stream), so the category
  works offline.
- **Refresh**: Station > Update Radio Reading Services pulls live from the
  community Radio Browser directory through a cache -> live -> snapshot
  resolver that mirrors the wxindex one; reading-service keyword queries
  ("radio reading", "reading service", "audio information", ...) are filtered
  to stations whose name or tags match a reading-service term and that carry a
  playable stream URL, de-duplicated by stream. Safe Mode refuses the live
  pull and falls back to cache or snapshot.

### 18.7 Reading-service discovery methodology and rights review

The bundled list was built with a discovery pass, kept here as the method for
future refreshes of the curated set:

- **Sources.** The IAAIS national service locator (iaais.org/find-a-service)
  enumerates United States state pages and candidate services but exposes no
  public JSON API; the **Radio Browser API** (docs.radio-browser.info)
  supplies station UUIDs, resolved stream URLs, homepage, state, codec,
  bitrate, health status, tags, language, and popularity, and asks clients to
  use a descriptive User-Agent and discover/fail over among API mirrors
  (which the in-app client honors).
- **Matching.** Each IAAIS-derived service was queried against Radio Browser
  by full name, normalized name, a generic-terms-stripped name, and broader
  reading-service keyword searches. Candidates were scored on station-name
  similarity, distinctive-word overlap, website-domain and stream-domain
  agreement, state agreement, reading-service keywords, and Radio Browser
  health, then tiered: high confidence (82-100), medium (65-81.99), low
  (48-64.99), unlikely (below 48). Every tier -- including high confidence --
  went through human review before a service entered the bundled list.
- **Rights.** A Radio Browser match only establishes that a public directory
  knows the stream. It does not by itself prove the service permits
  redistribution, proxying, recording, revealing a restricted URL, or
  bypassing listener qualification (some reading services restrict listening
  to qualified print-disabled users). The curated set therefore carries only
  publicly listed streams, and per-service review covers redistribution
  permission, official-player-only status, and authentication requirements
  before inclusion. The stream rules of §18.3 apply to reading-service
  streams exactly as to NWR streams.

---

## 19. User Interface Information Architecture

### 19.1 Weather Now

Recommended reading order:

1. Location
2. Active alert summary
3. Temperature and condition
4. Feels-like condition
5. Wind
6. Observation age and station
7. Next meaningful forecast
8. Quick actions

> **Status in 3.0.0.** The Weather Center reads, top to bottom: the Location chooser and its buttons, Active Alerts (with the selected alert's text), Current conditions, Forecast, Hourly forecast, Daily outlook, then the status line. The Current conditions block opens "Weather for <place>.", then the two-clock time line, then the details switched on in Settings, then "Observed <time>.", then the extra lines from Report Fields, rain soon, the glance ahead, daylight, pollen and the sea, and the forecasters' lines that have something to say.

### 19.2 Active Alerts list

Default sort:

1. Critical priority
2. Urgency
3. Severity
4. Most recently updated
5. Location

Each item speaks:

> Tornado Warning. Pima County. Immediate, extreme, observed. Updated 2 minutes ago. Expires at 4:45 PM.

> **Status in 3.0.0.** The list is sorted most severe tier first, and each row is "<event> -- <area> -- <tier>". The Selected alert box gives the headline, "Severity, urgency, certainty", the area, "In effect <start> to <end>", the instructions, the description and the issuer or credit. Update time and a revision history are not shown.

### 19.3 Alert details

Headings:

- Alert headline
- What changed
- Official instructions
- Description
- Affected areas
- Timing
- Severity, urgency, and certainty
- Locations you monitor
- Source
- Revision history
- Delivery history
- Raw message

> **Status in 3.0.0.** The Selected alert box holds headline, severity-urgency-certainty, area, timing, instructions, description and source, in one read-only box with the arrow keys and Copy from the clipboard. The remaining headings (what changed, revision and delivery history, raw message) are not built.

### 19.4 Forecast timeline

Accessible list alternatives:

- Period-by-period
- Hour-by-hour
- Meaningful changes
- Temperature trend
- Precipitation windows
- Wind windows
- Hazard windows

A visual chart may be included but never replaces the list.

> **Status in 3.0.0.** Period-by-period (the Forecast list) and hour-by-hour (the Hourly forecast list, plus Weather > Next Few Hours for the next four hours in one sentence) are shipped, along with the extended Daily outlook and Weather on a Past Date for hour-by-hour history. The other views (meaningful changes, trend, precipitation, wind and hazard windows) are not built.

### 19.5 Settings search

All settings are searchable by plain language.

Example search terms:

- tornado voice
- quiet hours
- home location
- alert repeat
- system tray
- Celsius
- NOAA radio
- current location privacy
- provider status

Search results explain the setting path and current value.

> **Status in 3.0.0.** Not built. The nearest thing is F1, which answers in every Weather window with that window's purpose and then the focused control's own help (`docs/f1-help-reference.md` lists all of it), and the Command Palette, which finds any Weather verb by name.

---

## 20. Commands and Extensibility

Suggested command IDs:

```text
weather.openCenter
weather.speakQuick
weather.openAlerts
weather.repeatLastMessage
weather.stopSpeech
weather.startFeed
weather.stopFeed
weather.switchLocation
weather.addLocation
weather.openAlertInstructions
weather.acknowledgeAlert
weather.openVoiceStudio
weather.openSourceStatus
weather.refresh
weather.pauseMonitoring
weather.resumeMonitoring
```

Extension-contributed commands use the QUILL extension naming convention, such as:

```text
ext.vendor.weatherCommand
```

Extensions may contribute:

- Weather providers
- Geocoders
- Air-quality providers
- Audio stream catalogs
- Feed segments
- Speech templates
- Pronunciation packs
- Alert classification rules
- Exporters

An extension cannot silently suppress critical alerts. Any suppression capability requires explicit user authorization and is visible in diagnostics.

> **Status in 3.0.0.** Every Weather verb is registered by name for the Command Palette, with the key its menu row shows. The ids differ from the suggestions above; the list as built is in section 33.2. Pause and resume are one toggle (`weather.monitor_pause`), and there is no stop-speech command of its own (the screen reader's own stop applies). Extensions: Quill Weather does not host Quillins in 3.0.0 (section 11.2).

---

## 21. Diagnostics and Supportability

### 21.1 User-facing status

Source Status answers:

- Is Weather Guardian running?
- Is the network available?
- Is the NWS API responding?
- Is the Alert Relay connected?
- When was each location last checked?
- When was the last alert received?
- Is any data stale?
- Is the selected voice available?
- Is a feed playing?
- Are notifications permitted by the OS?

> **Status in 3.0.0.** Weather > Alert Feed Status... (Ctrl+Alt+8) is Source Status. It first says a one-line summary, then opens a read-only report you read with the arrow keys and copy with **Copy**. The report has, for each place being checked: the state (Working, Having trouble, Cannot be reached, Network checks are off, or Not checked yet), the last successful check, the last attempt, what went wrong in plain words, and the last alerts the service provided, marked last known when old; then a line for places that are not being watched and why; then **Alert services by place** (which service is having trouble, and which places no service covers); then **Data feeds** (history, records, nowcast, pollen, sea, UV, normals, the storm outlook and the hurricane center). Relay, voice, feed playback and OS notification permission are not applicable or not built.

### 21.2 Diagnostic package

The user can create a privacy-reviewed support bundle containing:

- App version
- Platform version
- Provider versions
- Redacted request timeline
- HTTP status codes
- Cache behavior
- Alert lifecycle events
- Voice resolution results
- Relay state
- Stream health
- Accessibility settings relevant to reproduction

Precise coordinates, addresses, alert text, and account identifiers are excluded by default and require explicit inclusion.

> **Status in 3.0.0.** Not built for Weather specifically. The family's Get Help form (Help > Get Help from Support...) is how a listener reaches a person, and the logs are the shared ones.

### 21.3 Raw data inspector

Expert users and developers can inspect:

- Raw JSON or CAP
- Normalized object
- Provider headers
- Cache metadata
- Rule match trace
- Voice scenario resolution
- Delivery decision
- Location-match explanation

The inspector is fully accessible and supports copying selected sections.

> **Status in 3.0.0.** Not built.

---

## 22. Performance Requirements

- Fresh cached Quick Weather response: target under 3 seconds.
- Initial uncached location resolution and weather: target under 10 seconds under normal network conditions, excluding geocoder delays.
- Main Weather Center initial usable state: target under 2 seconds with cached content.
- Alert processing after receipt: target under 1 second.
- Speech start for critical alert after processing: target under 2 seconds.
- Tray command response: target under 500 milliseconds.
- Background idle CPU: negligible under normal conditions.
- Memory use: bounded and documented.
- Local database operations must not block the UI thread.
- Provider requests, parsing, audio generation, and stream health checks run asynchronously.
- Alert processing has priority over routine forecast work.

> **Status in 3.0.0.** All requests run on the shared task manager, never on the interface thread, and the result returns by `wx.CallAfter`; a window ignores a slower earlier answer once a newer one has been asked for (FUX-06), and a window's tasks end with the window. The alert poll is a round: one fetch per watched place, one timer for the next round, however many places. The numeric targets are not measured by a gate.

---

## 23. Security Requirements

- HTTPS for all remote providers.
- Validate TLS certificates.
- Validate and bound all remote payloads.
- Treat provider text as untrusted content for rendering.
- No HTML execution from alert content.
- No arbitrary command execution from feed templates.
- Protect local secrets with OS secure storage.
- Relay messages are authenticated and schema validated.
- Stream URLs are validated before use.
- Redirects are bounded.
- Diagnostic exports are redacted.
- Dependencies are pinned and monitored.
- No API credentials embedded in the open-source client.
- NWWS credentials remain on the relay, never in distributed clients.
- QuilleSync encryption keys are not stored in plaintext.

> **Status in 3.0.0.** HTTPS only, through one request chokepoint with verified TLS, an identifying User-Agent and a bounded wait; Safe Mode (`QUILL_SAFE_MODE=1`) turns every Weather network request off and says so rather than reporting failure; CAP and Atom XML is read with the safe parser, so a hostile feed cannot use entity tricks; alert text is plain text in read-only boxes, never HTML; keys, relay credentials and QuilleSync do not exist in Quill Weather, which asks for no account or key anywhere. The network-egress audit lists every outbound call site, and a new service needs an entry there.

---

## 24. Testing Strategy

### 24.1 Unit tests

- Unit conversion
- Time-zone conversion
- DST transitions
- Interval expansion
- Alert deduplication
- Revision linking
- Geometry matching
- Zone matching
- Priority classification
- Voice-rule resolution
- Speech rendering
- Pronunciation
- Cache behavior
- Retry behavior
- Stale thresholds

> **Status in 3.0.0.** The unit tests for the weather core are in `tests/unit/core/test_weather_*.py` (domain, providers, extended data, hourly and moon, local time and sound, monitor, alert rules, place watch, alert delivery through the choices, feed health, coverage and CAP, Environment Canada and MET Norway, MeteoAlarm, zones, sources and the registry, nowcast, sea and pollen, report fields, Weather Around Me, history, past date, country units, headless check, and malformed files), with the interface in `tests/unit/ui/weather/` and `tests/unit/apps/test_weather_*.py`, the platform pieces in `tests/unit/platform/test_weather_*.py`, and a fake clock throughout so every threshold is testable.

### 24.2 Contract tests

Saved fixtures for:

- Point metadata
- Forecast
- Hourly forecast
- Grid data
- Stations
- Observations
- CAP alerts
- Alert updates
- Cancellations
- Missing fields
- Null values
- Malformed payloads
- Provider errors

> **Status in 3.0.0.** Saved fixtures are in `tests/unit/core/fixtures/weather_sources/` (Environment Canada GeoJSON, MET Norway RSS and CAP, MeteoAlarm Atom, CAP and geocodes, Weather Service points, stations, observation, zone and county, discussion and outlook products, Storm Prediction Center outlooks, Hurricane Center storms, Open-Meteo UV). The tests never touch the network, and a damaged or malformed file for each store has a test (`test_weather_malformed_files.py`).

### 24.3 Alert simulation laboratory

A built-in developer and QA laboratory can simulate:

- Tornado Warning
- Flash Flood Warning
- Severe Thunderstorm Watch
- Heat Advisory
- Red Flag Warning
- Marine Warning
- Alert update
- Area expansion
- Expiration extension
- Cancellation
- Test message
- Duplicate delivery
- Relay disconnect
- API outage
- Voice failure
- Audio device change

Every simulation is unmistakably marked as a simulation.

> **Status in 3.0.0.** The built-in simulation laboratory is not built. Test Alert (section 15.4) and the Alert Choices Preview are the listener-facing rehearsals, and the fetchers are injected in tests for outage, duplicate and malformed-reply cases.

### 24.4 Accessibility tests

Test with:

- JAWS
- NVDA
- Narrator
- VoiceOver on macOS
- Keyboard only
- High contrast
- 200% and greater text scaling
- Reduced motion
- Multiple speech providers
- Screen-reader-only mode
- Self-voicing mode

### 24.5 Real-world tests

- Multiple locations in one county
- Locations near county borders
- Partial-county alerting
- Locations covered by out-of-state NWR transmitters
- Mountain and rural areas
- Marine zones
- Network interruption
- Sleep and resume
- Clock and time-zone change
- Long-running tray session
- System restart with active alerts
- Multiple simultaneous alerts
- Alert flood during a major event

> **Status in 3.0.0.** The open screen-reader checks are tracked outside this document in the repository's QA notes and the issue for the 3.0.0 documentation pass. What is automated is listed in section 33.11.

---

## 25. Acceptance Criteria

### 25.1 Location and forecast

- User can add a location entirely by keyboard.
- Ambiguous search results are understandable.
- NWS point metadata is cached.
- Current, hourly, and period forecasts are available.
- Data source and freshness are exposed.
- Missing data is identified rather than invented.

### 25.2 Background monitoring

- Weather Guardian can run without the Weather Center open.
- User can enable startup without administrator access.
- Tray state has an accurate accessible name.
- Monitoring failure is announced and logged.
- Local API fallback works when relay mode fails.

### 25.3 Alerts

- Active alerts can be queried for every monitored location.
- Default API polling does not exceed NWS guidance.
- New and updated alerts are distinguished.
- Alert revisions are linked.
- Instructions are available in one action.
- Critical alert speech has a fallback.
- Expiration does not produce a false “all clear.”
- Acknowledgment does not delete the alert.
- Test alerts are unmistakable.

> **Status in 3.0.0.** Met, with these exceptions: revisions are not linked; instructions are one action away (select the alert) rather than a command; expiry produces the factual cleared sentence of section 6.5 and never a false one; acknowledgment does not exist. Default polling is far inside the Weather Service's 30-second guidance.

### 25.4 Speech

- User can assign a voice per feed.
- User can assign a voice per alert priority.
- User can assign location identification voices.
- Missing voice falls back safely.
- Speech can be repeated and stopped.
- Stopping speech does not dismiss the alert.
- Official text remains accessible.
- Units and abbreviations are spoken naturally.

### 25.5 Accessibility

- No critical function requires a mouse.
- No alert meaning depends only on color, icon, or sound.
- Data refresh does not steal focus.
- Every chart has a text equivalent.
- Alert history is searchable and filterable.
- Settings are searchable.
- Accessible names and states pass automated and manual inspection.

---

## 26. Delivery Phases

### Phase 0: Architecture and prototypes

> **Status in 3.0.0.** The phases below are the original delivery plan. Phase 1 (the Windows minimum lovable product) is **delivered in 3.0.0**, without "basic per-content voices" (Quill Weather uses the screen reader's voice) and with the Weather Center, saved places, current conditions, forecast and hourly forecast, direct alert polling, Weather Guardian, tray, notifications, Quick Weather, the alert list, freshness and feed status, and local-only operation. Beyond Phase 1, 3.0.0 also delivered parts of Phase 6 (air quality, sunrise and sunset, tropical products, a spoken stand-in for radar) and alert services outside the United States. Phases 2 to 5 are not shipped.

- Normalized weather schema
- NWS provider prototype
- Location resolution prototype
- Alert lifecycle prototype
- QUILL speech scenario prototype
- Accessible tray prototype
- Alert simulation laboratory
- Threat and privacy review

### Phase 1: Windows minimum lovable product

- Weather Center
- Saved locations
- Current conditions
- Forecast and hourly forecast
- Direct NWS alert polling
- Weather Guardian
- System tray
- Accessible notifications
- Quick Weather command
- Active Alert Center
- Basic per-content voices
- Data freshness and diagnostics
- Local-only operation

### Phase 2: Weather Channels and Voice Studio

- Feed builder
- Continuous generated audio
- Per-feed and per-location voices
- Earcons
- Pronunciation dictionaries
- Advanced interruption rules
- Location groups
- Morning/evening briefings
- Changes-only announcements
- Import/export

### Phase 3: QUILL Alert Relay

- NWWS-OI integration
- Secure push
- Zone subscriptions
- Local reconciliation
- Relay status
- Latency metrics
- Failover
- Privacy validation
- Production monitoring

### Phase 4: NWR Explorer and community audio

- Official transmitter metadata
- County and SAME mapping
- Transmitter status
- Curated stream catalog
- Stream verification
- Generated fallback
- Alert interruption over live audio
- Community receiver toolkit design

### Phase 5: QuilleSync and macOS

- Encrypted settings sync
- Saved location and feed sync
- Voice mapping portability
- macOS Weather Guardian
- macOS status menu
- VoiceOver testing
- Cross-device acknowledgment policy

### Phase 6: Expanded services

Potential future additions:

- Air quality
- Sunrise and sunset
- Lightning
- Radar data and accessible radar interpretation
- River gauges
- Tropical products
- Space weather
- Earthquake and tsunami providers
- FEMA IPAWS
- iOS companion
- Route and corridor monitoring
- Community receiver network

Each addition must preserve provider provenance and accessibility.

---

## 27. Product Risks and Mitigations

### Risk: Users assume QUILL is guaranteed life-safety delivery

**Mitigation:** Clear safety notice, source-status visibility, failure announcements, no claims of certification, and encouragement to use multiple official channels.

### Risk: Duplicate or noisy alerts

**Mitigation:** Revision graph, deterministic change comparison, acknowledgment, changes-only announcements, and configurable repeat rules.

### Risk: Over-customization suppresses important warnings

**Mitigation:** Transparent rule trace, critical-silence confirmation, safety review, reset-to-safe-defaults command, and diagnostics showing suppressed events.

### Risk: NWS API outage or rate limiting

**Mitigation:** Conditional requests, centralized relay for scale, backoff, cache, local fallback, stale-state communication, and provider abstraction.

### Risk: Voice provider failure

**Mitigation:** Multi-step fallback chain, screen-reader/OS notification fallback, and delivery logging.

### Risk: Incorrect location matching

**Mitigation:** Combine point, geometry, and zone methods; conservative default; match explanation; testing near boundaries; user-selected county/zone override.

### Risk: Community stream disappears

**Mitigation:** Health checks, multiple streams, generated audio fallback, and independent structured alert monitoring.

### Risk: Generative summaries change meaning

**Mitigation:** No generative rewrite as the authoritative alert; official text always primary; deterministic summaries; explicit labels.

### Risk: Precise location privacy

**Mitigation:** local-first storage, no default history, optional coarse subscriptions, encrypted sync, redacted diagnostics, and explicit permissions.

---

## 28. Recommended Technical Shape

### 28.1 Client modules

```text
quill_weather/
  providers/
    nws/
    geocoding/
    nwr/
    streams/
  domain/
    locations/
    forecasts/
    observations/
    alerts/
    feeds/
    speech/
  services/
    weather_guardian/
    alert_monitor/
    feed_engine/
    cache/
    sync/
    notifications/
  ui/
    weather_center/
    alert_center/
    location_manager/
    feed_builder/
    voice_studio/
    settings/
    diagnostics/
  platform/
    windows/
    macos/
  storage/
  tests/
```

> **Status in 3.0.0.** The shipped shape, in the layers the repository enforces: `quill/core/weather/` (wx-free, strict-typed logic and text), `quill/ui/weather/` (the dialogs) with `quill/ui/main_frame_weather*.py` (the Weather menu as feature mixins), `quill/apps/weather*.py` (the standalone app, its Options menu, commands, first-task line, help and AI), `quill/platform/windows/` (the startup entry and scheduled task), and `standalone/weather/` (packaging only). Section 33.1 lists the modules.

### 28.2 Threading and process model

- UI process remains responsive.
- Weather Guardian can run as a separate user process.
- Database writes are serialized safely.
- Provider calls use asynchronous workers.
- Alert intake has a high-priority queue.
- Speech uses a serialized, priority-aware dispatcher.
- Critical speech can preempt routine feed speech.
- Crashes do not corrupt alert state or settings.
- Restart recovery checks active alerts immediately.

> **Status in 3.0.0.** The watch runs in the Quill Weather process (a tray app) and, when the listener chooses, as a separate short-lived `--check-once` process under Task Scheduler. Both read and write the same data folder, which is why alert ids already told are saved to disk. Restart recovery is the baseline check at launch.

### 28.3 Speech dispatcher priorities

1. Emergency stop and user control
2. Critical alert
3. Urgent alert update
4. User-requested speech
5. Watch or important alert
6. Advisory
7. Routine weather feed
8. Background status

The user can modify the mapping, but the dispatcher always exposes the active queue and allows immediate stop.

> **Status in 3.0.0.** Quill Weather does not own a speech dispatcher. Each announcement carries a force flag (set for Urgent and above) that the shared announcement service honours.

---

## 29. Example Built-In Profiles

### 29.1 Calm and complete

- Speaks all watches and warnings
- Reads official instructions
- Uses one clear voice
- Routine brief every 30 minutes
- No repeat after acknowledgment
- Critical alerts interrupt

### 29.2 Minimal

- Critical and urgent alerts only
- Headline plus instructions
- No routine speech
- Tray and notifications remain active

### 29.3 Weather radio

- Continuous generated channel
- Forecast cycles every 10 minutes
- Alert interruption
- Station-style identification
- Separate alert voice
- Optional community NWR stream

### 29.4 Family guardian

- Multiple locations
- Location spoken first
- Warnings repeat until acknowledged
- Watches announce once
- Combined location scan
- Distinct voice per family location

### 29.5 Screen-reader integrated

- Uses screen-reader announcement path where possible
- No duplicate self-voicing
- Earcons optional
- Opens alert details in accessible text
- Speech provider used only for continuous feeds

---

## 30. Example Spoken Output

### Quick Weather

> Home, Phoenix. 108 degrees and mostly sunny. It feels like 112. Southwest wind at 8 miles per hour. An Excessive Heat Warning is active until 8 PM Monday. The observation is 6 minutes old.

### New warning

> Critical weather alert for Home. Flash Flood Warning. Immediate, severe, and observed. In effect until 6:30 PM. Move to higher ground now. Do not drive through flooded roadways. Press the Alert Details command to hear the complete official message.

### Update

> Update for Home. The Flash Flood Warning has been extended until 7:15 PM. The affected area now includes northern Maricopa County. Official instructions are unchanged.

### Stale data

> Weather data for Travel Location may be stale. QUILL last reached the National Weather Service 38 minutes ago. Alert monitoring is retrying.

### Relay fallback

> QUILL Alert Relay is unavailable. Direct National Weather Service alert monitoring remains active and checks every 30 seconds.

---

## 31. Research Basis and Official Sources

The initial design is grounded in these official NWS capabilities and constraints:

1. The NWS API provides forecasts, alerts, observations, and other weather data as open data without usage fees, subject to reasonable rate limits.  
   https://www.weather.gov/documentation/services-web-api

2. NWS forecast lookup begins with latitude and longitude through `/points/{lat},{lon}`, which returns forecast, hourly forecast, and gridpoint metadata. The point mapping can be cached.  
   https://weather-gov.github.io/api/general-faqs

3. The NWS alerts service supports JSON-LD, CAP v1.2, and Atom. NWS recommends requesting new alerts no more frequently than every 30 seconds.  
   https://www.weather.gov/documentation/services-web-alerts

4. NWS CAP fields such as urgency, severity, and certainty are specifically intended to support decision tools and synthesized voice applications.  
   https://www.weather.gov/documentation/services-web-alerts

5. NOAA Weather Wire Service is described by NWS as its fastest method of receiving text alerts and weather information, within approximately 10 seconds of issuance. NWWS-OI requires NWS-issued credentials and an XMPP client.  
   https://www.weather.gov/nwws/faq

6. NOAA Weather Radio is a nationwide network of more than 1,000 transmitters broadcasting continuous official information on seven VHF frequencies. It is fundamentally a radio transmitter service and requires a compatible receiver.  
   https://www.weather.gov/nwr

7. Official NWR station search and county coverage information includes call signs, frequencies, SAME codes, and transmitter coverage.  
   https://www.weather.gov/nwr/station_search  
   https://www.weather.gov/nwr/county_coverage

---

## 32. Final Product Statement

QUILL Weather should feel like a trusted weather desk that belongs to the user.

It should be fast without being frantic, detailed without being overwhelming, configurable without becoming inaccessible, and powerful without hiding what it is doing.

The product’s defining achievement will not simply be that it speaks the weather. It will be that it understands the structure, timing, source, priority, location, and lifecycle of weather information—and then gives every user direct control over how that information reaches them.

QUILL Weather will turn official data into an accessible living service:

- A Weather Center when the user wants to explore
- A Weather Guardian when the user needs protection
- A Weather Channel when the user wants to listen
- An Alert Center when every second and every word matters
- A Voice Studio when one voice is not enough
- A QuillVille service built around inclusion, clarity, choice, and trust


---

## 33. As-Built Architecture (Quill Weather 3.0.0)

This section is written from the code, not from the specification above. It says what 3.0.0 does and where it does it, so that the sections above can stay a statement of intent. Anything not mentioned here is not shipped.

### 33.1 Where the code lives

The layering is the repository's: logic with no window code in `quill/core/weather/` (strict-typed), windows in `quill/ui/weather/`, the Weather menu as mixins in `quill/ui/main_frame_weather*.py`, the app in `quill/apps/weather*.py`, and `standalone/weather/` as packaging only.

| Concern | Modules |
| --- | --- |
| Alert pipeline | `alert_sources.py` (the one entry, `fetch_alerts`), `coverage.py`, `nws.py`, `eccc.py`, `met_no.py`, `meteoalarm.py`, `cap.py`, `zones.py`, `source_cache.py` |
| Which alerts are told | `alert_rules.py`, `alert_rules_store.py`, `alert_rules_text.py`, `alert_delivery.py`, `place_watch.py`, `monitor.py` |
| Health | `feed_health.py`, `feed_health_store.py`, `source_health.py`, `data_feed_health.py` |
| The report | `models.py`, `render.py`, `nws.py`, `open_meteo.py`, `astronomy.py`, `report_extras.py`, `nowcast.py`, `sea_and_pollen.py`, `around.py`, `area_sources.py`, `nws_extra.py`, `open_meteo_extra.py`, `severe_outlook.py` |
| History and a past day | `history.py`, `history_cache.py`, `history_service.py`, `history_text.py`, `past_day.py`, `past_day_service.py`, `past_day_text.py`, `date_query.py`, `recent_dates.py`, `acis.py`, `open_meteo_limits.py` |
| Places and units | `locations.py`, `geocoding.py`, `geo.py`, `zones.py`, `country_units.py`, `settings.py` |
| Background | `headless_check.py`, with `quill/platform/windows/scheduled_task.py` and `weather_startup.py` |
| Help | `surface_help.py` (the authored F1 text), `tutorials/` (twenty-five lessons in four tracks: your first ten minutes, being warned, looking further, making it yours) |

The windows are: Weather Center (`weather_center_dialog.py`, with `center_text.py` and `center_follow.py`), Add Weather Location, Weather Settings, Alert Choices (`alert_choices_dialog.py`, `_pages.py`, `_places.py`), Alert Feed Status (`feed_status_dialog.py`, which also shows the forecasters' text), Weather History, Weather on a Past Date, Save Weather for a Date Range, Report Fields, and the read-only text report used by Weather Around Me.

### 33.2 The menus, the keys and the command ids

The Quill Weather menu bar is **File**, **Weather**, **Options**, **AI**, **Help**, and the Window menu. Every Weather verb is also a Command Palette command (Help > Command Palette..., Ctrl+Shift+P) with the id and key below; the keys are those of `APP_KEYMAPS["weather"]` and appear on the menu rows.

| Command id | Weather menu row | Key |
| --- | --- | --- |
| `weather.now` | Weather Now... | Ctrl+Shift+W |
| `weather.quick` | Quick Weather | Ctrl+Shift+Q |
| `weather.alerts` | Active Alerts... | Ctrl+Shift+Alt+A |
| `weather.add_location` | Add Location... | Ctrl+Alt+Shift+L |
| `weather.settings` | Settings... | Ctrl+, |
| `weather.test_alert` | Test Alert (preview sound, tray, and dialog) | Ctrl+Alt+Shift+T |
| `weather.feed_status` | Alert Feed Status... | Ctrl+Alt+8 |
| `weather.alert_choices` | Alert Choices... | Ctrl+Alt+Shift+C |
| `weather.watch_place` | Watch This Place (a check item for the place showing) | Ctrl+Alt+Shift+U |
| `weather.past_date` | Weather on a Past Date... | Ctrl+Alt+D |
| `weather.history` | Weather History... | Ctrl+Shift+T |
| `weather.next_hours` | Next Few Hours | Ctrl+Shift+U |
| `weather.report_fields` | Report Fields... | Ctrl+Shift+E |
| `weather.around` | Weather Around Me... | Ctrl+Shift+R |
| `weather.right_now` | Forecast Sources > Right Now at the Station | Ctrl+Alt+Shift+O |
| `weather.forecast_discussion` | Forecast Sources > Forecast Discussion... | Ctrl+Alt+Shift+D |
| `weather.hazard_outlook` | Forecast Sources > Hazardous Weather Outlook... | Ctrl+Alt+Shift+Z |
| `weather.uv_index` | Forecast Sources > UV Index Today | Ctrl+Alt+Shift+V |
| `weather.usual_temperature` | Forecast Sources > Warmer or Colder Than Usual | Ctrl+Alt+Shift+E |
| `weather.severe_outlook` | Forecast Sources > Severe Storm Outlook | Ctrl+Alt+Shift+S |
| `weather.tropical_storms` | Forecast Sources > Tropical Storms | Ctrl+Alt+Shift+G |
| `weather.noaa_listen` | Find your Local NOAA Weather Radio Station (Quill Radio says Listen to your Local NOAA Weather Radio) | Ctrl+Alt+N |
| `weather.noaa_update` | Update NOAA Weather Radio Directory | Ctrl+Alt+Shift+N |
| `weather.noaa_stations` | NOAA Weather Radio... | none |
| `weather.brief` | Weather Brief... | Ctrl+Shift+B |
| `weather.recent_rain` | Recent Rain | none |
| `weather.flood_risk` | Flood Risk | none |
| `weather.storms_nearby` | Storms Nearby | none |
| `weather.check_coastal` | Check Coastal Water Levels | none |
| `weather.check_aurora` | Check Aurora | none |
| `weather.monitor_toggle` | Start Weather Monitoring / Stop Weather Monitoring | Ctrl+Alt+Shift+M |
| `weather.monitor_pause` | Pause Alert Checks / Resume Alert Checks (disabled while monitoring is off) | Ctrl+Alt+Shift+P |
| `weather.tutorials` | (Help) Tutorials... | Ctrl+Alt+F1 |
| `weather.ai_go_out` | (AI) Should I Go Out? | Ctrl+Shift+G |

The Weather menu groups these with separators: the three ways to read the weather, then places and alerts (Add Location through Watch This Place), then the on-demand reports (Past Date through Weather Around Me and the Forecast Sources submenu), then NOAA Weather Radio (only when that area is on in Options > Customize Features...), then Start/Stop Weather Monitoring and Pause/Resume Alert Checks (only when the Alert Monitoring area is on). The Pause row says "Resume" while paused.

Every row on the Weather, Places and View menus is in the Command Palette (`test_weather_palette_rows.py` compares the two), and a row turned off in Customize Features leaves both. Every command answers for the place showing, except Quick Weather, which follows the primary place.

The other menus:

- **File:** Minimize to Tray (Ctrl+W); Show and Hide Key... (Ctrl+Alt+Shift+H), the system-wide key that shows and hides the app, which is empty until the listener chooses one (§"Standalone Quill Weather app" item 7); Exit (Ctrl+Q).
- **Options:** Start Quill Weather with Windows (Ctrl+Alt+W, a check item); Start minimized when Windows starts (Ctrl+Alt+L); Close button keeps monitoring in the tray (Ctrl+Alt+C); Check for alerts in the background (even when Quill Weather is closed) (Ctrl+Alt+B); Customize Features... (Ctrl+Alt+F); App Sounds On (Alt+Shift+M, a check item); App Sounds Play On... (Ctrl+Shift+S). A portable copy shows the startup and background choices as unavailable and says why.
- **AI:** Ask... (Ctrl+Shift+8), Should I Go Out? (Ctrl+Shift+G), Which AI Am I Using (Ctrl+F8), Choose Your AI... (Ctrl+Shift+F8), and an **Accounts and Usage** submenu with Use My Own AI Key... (Alt+F2), Use My ChatGPT Subscription... (Alt+F5), AI Usage... (Ctrl+Alt+Shift+F2) and Privacy Agreement... (Ctrl+Alt+Shift+K).
- **Help:** Tutorials... (Ctrl+Alt+F1), User Guide... (Ctrl+Alt+G), Release Notes... (Ctrl+Alt+R), What's New (Ctrl+Shift+F1), Product Requirements... (Alt+Shift+F1, this document), Activity... (Shift+F9), Repeat Last Result (F9), Command Palette... (Ctrl+Shift+P), Check for Updates... (Ctrl+Alt+U), Release Channel..., Get Help from Support... (Ctrl+Alt+F2), and About Quill Weather (Ctrl+Alt+A).

- **Places:** Next Place (Ctrl+PgDn); Previous Place (Ctrl+PgUp); Refresh (F5); Make This the Primary Place (Ctrl+Alt+Shift+Home); Remove This Place... (Ctrl+Shift+Del); Open in Weather Center... (Ctrl+Shift+C); then one radio row per saved place, 1 to 9 (Alt+1 to Alt+9), marked "(primary)" on the primary place.

The window itself is the weather: a **Location** chooser of the saved places (Alt+L), the read-only, multi-line **Weather report** (Alt+R) for the chosen place -- active alerts, current conditions, forecast, hourly, daily outlook and source, each with a title line -- a status line ("Quill Weather -- monitoring is on for 3 places."), and the AI line. Choosing a place fetches it off the UI thread and says one headline when it lands; it never changes the primary place, which only Places > Make This the Primary Place does. Weather Now and Active Alerts focus the report. What a launch shows is Weather Settings > General > When Quill Weather starts, show (`app_startup_view`: report, center or tray; a file with only `app_start_in_tray` set migrates to tray). The tray menu is described in section 12.2.

### 33.3 The alert pipeline: several services, one list

`alert_sources.fetch_alerts(lat, lon, ...)` is the only way the watch, the background check and Weather Now ask for a place's alerts. It asks the services that `coverage.alert_sources_for` says cover the place (in the order National Weather Service, Environment Canada, MET Norway, MeteoAlarm), folds what they return into one list of `WeatherAlert` sorted by tier, and records each service's outcome with `source_health`. Three rules, in this order of importance:

1. **A failure is never "no alerts".** If a service that covers the place could not be reached and no other service answered, the check raises an error naming the service ("Could not check Environment Canada for alerts: ..."), and the caller records a failed check. In the Weather Center a report with no reachable alert service carries a note, "Active alerts could not be checked from <service> -- try Refresh."
2. **Outside coverage is silent.** A service is asked only about places it covers. The outlines are deliberately coarse (about 20 km), so the service has the last word: the National Weather Service answering "out of bounds" is read as "not covered", remembered for a month, and never shown as a failure. MeteoAlarm answering that a place is in none of its areas is the same.
3. **One answer is enough to speak, not to be silent.** Where two services cover a place, one failing does not hide the other's alerts; the failure is still recorded for Alert Feed Status.

A place no service covers is said so, in these words: "Quill Weather does not have a weather alert service for this place yet. That is not the same as no alerts: check your national weather service." It appears as a note on the Weather Center report and in Alert Feed Status. Watching a **zone or county by code** (for example MDZ013, a forecast zone, or MDC031, a county) always asks the National Weather Service, by the code, instead of by the point in the middle: the alerts are written for those areas, and a point near a boundary can miss one that applies a mile away. The code is looked up once, when the place is added, for its name and a point (so the forecast and observations still work).

The issuers' own words are never rewritten. Environment Canada's text is passed through exactly as issued, in English or French by the system language; MET Norway's is Norwegian or English; MeteoAlarm's is the issuing national service's own words in the language chosen, with its name, the time it was issued and the MeteoAlarm disclaimer in the alert's credit line. Only the *sorting key* that Alert Choices use (the National Weather Service style event name, `event_key`) and the severity are mapped: Environment Canada's colour (red, orange, yellow) and stated impact give Extreme, Severe or Moderate. Test and exercise messages, cancellations and expired alerts are never shown as live. The attribution each licence asks for is one list (`coverage.ATTRIBUTIONS`) used by About, the user guide and the alert text.

MET Norway's terms limit polling to once every ten minutes, and each CAP file is fetched once; the watch still checks on its own cadence, and the answer comes from the cache until it expires. MeteoAlarm asks for delivery within five minutes on average, so while a MeteoAlarm place is watched the watch's next check is never later than five minutes away, and Quill Weather says plainly that it cannot check while it is not running. A MeteoAlarm place's country is found once (the area list is a 30 MB download, kept thinned to a few hundred kilobytes) and its area codes remembered.

Quill Weather does not host Quillins, so no add-on can contribute alerts: the alert-source contribution type and its sample were removed (#3933).

### 33.4 Alert rules, Alert Choices and the watched places

Weather > Alert Choices... (Ctrl+Alt+Shift+C) opens one window with four pages and a Preview. A saved choice applies to the very next check without restarting the watch; with no saved places the command opens Add Location first.

- **Which alerts.** *Which alerts do you want to hear about?* is **Everything** (every alert issued for your places; the default), **Essentials** (Tornado, Severe Thunderstorm and Flash Flood warnings, and anything Extreme), **Safety** (all warnings, and watches that are Extreme or Severe) or **Custom**. *Always tell me about Extreme alerts* is checked by default; unchecking it asks first ("Stop always telling you about Extreme alerts?", default No). Custom choices are alert types by category (Tornado; Severe thunderstorm; Flash flood and flood; Winter weather; Heat and cold; Wind; Fire weather; Hurricane and tropical; Coastal and marine; Air quality; Other), with *Include this type* and *Skip this type* for single alert types, **Kinds** (Warnings, Watches, Advisories, Statements and other notices) and **Severity** (Extreme, Severe, Moderate, Minor, with a *This severity and above* shortcut). They use lists with an add chooser and a Remove button, not check boxes inside a list.
- **Places.** A list whose rows say their own state ("Home, watched"; "Cabin, not watched, switched off"); Space switches the focused place. **Watch all**, **Watch none**, **Invert**, **Switch this place**; *Snooze the selected place* (1 hour, 4 hours, 12 hours, Until tomorrow morning, End the snooze); *Watch the selected place until* (a date and time such as 2026-12-03 18:00); *Schedule for the selected place* (such as Mon-Fri 08:00-18:00); *Groups for the selected place* (such as Family, Travel) with **Watch the group** and **Stop watching the group**; and *Alert choices for the selected place* (Same as everywhere, Everything, Essentials, Safety). Every saved place is watched unless switched off.
- **How you are told.** *How should an alert you chose be delivered?* -- **As before: interrupt for urgent alerts, speak the rest** (the default), **Speak and interrupt**, **Speak quietly**, **Sound only**, or **Show in the list only** -- and a sound for each severity (Choose <severity> sound..., Standard <severity>).
- **Quiet hours.** *Use quiet hours* (off by default), a start and end in 24-hour time (22:00 and 07:00 to begin with), and *Let Extreme alerts break through quiet hours* (checked; unchecking asks first, default No).
- **Preview and Test Alert.** *Sample alert* lists seven examples (Tornado Warning, Severe Thunderstorm Warning, Flash Flood Watch, Winter Weather Advisory, Heat Advisory, Wind Advisory, Special Weather Statement); **Preview** says in one sentence what the current choices would do with it for the selected place, and **Test Alert** runs the full rehearsal, playing the sound set for that sample's severity as the window now shows it, saved or not.
- **OK** writes the choices, the places' watch rules and the list of switched-off places, and says one sentence of what was chosen; if the data folder cannot be written it says so and keeps the window open with the choices in it. **Cancel** changes nothing.

Two promises are enforced in `alert_rules.decide` and nowhere else, so they cannot drift. **Nothing is lost:** an alert the choices, or the severity floor and hidden events in Settings, hide from speech, sound and toast is still in the alert list and in Alert Feed Status, and the start summary counts it ("2 alerts hidden by your settings, still in the alert list"). **Extreme is never hidden by accident:** while the always-tell option is on, an Extreme alert is told whatever the selection says, and it is never list-only. A place that is snoozed or outside its schedule is *checked* but quiet exactly as quiet hours are quiet, and Extreme breaks through under the same rule; a place that is switched off, or whose watch-until has run out, is not checked at all, and says so once when a snooze or temporary watch ends. **Watch This Place** (the check item on the Weather menu) switches the primary place on or off without opening the window, and says who is now watched.

The same rules run in the OS-scheduled background check (`headless_check.py`), so a toast follows the same choices; an alert the choices hold back is recorded as seen but not toasted.

### 33.5 Feed health: "nothing to report" is not "could not reach"

A watcher that says nothing when the service is down sounds exactly like one that has nothing to report. Three trackers, built on one bookkeeping class, keep the two apart, and none of them ever produces an all-clear or touches the last known alerts when a check fails:

- **Per place** (`feed_health.py`, `weather_feed_health.json`): last successful check, last attempt, failures in a row and why, and the last alerts provided. A service is called unreachable after about 10 minutes and at least 3 failed attempts in a row, sooner (2 minutes and 2 attempts) when an alert was active at the last good check. The listener is told **once** ("Quill Weather cannot reach <service>. Alerts may be missing. The last successful check was at 3:12 PM, and it found no alerts."), reminded only after 30 minutes, and told once when it recovers ("Weather alerts are back"). In Safe Mode network checks are off by choice and are reported as such, never as "unreachable". Data older than 15 minutes is spoken with an "as of" time. The watch speaks the notice and shows a toast; the background check toasts it.
- **Per service and place** (`source_health.py`, `weather_source_health.json`): which of the National Weather Service, Environment Canada, MET Norway and MeteoAlarm is having trouble for which place, and which places no service covers. It is the "Alert services by place" section of Alert Feed Status.
- **Per data feed** (`data_feed_health.py`, `weather_data_feed_health.json`): thirteen feeds, each registered once (Open-Meteo recent days, history, nowcast, UV, normals, pollen, marine and "around you"; the Weather Service's station readings and forecast discussion; NOAA RCC-ACIS; the Storm Prediction Center outlook; the Hurricane Center storms). A failure is spoken as "Quill Weather could not get this from <service>: <reason>. This is not the same as no data. Try again in a few minutes."

The tray tooltip is rebuilt from the first tracker after every round (section 12.1), and the start summary says which places "could not be checked just now" and how long ago the last good check was, instead of counting them clear.

### 33.6 Open-Meteo extras and the keyless sources

All Open-Meteo requests go through one gate (`open_meteo_limits.get_json`): a budget of 2,500 calls a day per install, and a back-off on "too many requests". Each extra is optional and reports to the data feed tracker.

- **Rain soon, the glance ahead and daylight** (`nowcast.py`): one request. Rain or snow in the next two hours from 15-minute data ("Light rain starting in about 30 minutes."; Open-Meteo has true 15-minute data only over North America and central Europe, and elsewhere the sentence says the steps are estimated); the next four hours (the temperature now and where it is heading, any change in the sky, the highest chance of precipitation, strong wind); and today's daylight against yesterday's. **Weather > Next Few Hours** speaks only these. In Weather Now they follow the conditions when **Rain or snow starting soon**, **The next four hours at a glance** and **Daylight today against yesterday** are checked in Settings (all are by default).
- **Report Fields** (`Weather > Report Fields...`, Ctrl+Shift+E): choose extra current-weather fields from a catalogue, in the order read, with **Add**, **Move Up**, **Move Down**, **Remove** and a *Meaning* box; **OK** saves them and says how many were chosen, **Cancel** changes nothing. Each is formatted from the unit Open-Meteo says it sent.
- **Pollen and sea** (`sea_and_pollen.py`): pollen only in Europe (Copernicus CAMS), because an empty line elsewhere would read as "no pollen"; the sea line only where Open-Meteo has marine data, an inland place being remembered for the session so it is not asked again.
- **Weather Around Me** (`around.py`, Ctrl+Shift+R): a spoken stand-in for radar. One multi-location request samples the place and eight compass points on two rings (about 25 and 50 miles out), and each wet point becomes a line -- what it is, how far, and whether it is moving toward the place, judged from the surface wind at that point, which the report says once is only a rough guide.
- **Forecast Sources** (`area_sources.py`, `nws_extra.py`, `open_meteo_extra.py`, `severe_outlook.py`): Right Now at the Station (the first of the nearest stations that reports a temperature, with its age); Forecast Discussion and Hazardous Weather Outlook (the forecasters' text, cleaned to read aloud, in a read-only report window with Copy); UV Index Today (the strongest hour and the stretch at UV 3 and above); Warmer or Colder Than Usual (today's forecast high against the usual one, worked out once per place from fifteen years and kept); Severe Storm Outlook (the Storm Prediction Center's three-day outlook, five levels from marginal to high, always called an outlook and a risk, never a warning); Tropical Storms (the Hurricane Center's active storms, with distance and direction). The last two apply to United States places. In Weather Now each appears only when it has something to say, and a source that cannot be reached says so.
- **Air quality, the moon and the time** come with the report: air quality from Open-Meteo, the moon's phase, illumination, moonrise and moonset computed locally (rise and set can be a few minutes off), and the two-clock time line.

### 33.7 Weather History and Weather on a Past Date

**Weather > Weather History...** (Ctrl+Shift+T) answers "how does this compare?" in words first. Fields: *Place*, *Kind of lookup* (**On this day, over the years**; **Another date, over the years**; **A date range**), *Month* and *Day*, *Years to look back* (1 to 85; the starting value is 20, and the last value used is kept), *From* and *To* (year-month-day), **Look Up**, **Go to Date...**; then a *Summary* box (how it compares with normal, the records, how often it rains on this date), a *Day by day* list (Date, Conditions, High, Low, Precipitation), **Copy** and **Close**. Enter or Ctrl+G on a day opens it in Weather on a Past Date. A range is at most 366 days; when the range typed reaches before 1940 or past today, or runs past that length, the answer begins by saying what was left out and why.

**Weather > Weather on a Past Date...** (Ctrl+Alt+D) reads one past day like the current report: a *Date* field that takes plain words, a *Weather that day* box, an *Hour by hour* list, *Days in this span* when a year or a month was typed, and the last ten dates (*Recent dates*). The date field reads `2011-03-14`, `14 March 2011`, `March 14, 2011`, `3/14/2011` or `14/3/2011` (in the order the system writes dates, and it says which it read), `today`, `yesterday`, `3 days ago`, `last week`, `a year ago today`, a year alone, or a month and year. It says why a day cannot be used: in the future, or before 1940. The buttons are **Go**, **Back a Day**, **Forward a Day**, **Same Day Last Year**, **Same Day Next Year**, **Copy Day**, **Save Range...** and **Close**. Keys: Alt+Left and Alt+Right move a day (add Shift for a week); Page Up and Page Down a day outside the reading box, the lists and the Place list; Ctrl+Page Up and Ctrl+Page Down a month; Ctrl+Shift+Page Up and Ctrl+Shift+Page Down a year; Ctrl+G returns to the Date field; Ctrl+S is Save Range. **Save Range...** opens *Save Weather for a Date Range* (*From*, *To*, *Format*: Spreadsheet (CSV) or Plain text, **Save...**).

How it gets the data. The last 92 days come from Open-Meteo's forecast service with `past_days`, with no delay; anything older comes from the historical-weather service, Copernicus ERA5 reanalysis, which runs from 1940 to about five days ago, and the newest days are filled from the recent data. A day is one small request, five at a time; every answer is kept for good in one JSON file per place under `weather_history/` (coordinates rounded to about a kilometre; values stored in metric so changing the temperature unit never empties it), so a second look at a date costs no request. The newest seven days are fetched again after six hours. For United States places the comparison uses the nearest good station's 1991-2020 normals and its records for that calendar day from NOAA RCC-ACIS (records refetched after 30 days); everywhere else the comparison is with the years looked up and the summary says so -- a "record" from twenty years of reanalysis is never called one. A failed request leaves its dates listed as failed: "could not reach" is never mistaken for "no data". The credits (Open-Meteo, Copernicus ERA5, NOAA RCC-ACIS) are shown under every result.

### 33.8 Wind unit by country

Wind is not simply metric or imperial. The wind unit starts from the country of the first place saved, and only while the listener has never chosen one: metres per second for Norway, Sweden, Finland, Denmark, Iceland, Estonia, Latvia, Lithuania, Russia, Ukraine, Belarus, China, Japan, South Korea and the Netherlands (the countries whose national services publish it); miles per hour for the United States and the United Kingdom; kilometres per hour everywhere else. It is applied when the first place becomes primary, announced ("Wind is shown in kilometers per hour for this country."), and never from coordinates alone: a bare latitude and longitude changes nothing. Choosing any unit in Settings, even the one already showing, ends the default for good, and a settings file written before the rule counts as a choice already made.

### 33.9 Settings files and damaged-settings recovery

State is held in the files listed in section 16.1, each written atomically. `weather_settings.json` and `weather_monitor.json` are checked as they are read. A file that is not valid JSON, or is JSON of the wrong shape, starts from defaults; a file that is readable but holds a value the app cannot use -- a number such as `1e309` or `NaN` for the refresh time, a length or a repeat count -- keeps the default for that value. In both cases the file is copied aside as `<name>.damaged-<date>-<time>.json` (once per file per launch, before anything can save over it), and when the window is up Quill Weather says once: "Some of your Quill Weather settings could not be read, so Quill Weather is using its defaults for them. Your file was kept as <name>, in <folder>." (for the watch file, "alert watch settings"). If the copy cannot be made the sentence says the file was left where it is. Every other store reads a missing or unreadable file as empty or default (alert choices, place watch, health trackers, the source cache and the recent dates), and a tolerant reader clamps each value into its legal range.

### 33.10 The first place and a failed refresh (FUX-09, FUX-13)

**FUX-09, the first-place line.** With no saved place, the main window used to open on Open Weather Center and speak "Add a weather location to begin monitoring." as it was being built, where the screen reader's own reading cut it, naming no key. Now a line above the buttons, shown only while there is no place, says so with the live key -- "No weather location yet. Add Location (Alt+A) finds a place anywhere in the world by ZIP code, city or address, over the internet." -- takes launch focus and is read as a normal control; the first place hides it and focus goes to Open Weather Center. Started in the tray with no place, the line is spoken once. The empty Weather Center says the same with the same key.

**FUX-13, a failed refresh.** A failed refresh keeps the last report, never calls it current, and says so: "Could not load weather for <place>: <reason>. Still showing the earlier reading, checked at <time>. Refresh (Alt+R) tries again." When the window is showing another place's reading it says "for <that place>". The Weather Center also records when each reading was fetched, so the local-time line says "checked just now" only for a reading that was.

**Stale answers and focus.** A slower earlier fetch never fills a window once a newer one has been asked for; a refresh keeps the reader on their own row in all four lists (an alert by its id, a period by its name, an hour by its time, a day by its date) and, when the alert being read has gone, says so once. The Location chooser is rewritten only where it differs, so it is not read again.

### 33.11 Tests and gates

- **Unit tests** under `tests/unit/` cover the weather core, the dialogs, the app frame and the Windows startup and scheduled-task code, as listed in section 24, with the contract fixtures in `tests/unit/core/fixtures/weather_sources/`.
- **GATE-WEATHER-HELP** (`quill/tools/weather_help_audit.py`, in `platform_report` as `weather-help`; `tests/unit/tools/test_weather_help_audit.py`): every Weather window answers F1 with its purpose and then the focused control's own help, written inline beside the control; a new control fails the build until it has a sentence. The authored text is `quill/core/weather/surface_help.py`, rendered into `docs/f1-help-reference.md`.
- **GATE-DOCMENU for Weather** (`tests/unit/docs/test_documented_menus_weather.py`): the changelog and user guide are read against the real menu bar built from an empty data folder, so a document cannot send people to a menu a new install lacks. With the shared chord gates (`test_documentation_chords.py`, `test_documented_chord_ownership.py`) a key a document teaches must be bound to what it names.
- **Menu and window gates:** `test_menu_accelerators.py` (every item shows a working key, no key claimed twice), GATE-14 access keys, GATE-DPI, GATE-REACH (every window reachable from an app entry point), GATE-BRAILLE, GATE-13 (nothing the screen reader already says is announced), and GATE-EC (every error class carries a `QUILL-WEATHER-...` code).
- **Safety of data:** the network-egress audit lists every outbound call site; Safe Mode refuses every Weather request; a wording gate keeps "update" and "check" in place of the older words for a check box.

### 33.12 Limits worth stating

- The coverage outlines are about 20 km coarse; a place on a border is decided by the service's own answer.
- The hourly forecast exists only for United States places; elsewhere the report is the Open-Meteo forecast and daily outlook.
- Alerts exist for the United States, Canada, Norway and the MeteoAlarm countries of Europe; for the rest of the world Quill Weather says it has no service for the place and that this is not the same as no alerts.
- Quill Weather is an additional tool. Delivery can be delayed or interrupted by the network, the computer, a service or the software, and it must not be a listener's only source of emergency information.

---

## Standalone Quill Weather app -- requirements

These requirements are specific to Quill Weather **as its own app**, distinct
from the shared weather feature set above.

1. **Own process, own window, own tray icon.** A separate, single-instance app
   (IPC slot `weather`), distinct from QUILL, Quill Radio, and Quill Cast, so
   all can run at once without blocking each other.
2. **Persistent, low-footprint watch.** No audio, AI, transcription, braille, or
   speech-synthesis *stacks* are bundled -- a much smaller download than Quill
   Radio. (Announcements still reach speech and a braille display, via the user's
   screen reader; see item 9. Nothing about that requires bundling an engine.)
   The build MUST also exclude libraries the app never runs at runtime that a
   broad packaging rule would otherwise force in -- the i18n build tool, PDF
   stack, data-science, imaging, and video libraries. It keeps the alert watch running while minimized to the
   tray, resumes on launch, and offers a run-at-login option and an OS-scheduled
   background check (no persistent process required).
3. **Independent distribution and updates.** Its own installer and portable
   build. Update checking uses the **one shared Quill release feed**, from which
   each app resolves **only its own release asset** (`Quill-Weather-Setup-*.exe`
   for an installed build, `Quill-Weather-Portable-*.zip` for a portable one) and
   its own app tag's version, so a Quill Radio release can never be offered as a
   Quill Weather update and no app needs a separate repository. Quill Weather and
   Quill Radio share weather code but release independently. Quill Weather
   participates in the shared **QuillVille Runtime** distribution model, with a
   portable edition and a full (shared-runtime) installer, detailed below.
4. **No sibling launcher.** Quill Weather has no menu or tray row that opens
   another QuillVille app. Until 2026-12-01 it carried the family's top-level
   **QuillVille** menu (Alt+Q, "Open <app>" for each released sibling, with the
   Ctrl+Alt+Shift+F7 to F11 keys) and tray rows for QUILL, Quill Radio and QUILL
   Transcribe; Jeff removed them across the family that day. The listener opens
   each app from the Start menu or its shortcut. On one machine the apps share a
   data store.
5. **Feature customization.** Switchable areas (Alert Monitoring, NOAA Weather
   Radio) via Options > Customize Features..., using the shared
   `core/app_features` model and dialog; a disabled area's menu is omitted.
6. **NOAA Weather Radio caveat.** Finds the user's local transmitter but, having
   no audio engine, cannot play it; directs the user to Quill Radio for playback.
7. **Global show/hide hotkey.** A system-wide key, chosen by the listener in
   **File > Show and Hide Key...** (Ctrl+Alt+Shift+H), toggles the app between
   showing and hidden-to-tray from any application, even without focus --
   hiding tucks the window away while alert monitoring keeps running, showing
   restores and focuses it, and the app speaks "hidden to the tray" or "shown".
   **There is none by default** (2026-10-05): Ctrl+Alt+Shift+W, the key until
   then, is a menu key in other QuillVille apps, and a registered hotkey takes
   it from all of them. The picker refuses any key a family app uses as a
   command or as its own show/hide key, in one sentence naming the app
   (`quill/core/family_chords.py`), and a listener who had the old key is moved
   to none and told once at the next launch (`quill/core/show_hide_keys.py`). Windows-only, via `RegisterHotKey` (the same mechanism as the
   family's hardware media keys), and strictly best-effort: if another process
   already owns the chord, Quill Weather does not grab it -- no error, no crash --
   and the tray icon still shows and hides the window. Implemented in
   `quill/ui/app_shell.py` (`_register_tray_hotkey`, `toggle_window_to_tray`)
   with a shared wx-free chord parser in `quill/ui/tray_hotkey.py`, wired for
   Quill Weather in `quill/apps/weather.py`.
8. **Multi-location alert monitoring, on by default.** Weather Guardian MUST
   watch every saved location unless an explicit watch list narrows it, so a
   dedicated weather watcher covers home, work, and family out of the box rather
   than the primary location alone. The monitor config carries a location-id list
   resolved as: explicit list, else the legacy single location field, else the
   primary location; loading a pre-multi-location config migrates the single id
   into a one-item list and keeps the legacy field in sync for older readers.
   Each tick is a **round** -- one fetch per watched place, one monitor state per
   place, a round-pending counter so N places arm exactly one next timer rather
   than N overlapping ones, per-location sound/toast/announcement, and a unioned
   save of notified alert ids so the OS-scheduled background check never
   re-toasts an alert the window already spoke. The baseline round speaks **one**
   combined summary ("3 places: Tucson, Boston, and Reno. No active alerts right now."),
   collapsing to the natural single-place wording for one location; start, stop,
   and status wording say either the place name or "N places". Which
   places are watched is chosen in **Weather > Alert Choices... > Places**
   (section 33.4): a place can be switched off, snoozed, watched until a time,
   put on a schedule, or grouped, and the monitor config keeps the list of
   switched-off places (`muted_ids`) beside the watch list.
9. **Announcements on every channel the app can reach.** Quill Weather MUST
   deliver each announcement through the shared announcement service rather than
   straight to speech: speech, a connected **braille display**, the status
   line's message slot, and the accessibility test capture. A failing channel
   MUST be isolated -- a display unplugged mid-sentence or a screen reader that
   went away costs that channel only, never the message. Braille MUST be written
   through the screen-reader bridge (the app bundles no braille stack of its
   own), MUST coalesce a burst of differing messages into one write per short
   window so a display is not flashed faster than it can be read, and MUST hold
   an error rather than let the next routine message wipe it. The governing
   preferences (braille on/off, braille style, dedupe window, sticky errors,
   sound cues in apps) are shared settings edited in QUILL and honored here,
   since the family shares one settings store per machine. Quill Weather does
   expose the shared **Repeat Last Announcement** and **Announcement Self-Test**
   commands through its Command Palette. Its Help menu also exposes **Activity**
   (Shift+F9) and **Repeat Last Result** (F9), using the shared session result log. **What's New**
   (Ctrl+Shift+F1) opens the app's changelog as HTML in the browser through the
   family's shared `quill.ui.whats_new`, as in every QuillVille app.

10. **Alerts from every service that covers the place, and a failure is never
    "no alerts".** Quill Weather MUST ask the National Weather Service,
    Environment Canada, MET Norway and MeteoAlarm only about the places each
    covers, fold the answers into one alert list, show each issuer's own words
    and the credit its licence requires, and record each service's outcome. A
    service that cannot be reached MUST be reported as unreachable, naming it,
    and MUST NOT clear an alert or produce an all-clear; one service failing
    MUST NOT hide another's alerts; a place no service covers MUST be said to be
    uncovered, not clear (section 33.3).
11. **Choices never lose an alert, and Extreme is never hidden by accident.**
    Whatever Alert Choices hide from speech MUST stay in the alert list and in
    Alert Feed Status. An Extreme alert MUST be told whatever the selection
    says, unless the listener has deliberately turned that off after being told
    what it means; the same holds for quiet hours, snoozes and schedules
    (section 33.4).
12. **A damaged settings file is kept, not silently overwritten.** A readable
    settings or watch file with unusable values MUST be copied aside before
    anything can save over it, the app MUST start safely, and it MUST say so
    once, naming the copy (section 33.9).
13. **Wind starts in the unit the country's forecasters use**, only until the
    listener chooses one, and never over a choice (section 33.8).
14. **Free services are used politely.** Open-Meteo requests MUST go through
    one gate with a daily budget and a back-off on "too many requests"; a
    refusal MUST be reported as "could not reach", never as "no data"; history
    MUST be cached for good so that looking at a date again costs no request
    (sections 11.8 and 33.7).

### Distribution model: editions and the QuillVille Runtime

Quill Weather ships under the shared **QuillVille Runtime** model used by every
QuillVille app (QUILL, Quill Radio, Quill Weather, and QUILL Audio Studio).

**The shared runtime.** All QuillVille apps share one Python runtime, the
QuillVille Runtime, installed once per user and reused by all of them. Install it
a single time -- through any app or installer that needs it -- and every app
added afterward starts instantly, with no second copy of Python. The runtime is
**reference-counted**: each app that depends on it registers a reference, and the
runtime is removed only when the last app that needs it is uninstalled. This
keeps total disk use down (one runtime, not one per app) without ever pulling the
runtime out from under an app that still needs it.

**Editions.** Two downloads are offered for Quill Weather:

1. **Portable** (`Quill-Weather-Portable-<version>.zip`) --
   fully self-contained: runs from a USB stick with no installation and no
   internet, carrying a genuine, unmodified copy of Python. Weather bundles no
   audio, AI, transcription, braille, or speech-synthesis stacks, so this build
   is already compact. A `data` folder beside the exe with a `storage-mode.json`
   marker (`{"mode": "portable"}`) keeps all state on the removable medium.
2. **Shared installer** (`Quill-Weather-Setup-Shared-<version>.exe`) -- runs per
   user without elevation and includes the shared runtime, installing it if
   absent. It adds the app, a Start Menu entry, an uninstaller, and the shared
   data store. A per-app version marker keeps About and updates independent of
   the shared runtime's other apps.

Both editions include their required runtime. Neither downloads one on first
launch. The portable launcher must remain offline when its bundle is damaged;
the installed launcher may repair a missing shared runtime with the user's
consent. Portable Weather must not register a Windows startup entry or a
scheduled background task on its host. The corresponding menu choices must
explain this and show their actual disabled state.

**Security and antivirus (requirement).** The app's launcher MUST be a genuine,
tiny native program, and the bundled Python MUST be the official, unmodified
build. Earlier builds used a renamed and modified copy of Python's `pythonw.exe`
as the launcher, a pattern some antivirus engines flagged as a false positive;
that pattern is eliminated. This reduces spurious antivirus detections across the
whole QuillVille family and complements (but does not replace) code signing:
Authenticode signing is an opt-in step of the release build, so a build made
without it is unsigned.
