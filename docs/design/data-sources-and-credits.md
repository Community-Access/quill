# Data sources and the credits the code and docs must carry

Last checked against the code and guides on 2026-11-28. This is the permanent
record of every outside service QUILL's apps read, what each one asks of us in
return, and where the app shows it. The licence findings behind the Weather rows
are in `docs/design/weather-keyless-sources.md`.

## The rule

**Every data source must be free and keyless.** No service QUILL reads may need a
sign-up, an account or an API key from the person using the app. QUILL is free and
never sold, so a source whose free tier is limited to non-commercial use is
acceptable only while that stays true. A source that would need a key, a payment
or a contact-only agreement is not added; record why here instead.

Every service below also has a row in the network egress audit
(`quill/tools/network_egress_entries*.py`), which is where a new call site gets its
consent entry.

## The User-Agent rule

Every outbound request carries the one User-Agent that
`quill.core.http_client.user_agent()` builds:
`<product>/<version> (+https://www.quillforall.org; support@community-access.org)`.
The address is the project's support mailbox, never a personal one. NWS and MET
Norway require an identifying User-Agent with a contact (MET Norway answers 403
without one). No code path builds its own User-Agent string.

## The table

| Service | Used for | Credit or condition | Where the app shows it |
| --- | --- | --- | --- |
| Open-Meteo (forecast, archive, 15-minute rain, marine, air quality, pollen) | History, rain soon, approaching weather, marine, pollen, UV | "Weather data by Open-Meteo.com" under CC BY 4.0; credit Copernicus ERA5 for history and Copernicus CAMS for pollen. Free tier is non-commercial, about 10,000 calls a day per connection | Quill Weather Help > About (`ABOUT_BODY` in `quill/apps/weather_help.py`); user guide, "Where the data comes from, and fair use"; the history windows (`CREDIT_OPEN_METEO` and `CREDIT_ERA5` in `quill/core/weather/history_text.py`); the data-source line in `quill/core/weather/coverage.py` |
| NOAA RCC-ACIS | US station records and 1991 to 2020 normals | Credit the NOAA Regional Climate Centers | About; user guide; history windows (`CREDIT_ACIS` in `history_text.py`) |
| NWS (`api.weather.gov`) | Forecasts, alerts, observations, discussions | Send the User-Agent with the contact. US government data | About; user guide |
| MET Norway (MetAlerts 2.0) | CAP alerts for Norway | Identifying User-Agent; credit "MET Norway" under CC BY 4.0 and the Norwegian Licence for Open Government Data (NLOD 2.0), and say what we changed. No more than one alert poll every ten minutes; never re-fetch a CAP file | About; user guide; the alert details (`coverage.py`) |
| Environment and Climate Change Canada (ECCC) | Canadian alerts | **Data Servers End-use Licence 2.1.1**, not the Open Government Licence – Canada (the earlier plan said OGL). Credit: "Data Source: Environment and Climate Change Canada. Contains information licenced under the Data Server End-use Licence of Environment and Climate Change Canada." Alert text must be shown without altering its content or intent | About; user guide; the alert details (`coverage.py`) |
| SPC and NHC (NOAA) | Convective outlooks and tropical storms | US government data, public domain; no credit required, named anyway | About; user guide. Wording rule: an outlook is never called a warning, and storm positions say "not for navigation" |
| MeteoAlarm (EUMETNET) | Alerts for the rest of Europe | Free, no registration. Credit "EUMETNET - MeteoAlarm" with a link to www.meteoalarm.org, show the issue time, show the fixed disclaimer word for word, on terms equivalent to CC BY 4.0 | About; user guide; every alert's details carry the issuer, issue time, link and disclaimer (`credit_text` and `DISCLAIMER` in `quill/core/weather/meteoalarm.py`) |
| The user's own AI provider | Chapter summaries, questions, suggested titles (planned: Cast chapter summaries) | Each user's own account and terms; off until the person chooses a provider; nothing is sent before that. Not a QUILL data source, so there is no credit to carry, but the consent and the provider's name must be visible wherever text is sent | Choose Your AI and Which AI Am I Using (`quill/core/ai/ai_menu_layout.py`); the network egress audit. The Cast summary feature is not built yet: when it lands, its pull request must show the provider name before anything is sent |
| ffmpeg (already used) | Saving chapter and clip audio | Stay within its current licence | See the open question below |

## Open question: ffmpeg and MP3 output

Chapter and clip audio is cut with the bundled ffmpeg. Other parts of the app already ask ffmpeg for libmp3lame (for example
`quill/core/speech/ffmpeg.py` and `quill/core/audio/formats.py`), so the encoder is
expected to be present, but nobody has recorded which licence the shipped build
falls under. Whether the bundled build
can write MP3 (it needs an MP3 encoder such as libmp3lame, whose inclusion changes
which ffmpeg licence the build falls under) has **not been decided**. The choices,
when somebody decides:

1. Confirm the bundled build writes MP3 and that its licence terms are met as the
   build is shipped today.
2. If it cannot, choose between writing M4A for chapter and clip audio, and
   bundling a different ffmpeg build.

Until then, nothing here claims MP3 output for chapters or clips. Settle this
before the Cast chapter-audio work (podcast PR 6) ships.

## What the 2026-11-28 check found

* Every Weather credit above was present in Help > About and in the user guide.
  Nothing was missing from the app.
* The earlier plan named the Open Government Licence – Canada for ECCC. The
  licence the service actually publishes is the Data Servers End-use Licence, and
  the code and guide already use its wording; this document records the
  correction.
* The ffmpeg question and the Cast AI summaries are the only rows with nothing to
  verify yet.

## Keeping it true

A new outside service is added here in the same pull request as its code: its
row, the exact credit text, and where the app shows it. The credit goes in the
About text and in the user guide, and the keyless rule above applies before any
code is written.
