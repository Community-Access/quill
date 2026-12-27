# Local recap audio publication

In a live same-owner agent window, choose **Save this recap as local WAV**.
Review the redacted text and choose a new WAV filename. The installed local
voice renders the reviewed text privately beside that destination. No AI,
network service or playback device is used by this export. Review personal
prose yourself: recognized secret redaction is not a general privacy filter.

The worker does not publish the final file. Only the original native owner,
with the same registered model, session, reader dispatch, voice binding,
settings, announcement service and presentation epoch, can publish the
validated WAV on its UI lane. Entering or exiting Presenting or any model
event permanently invalidates that review, even if the model state later
returns to its earlier value. Replacing the owner, reader, model or settings,
closing the window, abandoning the picker or losing the callback also refuses
or cancels the export. Select the command again for a fresh review.

A canceled staged file is discarded, with a cleanup retry for a temporarily
locked private stage. An already started local synthesis may finish before
its private output can be removed; this is not a guarantee of instant
physical deletion or hardware audio queue drainage. The exclusive publication
cannot overwrite an existing file, including one created during synthesis.
No raw filename, log or stale recap text is announced at completion.

Regression cases use synthetic local WAV data and actual owner/model/service
events, not installed voices or provider calls. Run native menu and window
destruction coverage on Windows, and confirm that ordinary text recap and
explicit local export remain available outside Presenting. Global Presenting
is not enabled or claimed by this change.
