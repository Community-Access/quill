# Quill Weather 3.2.0 Release Notes

## 3.2.5

Quill Weather 3.2.5 tells you what an update is doing. After **Install and
restart now**, a small window titled "Updating Quill Weather" follows the
update in words and with a progress bar, offers Cancel while stopping is safe,
and Weather opens again by itself and says "Updated to 3.2.5."

### A newer toolkit, and two fixes

- Quill Weather is now built on wxPython 4.4.0, the toolkit that draws its windows, menus and lists. Nothing you use has moved, and your settings carry over.
- If you close Quill Weather from the taskbar while one of its windows is waiting for an answer, or an update or Windows closes it, all of it closes now. Before, it could keep running with no window.
- With JAWS and a braille display, a message shows for the flash time you set in JAWS, then the line you were reading comes back.

## 3.2.4

Quill Weather 3.2.4 is about trusting what the measurements say. Current
conditions used to come from the first station on the National Weather
Service's list, which on a mountain could be an airport thousands of feet
below you. Now Quill Weather looks at up to four nearby stations, weighs
distance and height, uses the best one with a reading from the last hour, and
tells you where it is: "Observed at Asheville Regional Airport (KAVL),
December 27 at 2:08 PM (National Weather Service). About 27.4 miles from the
selected location. Station elevation 2,165 feet. About 4,232 feet lower than
the selected location's estimated terrain elevation (Open-Meteo)." An old
reading is called one, and a model estimate is never presented as a
measurement.

**Recent Rain** no longer calls everything rain. NOAA's estimate and a
volunteer gauge's total are the liquid equivalent of rain and melted snow, so
you hear "Gauge-informed NOAA MRMS estimate: about 0.42 inches of
liquid-equivalent precipitation in the 24 hours ending 7:00 AM Eastern time on
December 27, 2026." Every line starts with the NOAA estimate it comes from,
gauge-informed or radar-only, so one line heard on its own still says which it
is. Each nearby CoCoRaHS gauge
gives its new snowfall separately, for example "New snowfall depth: 3.5
inches.", and says "not reported" when the observer did not measure snow,
which never means no snow fell.

Help > What's New now always opens: the installer always puts the changelog
in place, and a copy without one opens the changelog on quillforall.org. The
user guide has a new section on moving to a new computer. Help > Check for
Updates offers 3.2.4 to 3.2.3, and your places, alert choices and settings
carry over.

## 3.2.3

Quill Weather 3.2.3 makes **Next hour** say clock times instead of "periods".
The forecast comes in 15-minute periods that end on the quarter hour, and 3.2.2
spoke of "the first partial forecast period" and "the final period". Now, in
the place's own time zone, it says for example "This forecast covers 10:15 AM
to 11:15 AM, in four 15-minute periods. The 15 minutes under way now, until
10:15 AM, are not counted in the total.", and gives a clock time beside the
minutes from now for when precipitation is first forecast and when the last
wet period ends. The amounts and the total do not change. The nearby volunteer
rain gauges in **Recent Rain** now end with a source line naming CoCoRaHS,
the Community Collaborative Rain, Hail and Snow Network. Help > Check for
Updates offers 3.2.3 to 3.2.2, and your places, alert choices and settings
carry over.

Quill Weather 3.2.0 was released on 24 December 2026, the first app offered
in QuillVille, and build 2 follows it. These notes cover everything that is
new since 3.1. Help > About shows the exact build you have.

## Build 2

Build 2 fixes an "Out of window IDs" error that could appear when closing
Quill Weather after a long session. It also makes **Install and restart now**
more dependable: when an update brings a newer copy of the QuillVille Runtime,
the shared program Quill Weather runs on, Quill Weather now opens again after
the update finishes. Help > Check for Updates offers build 2 to build 1, and your
places, alert choices and settings carry over.

## Start here

Three things change in this release, and each has its own part below.

- **You can check alerts anywhere, without saving the place.** Weather > Browse
  Weather Alerts looks up official alerts for a region or for any place you
  search for.
- **Your saved places are easier to find and to arrange.** Browse a country's
  bundled cities when you add a place, and move saved places into the order
  you want.
- **Compact Report reaches further.** More of the app follows your choice of a
  short report, and a daily outlook is easier to read line by line.

A small repair to the tray menu closes the list.

## Check the alerts wherever you are headed

Open **Weather > Browse Weather Alerts...**, or find **Browse Weather Alerts**
in the Command Palette. First choose where to look. You can check every
National Weather Service area at once, one U.S. state or territory by its
two-letter code (such as AZ), all of Canada, or Norway or one of the countries
that publish through MeteoAlarm. To check one particular place, choose
**Search for a place** and type a city, postal code, address, named place,
forecast zone or coordinates. If the search finds more than one match, Quill
Weather asks which you mean. The place is checked, not saved, so your list of
places stays exactly as it was.

Press **Load Alerts** and listen to the **Check status** line. It names the
source and the time of the check, and it tells three outcomes apart: a clear
result with no alerts, an area the source does not cover, and a feed that
could not be reached. If a later refresh fails, the browser keeps the results
it already had and says they are earlier results, with the time they were
checked.

### Narrow the list to what matters

Three filters work together. **Severity** keeps one level, from Extreme down to
Minor. **Hazard type** keeps one category or one official event. **Filter by
hazard, area or issuer** keeps the alerts whose words match what you type. For
example, load Arizona, type Pima in the filter, and choose a flood category to
see only the flood alerts for Pima County. When you have filters you like,
**Save Filters as Default** keeps them for the next time the browser opens.

For a quick overview, press **Hazard Summary**. It groups the matching alerts
by hazard, and for each one says how many alerts and areas there are and the
earliest known end time.

### Read the whole alert

Arrow to an alert in **Results** and press Enter, or choose **Open Full
Alert**. The issuer's original wording and instructions open in a window you
can read with the arrow keys and copy. For Norway and the MeteoAlarm
countries, the full warning is fetched when you open it. If only the feed's
summary is available, the window says so at the top.

The browser is for looking. Which alerts your background watch announces is
still decided in **Alert Choices** (Ctrl+Alt+Shift+C).

## Find and arrange your saved places

When you add a place with **Weather > Add Location...**
(Ctrl+Alt+Shift+L), you can now choose **Browse Countries**, pick a country,
and browse the cities that come with Quill Weather. For anywhere that is not
on that list, the search field works as before. If a place you choose is
already saved, Quill Weather tells you rather than adding it twice.

To change the order of your saved places, open the **Places** menu and choose
**Move This Place Earlier** or **Move This Place Later**. The place you are on
stays selected while it moves, and Next Place (Ctrl+Page Down) and Previous
Place (Ctrl+Page Up) follow the new order.

## Read more of the app in Compact style

Choose **View > Compact Report** (Ctrl+Shift+K), or change **Report style** in
Settings (Ctrl+Comma). In 3.2.0 your choice carries through to the hourly and
daily forecasts, the details in Weather Center, Weather on a Past Date
(including the text you copy from it), and Weather Around Me.

A daily outlook now gives the high, the low and the chance of precipitation a
line each, so you can arrow straight to the one you want. When a wind speed is
missing, the report says it is unavailable instead of leaving a gap. And when
Weather Around Me can only check part of the area for nearby precipitation, it
tells you the coverage is incomplete.

## A steadier tray menu

The **Watched Places** submenu on the tray icon could, after being opened many
times in a long session, run the menu out of room and stop responding. It now
tidies up after itself each time it closes, so it keeps working however often
you use it.
