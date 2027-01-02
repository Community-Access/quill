# Quill Weather 3.2 Release Notes

These notes cover every 3.2 release, newest first. To see which version and
build you have, open Help > About Quill Weather (Ctrl+Alt+A).

## 3.2.5

Quill Weather 3.2.5 changes what happens around your weather, not the weather
itself. Updates tell you what they are doing from start to finish. Installing
from QuillVille asks you nothing. Two faults are fixed: one could leave Weather
running with no window, and the other held short messages on a JAWS braille
display.

Your places, alert choices and settings carry over.

## Updating in 3.2.5

### A window that follows the update

Open Help > Check for Updates (Ctrl+Alt+U) and choose **Install and restart
now**. Quill Weather closes, and a window titled "Updating Quill Weather" takes
its place. Focus is on one line of text that says what is happening. Arrow
through it, or read it again, whenever you like.

The line moves through these steps, in words, with a percentage when the
installer gives one:

- Waiting for Quill Weather to close
- Preparing to install
- Closing programs that use the files being replaced
- Installing the shared runtime, when the update brings a new one
- Installing Quill Weather
- Finishing

A progress bar shows the same thing. New steps are spoken and sent to braille
at most once every thirty seconds, so a quick update does not talk over you.

The version you already have starts this window, and 3.2.4 and earlier do not
have it. Updating to 3.2.5 therefore looks the way updates always have. You
should meet the window the next time you update after that.

### Cancel while it is safe

**Cancel** stops the update before anything is changed, and Quill Weather opens
again as it was. It is offered only while stopping is safe. Once files are being
replaced the button goes, focus moves to **Close**, and you hear why.

### Close the window and carry on

**Close**, or Escape, closes only the window. The update keeps going, and
Quill Weather opens again when it is done.

### Quill Weather says how it went

When the new version opens, it says "Updated to 3.2.5.", with the number of the
version you now have. If you cancelled, it says that nothing was changed. If the
new version could not be installed or would not start, Quill Weather goes back
to the version you had and tells you what happened.

### When the update brings a new runtime

The QuillVille Runtime is the shared program that Quill Weather and the other
QuillVille apps run on. Windows closes every program that uses the runtime
before it can be replaced, and that includes the update window. If the window
goes away part-way through, wait. The update carries on without it, and Quill
Weather should open again by itself.

### The installer's own pages, if you prefer them

Updates now run quietly, with no pages to answer. To see the installer's pages
instead, open QuillVille and turn on **Show Each Installer's Full Setup Window**
in its Options menu. It applies to every QuillVille app, Quill Weather included.

### Portable copies

A portable copy updates itself as before, without the new window, because it has
to replace the folder it runs from. It still says which version you have when it
opens again.

## Installing 3.2.5

### A quiet first install from QuillVille

