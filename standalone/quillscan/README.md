# QUILL Scan

QUILL Scan 1.0 turns paper on a flatbed scanner into a page image and editable
text, for Windows x64. The user guide, keyboard reference, release notes and
changelog are in `docs/`.

## Run from source

From the repository root, with QUILL's wxPython dependencies installed, run
`python -m standalone.quillscan.launcher`. The workspace opens without a
scanner. Acquisition needs the pneuma-pagescan 0.1.0 wheel built by the
`quillscan-pagescan.yml` workflow.

## Build

`scripts/build_release.ps1` freezes the app, stages licence notices, and makes
the portable ZIP and the installer. The `QUILL Scan package` workflow runs it
on Windows, exercises the build, installs it, starts it twice, uninstalls it,
and uploads the unsigned installer and portable ZIP as workflow artifacts for
hands-on testing. Those artifacts are not a release.

## Verification

The unit tests are in `tests/unit` (`test_scan_*.py`, `test_quillscan_*.py`
and `apps/test_scan_*.py`). The scripts in `tests/` here open real windows
and are run by the package workflow. Checks with physical scanners, screen
readers and real online services are recorded in issue #3990.
