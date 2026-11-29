# Quill Weather: keyless sources (2.3.0)

Verified on 2026-11-28 against the live services, with the User-Agent that
`http_client.user_agent()` builds (no contact address added). Recorded responses
are in `tests/unit/core/fixtures/weather_sources/`; no test touches the network.

## What was verified, and what was found

| Source | Endpoint | Result |
| --- | --- | --- |
| Environment Canada alerts | `https://api.weather.gc.ca/collections/weather-alerts/items?f=json&bbox=...` | 200, GeoJSON. Properties: `alert_type`, `alert_name_en/fr`, `alert_text_en/fr`, `risk_colour_en`, `confidence_en`, `impact_en`, `status_en`, `feature_name_en`, `province`, `publication_datetime`, `validity_datetime`, `expiration_datetime`, `event_end_datetime`. Seen: `alert_type` warning, advisory, statement; `risk_colour` yellow; `status` issued, continued, **ended** (ended alerts are still listed, so they are dropped locally). |
| ECCC `datetime` filter | `...items?datetime=...` | **Not usable.** The collection publishes no temporal extent and answers every `datetime` form with HTTP 500 "query error". Expiry is judged locally from `status_en` and `expiration_datetime`. |
| ECCC licence | `eccc-msc.github.io/open-data/licence/readme_en/` | Data Servers End-use Licence 2.1.1 (August 2026). Free for any lawful use. Attribution required. **Alert text must be reproduced without altering content or intent**, so the text is passed through verbatim and only metadata is mapped. |
| MET Norway MetAlerts 2.0 | `https://api.met.no/weatherapi/metalerts/2.0/current?lat=..&lon=..` | 200, RSS (`item` has `guid`, `link` to the CAP file, `title`, `description`). Each CAP 1.2 file carries Norwegian and English `info` blocks. The `test_all` feed gave real CAP samples; its alerts have `status` Test and are never shown as live. |
| MET Norway terms | `api.met.no/doc/TermsOfService`, `/doc/License` | Identifying User-Agent (403 without it); no identical request before `Expires`; no more than one alert poll every 10 minutes; never re-fetch CAP files (they never change); truncate coordinates to 4 decimals. Licence: CC BY 4.0 and NLOD 2.0, credit "MET Norway". |
| NWS observation | `/points/{lat,lon}` -> `observationStations` -> `/stations/{id}/observations/latest` | 200. The stations URL returned is `/gridpoints/{wfo}/{x},{y}/stations`. Fields can be null (`windGust` was); units are in `unitCode`. |
| NWS forecast discussion | `/products/types/AFD/locations/{WFO}` then `/products/{id}` | 200. `productText` has the WMO header, `&&` section marks, `.KEY MESSAGES...` headings. `/products/types/HWO/locations/{WFO}` works the same. |
| NWS outside the US | `/alerts/active?point=` and `/points/` for Canadian points | HTTP **400** "out of bounds" and **404**. Read as "not covered", never as a failure. |
| Open-Meteo UV | `https://air-quality-api.open-meteo.com/v1/air-quality?hourly=uv_index,uv_index_clear_sky&forecast_days=1&timezone=auto` | 200, hourly arrays. |
| Open-Meteo archive | `https://archive-api.open-meteo.com/v1/archive?daily=temperature_2m_max,temperature_2m_min` | 200; 20 years returned 7,306 days. Usual temperatures are computed from 15 years, once per place, and cached for a year. The call is weighted as Open-Meteo counts it (about 79 calls) against the local daily budget. Free tier: 10,000 a day, 5,000 an hour, 600 a minute per address. |
| SPC outlook | `https://www.spc.noaa.gov/products/outlook/day{1,2,3}otlk_cat.lyr.geojson` | 200 (the host dropped some connections, so requests are retried by the next refresh, and a failure is spoken as a failure). Features carry `LABEL` TSTM, MRGL, SLGT, ENH, MDT, HIGH and `DN`, `VALID_ISO`, `EXPIRE_ISO`; shapes are MultiPolygons. The highest category that contains the point wins. |
| NHC storms | `https://www.nhc.noaa.gov/CurrentStorms.json` | 200, `{"activeStorms": []}` when quiet. The shape with storms is NHC's own sample at `/productexamples/NHC_JSON_Sample.json` (`latitudeNumeric`, `longitudeNumeric`, `intensity` in knots, `movementDir`, `movementSpeed` in mph), kept as a fixture. No storm was active on the day, so the live populated case still needs a check. |

## Design

* One alert model. `alert_sources.fetch_alerts` asks only the services that cover
  a place (`coverage.alert_sources_for`), merges their `WeatherAlert`s, and
  records each service in `source_health`. The watch, the background check, Quick
  Weather and Weather Now call it, so Canadian and Norwegian alerts get
  Guardian announcements, Alert Choices, quiet hours, Extreme break-through, the
  alert list and Alert Feed Status with no special cases.
* A failure is never "no alerts": if every service that covers the place failed,
  `AlertSourceError` names the service and the place's feed health records a
  failed check. Where two services overlap (the coarse outlines near the
  Canadian border), one answering is enough to speak and the other's failure is
  still recorded.
* `cap.py` is a general CAP 1.2 reader (defusedxml through `safe_xml`), so a
  later feed plugs in by adding a fetcher and a coverage outline.
* Severity: ECCC yellow, orange, red map to Moderate, Severe, Extreme and a higher
  stated impact can only raise it. CAP severity is copied. CAP kind (warning,
  watch, advisory) follows the response type, and a Severe or Extreme alert is
  never less than a warning. `WeatherAlert.event_key` carries the English name so
  Alert Choices sort a French or Norwegian alert correctly.
* Caching (`source_cache.py`): ECCC one minute; MET feed at least ten minutes (or
  its `Expires`); each CAP file once, forgotten only when the feed stops listing
  it; NWS points a day, stations a day, readings five minutes, text products half
  an hour; SPC and NHC half an hour; UV half an hour; normals a year.
* Safety wording: an outlook is never called a warning; observations are
  observations; storm positions say "not for navigation".

## Left for a live check

* A populated NHC `CurrentStorms.json` (none was active).
* A populated live MetAlerts `current` feed and ECCC alerts for a polygon at the
  user's own coordinates; the parsers were exercised on the real CAP test files and
  on live ECCC data.
* The SPC host's occasional dropped connections over a long session.

MeteoAlarm was not built: its terms need real-time redistribution inside ten
minutes with attribution, issue time, a link and a disclaimer.

Every service's credit text and where the app shows it is recorded in
`docs/design/data-sources-and-credits.md`.
