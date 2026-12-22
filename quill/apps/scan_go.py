"""F5 does the right thing (qs.md Part 4, item 2).

One key, whatever is in front of you:

- **no scanner yet**: Scan looks for one, and scans as soon as one is chosen
  (a lone scanner is chosen by itself);
- **Book mode on** (Scan > Book mode): each F5 scans the next book page and
  says when it is safe to turn it;
- **the feeder last chosen** (Scan > Scan from feeder): F5 runs the same feeder
  again, every sheet, without asking which one -- until a flatbed is chosen in
  Flatbed scanner, which makes F5 the flatbed again;
- otherwise the chosen flatbed;
- and before all of these, **Get pages from** (scan_source): with Camera, Phone
  over Wi-Fi or Pictures or PDFs chosen there, F5 opens that instead.

The scanner driver does not say whether paper is waiting in a feeder, so Scan
follows the way you last scanned rather than guessing.
"""

import wx


class ScanGo:
    #: (feeder, duplex) once a feeder is chosen; None means the flatbed.
    feeder_route = None

    def go(self, recognize):
        """F5 (and Shift+F5, the other way): scan by the route in front of you."""
        stop = getattr(self, "stop_timed_flatbed", None)
        if stop is not None:
            stop()
        if self.busy:
            return
        source = getattr(self, "source", None)  # Get pages from: camera, phone, files
        if source is not None and source.go(recognize):
            return
        if self.options.book_mode:
            if self.scanners.GetSelection() == wx.NOT_FOUND:
                self.say_no_scanner(recognize, book=True)
                return
            self.scan(recognize, book=True)
            return
        if self.feeder_route is not None:
            feeder, duplex = self.feeder_route
            self.busy = True
            self.say(f"Scanning every sheet in {feeder.name} again.")
            self.start_feeder(feeder, duplex)
            self.update()
            return
        if self.scanners.GetSelection() == wx.NOT_FOUND:
            self.say_no_scanner(recognize)
            return
        self.scan(recognize)

    def say_no_scanner(self, recognize, book=False):
        if self.scanners.GetCount():
            self.say("Choose a scanner in Flatbed scanner, Alt+C, then press F5.")
            return
        self.say("No scanner yet. Looking for one now; Scan will scan when one is found.")
        self.refresh(then=lambda: self.scan(recognize, book=book))

    def flatbed_chosen(self):
        """A flatbed picked in the list makes F5 the flatbed again."""
        stop = getattr(self, "stop_timed_flatbed", None)
        if stop is not None:
            stop()
        if self.feeder_route is not None:
            self.feeder_route = None
            self.say("F5 scans from the flatbed again.")
        profile = getattr(self, "active_scan_profile", None)
        index = self.scanners.GetSelection()
        if (
            profile is not None
            and 0 <= index < len(self.devices)
            and self.devices[index][1:] != (profile.device, profile.source)
        ):
            self.active_scan_profile = None
            self.say("Scanner profile no longer applies to this selection.")
        self.update()