When QuillVille installs Quill Weather for the first time, there are no pages to
answer. You get an icon on your desktop. What's New and the changelog are
installed, and the tutorials are part of Quill Weather. The user guide and
release notes are left out, so Help > User Guide and Help > Release Notes have
nothing to open. Read the
[Quill Weather user guide](https://www.quillforall.org/docs/weather-userguide.html)
on the web instead.

### Every choice, if you run the installer yourself

The installer you download still shows all its pages. Choose the full
installation to have the user guide and release notes on your computer. Help >
User Guide (Ctrl+Alt+G) then opens without an internet connection. You can run
it over a copy that QuillVille installed.

## Places and commands in 3.2.5

### One rule for which place you hear about

Show a place, and every command in the Weather and AI menus is about that place.
This includes Next Few Hours, Weather Around Me, all of Forecast Sources, Watch
This Place, Should I Go Out? and both past-weather windows. Before, some of them
used your primary place instead.

Quick Weather is the one exception. It always tells you about your primary place,
whichever place is showing.

To try it, press Ctrl+Page Down to show another place, then Ctrl+Shift+U for Next
Few Hours. You should hear "Getting the next few hours for", then that place's
name.

### More in the Command Palette

Press Ctrl+Shift+P and type "rain". Recent Rain is now in the list. So are Flood
Risk, Storms Nearby, Weather Brief, Check Coastal Water Levels, Check Aurora,
NOAA Weather Radio and every command in the Places menu.

### Turning off an area hides all of it

If you turn off NOAA Weather Radio in Options > Customize Features, all three of
its rows leave the Weather menu, not two. If you turn off Alert Monitoring, its
commands leave the Command Palette too. The change shows the next time you open
Quill Weather.

## Windows and braille in 3.2.5

### Closing Quill Weather closes all of it

You can close Quill Weather from the taskbar while one of its windows is waiting
for an answer. An update, or Windows shutting down, can close it at the same
moment. In each case the waiting window is now cancelled and all of Quill
Weather closes. Before, it could keep running with no window to return to.

If you have set the Close button to keep monitoring in the tray, closing still
leaves Quill Weather watching there.

### JAWS braille messages clear themselves

With JAWS and a braille display, a short message from Quill Weather now shows
for the flash message time set in JAWS. Then the line you were reading comes
back. Before, the message could stay on the display.

### A newer toolkit

Quill Weather is now built on wxPython 4.4.0, the toolkit that draws its
windows, menus and lists. Nothing has moved, and every key is the same.

## Get 3.2.5

### If you already have Quill Weather

Open Help > Check for Updates (Ctrl+Alt+U) and choose **Install and restart
now**.

### If you are new to Quill Weather

Download it from the
[Quill Weather download page](https://www.quillforall.org/weather/#downloads).
Choose the installer for your own computer, or the portable copy for a USB
drive.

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

Help > What's New (Ctrl+Shift+F1) opens the notes for the version you have, and
Help > Changelog (Alt+Shift+F12) has every version's.

File > Back Up Family Settings (Ctrl+Shift+F10) and File > Restore Family
Settings (Ctrl+Shift+F11) keep the settings of every QUILL app in one zip file,
your places and alert choices among them. The user guide explains how to move
to a new computer with it.

Your places, alert choices and settings carry over.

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

## 3.2.2

### Recent Rain works again

In 3.2.1, Recent Rain said its data was unavailable for every place. It now
gives one of three answers: how much fell, no rain in the 24 hours ending at a
time you hear, or unavailable, with the reason. Choosing a 7 AM window in Rain
Details works too.

### Radar rain amounts are right

Radar-only figures were read in the wrong unit and could be many times too
high. They now agree with NOAA's gauge-informed estimate and nearby gauges.

### Every source is named

The last line of the weather report names every service whose figures it shows,
once each, in plain sentences.

## 3.2.1

### Nearby volunteer rain gauges

For a place in the United States, Recent Rain also lists up to three CoCoRaHS
volunteer gauges within about 25 miles, with what each measured and when. Your
coordinates stay on your computer.

### A clearer Recent Rain

The summary starts with the place, the amount and the 24 hours it covers. Rain
Details has the source, times and raw figures, a choice of 24-hour window, and
a button to copy it all.

### AI that waits for you

In Choose Your AI, you can have a Windows notification tell you when an AI task
needs your answer, stops or finishes while Quill Weather is in the background.
It is off until you choose it. Install and restart now also waits when an AI
reply is still arriving or you have typed a message and not sent it.

### Help that says more

Get Help from Support includes how the last announcement reached you: through
your screen reader, through a Windows voice, or not at all and why. It never
includes what was said. About tells you about QuillVille when it is not on your
computer.

## 3.2.0 build 2

Build 2 fixes an "Out of window IDs" error that could appear when closing
Quill Weather after a long session. It also makes **Install and restart now**
more dependable: when an update brings a newer copy of the QuillVille Runtime,
the shared program Quill Weather runs on, Quill Weather now opens again after
the update finishes. Help > Check for Updates offers build 2 to build 1, and your
places, alert choices and settings carry over.

## 3.2.0: start here

Quill Weather 3.2.0 was released on 24 December 2026. Three things changed in
it, and each has its own part below.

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
