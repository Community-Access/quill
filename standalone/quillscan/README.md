# QUILL Scan

QUILL Scan 1.0 turns paper on a scanner into a page image and editable text,
for Windows x64. Scanning and recognition run on your computer, and every
online command asks first. Perspective Connect jobs, a beta
feature behind **Scan > Scanning options > Show beta features**, receive pages
sent through Perspective Connect and send their text back; the shared client
is `quill/core/connect`. The user guide, keyboard reference, release notes
and changelog are in `docs/`.

## Run from source

From the repository root, with QUILL's wxPython dependencies installed, run
`python -m standalone.quillscan.launcher`. The workspace opens without a
scanner. Acquisition needs the pneuma-pagescan 0.1.0 wheel built by the
`quillscan-pagescan.yml` workflow.

## Build

`scripts/build_release.ps1` freezes the app, stages licence notices, and makes
the portable ZIP and the installer. Pass `-Sign` for an Authenticode-signed
release build. The `QUILL Scan package` workflow runs it on Windows, installs
the result, starts it twice and uninstalls it.

## Tests

The unit tests are in `tests/unit` (`test_scan_*.py`, `test_quillscan_*.py`
and `apps/test_scan_*.py`). The scripts in `tests/` here open real windows
and are run by the package workflow.
