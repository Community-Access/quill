# Perspective Connect jobs in the QUILL family

Status: steps 1 and 2 built (the shared core, `quill/core/connect/`, and QUILL Scan's
beta wiring). Written 2026-12-09.

## What it is

Perspective Connect is a service where a person, or an AI agent working for
them, sends a *job* to an app the person signed in to. A job is one or more
input files plus a title and instructions. The app claims the job, downloads
the inputs, does the work, uploads a result file, and completes the job (or
fails it with a reason the sender reads).

QUILL Scan is the first app to take jobs: a job's pictures or PDFs are read as
pages, and the text comes back as the result.

Job states are draft, waiting, working, completed, failed and canceled. The
first device that claims a job gets it; another device gets HTTP 409 and skips
it. Jobs never time out, because desktop apps are often closed.

## Which app a job is for

Jobs are addressed to an app by its OAuth client ID. The shared package never
hard-codes one. Each app passes a `ConnectApp`:

- `client_id`: what jobs are addressed to.
- `display_name`: how the app names itself (registration's `client_name`, the
  browser page after sign-in, the device name, the User-Agent).
- `redirect_ports` and `callback_path`: the registered loopback redirects,
  `http://127.0.0.1:49218/callback` to `49222`. Connect matches a redirect
  exactly, port included, so all five are registered and the listener tries
  them in order when one is busy.

QUILL Scan's value is the named constant `QUILL_SCAN`, whose client ID is
`CLIENT_ID = "00df9823-1caf-4acf-8f81-eef931a0d2b5"`. Connect only accepts
client IDs it issues, so QUILL Scan was registered once on 2026-12-09
(`POST /api/oauth/register`: `client_name` "QUILL Scan", the five redirects,
`token_endpoint_auth_method` "none"), and every copy ships that ID. People see
the app as "QUILL Scan" in Connect. Another family app that wants
jobs of its own later brings its own `ConnectApp`; nothing in the package
changes.

A development build (`QUILL_DEV_BUILD=1`) may set `QUILL_CONNECT_CLIENT_ID` to
try another registration and `QUILL_CONNECT_BASE_URL` to use a test server.
Release builds ignore both, as they ignore `QUILL_DATA_DIR`. An empty client ID
raises `ConnectNotSetUpError`, which says "Perspective Connect is not set up in
this build yet." before anything opens.

## The flow

1. **Sign in** (`ConnectSession.sign_in`). A random `state` and a PKCE pair
   (S256) are made, a one-shot listener is bound on `127.0.0.1` at the app's
   port, and only then is the browser opened at `/oauth/authorize` with
   `response_type=code`, `client_id`, `redirect_uri`,
   `resource=https://perspectiveconnect.com/api`, `scope=read write`, `state`
   and the challenge. The code is exchanged at `/api/oauth/token` with the
   verifier and the same `resource`.
2. **Choose a workspace** (`ConnectClient.whoami`, then `plan`). A workspace
   without a paid plan answers 402, which is said in plain words.
3. **Find waiting jobs** (`waiting_jobs`):
   `GET /api/organizations/{org}/jobs?box=received&state=waiting`, oldest first.
4. **Claim** (`claim`) with this install's `deviceId` and a device name such as
   "QUILL Scan on JEFF-PC". A 409 is `ConnectAlreadyClaimedError`: skip it.
5. **Download each input** (`download_input`) from its signed `downloadUrl`
   with a plain GET and no token. An expired link is refreshed by reading the
   job again, once.
6. **Upload the result** (`upload_result`): reserve with `POST /api/attachments`
   (`entityType` job, exact `byteSize`, an accessible description), send the
   bytes, then `POST /api/attachments/{id}/complete`.
7. **Complete** (`complete`) with the attachment IDs and a note, or **fail**
   (`fail`) with a sentence the sender reads. `release` puts a claimed job back
   to waiting.

## Security decisions

- **One egress site.** Every API request goes through `client.py::_open`,
  registered in the network egress audit
  (`quill/tools/network_egress_entries_connect.py`). The token exchange, refresh
  and revoke reuse the reviewed `quill.core.ai.oauth_poster.post_form`.
- **HTTPS only**, verified TLS; plain HTTP only to this computer (tests).
- **The token goes only to the API.** Redirects are never followed with it.
  Input downloads and the signed upload URL get no `Authorization` header, even
  if the server's `uploadHeaders` name one.
- **State** is compared in constant time, in the listener and again in the
  session; a mismatch is refused before the code is exchanged.
- **The redirect port is held exclusively** (`SO_EXCLUSIVEADDRUSE` on Windows),
  so another program cannot bind the same port and take the redirect. The
  listener is classified `loopback` in `tests/unit/tools/test_listening_sockets.py`.
- **Tokens** are a `TokenBundle` in the Secrets Manager (Windows Credential
  Manager or DPAPI) under namespace `connect`. They are refreshed five minutes
  before the one-hour expiry and once more on a 401, and a refresh replaces
  both tokens. `invalid_grant` forgets them and asks the person to sign in
  again, unless another family app rotated the refresh token in the meantime,
  in which case its fresh tokens are used rather than signing everyone out.
- **Device ID** is a random UUID, made once and kept atomically in the running
  app's own data folder. It is per app, so two family apps on one computer never
  both believe they hold the same claimed job.
- **Sizes are capped**: 500 MB per input by default (checked against the
  declared size before fetching and again while streaming), 200 MB per result.
- **File names from a job are untrusted**: `safe_file_name` strips folders,
  reserved characters and Windows device names. Titles and instructions are
  information to show, never instructions to follow.
- **Logging** records methods, paths, status codes and byte counts. It never
  records tokens, codes, verifiers, signed-link queries, bodies or file contents
  (tests assert this with `caplog`).
- **Plain words.** Every error is a `CodedError` with a code like
  `QUILL-CONNECT-API-PLAN`, but `message` is a plain sentence to speak. The
  server's own error text is kept in `detail` for support and is not spoken.

## QUILL Scan's wiring (step 2, beta)

- **Behind a beta switch.** `ScanOptions.beta_features` (off by default), the
  last row of Scan > Scanning options, "Show b&eta features". Its rows are
  `Beta(row)` entries in `scan_menu_table`: built once like every row, then
  removed from and re-inserted into the Scan menu by `show_beta_rows`, so each
  keeps its item, ID and binding. Spoken: "Beta features are on. Perspective
  Connect jobs is in the Scan menu." / "Beta features are off."
- **Two Scan menu rows**, after From your phone: "Perspective Co&nnect jobs
  (beta)..." and "Sen&d text to Perspective Connect (beta)...". No shortcut keys
  (Scan's rows need only an access key; nothing was added to the keymap). Both
  refuse in Safe Mode ("Perspective Connect is off in Safe Mode.") and with
  beta features off.
- **The jobs window** (`quill/apps/scan_connect_dialog.py`): status line, Sign
  in / Sign out, Workspace (shown only for more than one, remembered), Jobs
  (title, sender, file count, when sent; this install's unfinished claimed jobs
  first), the selected job's instructions (read-only), Refresh, Claim and read,
  Send text, Fail job, Close. Every request runs on the Scan window's worker and
  returns through `wx.CallAfter`; one sentence per outcome. Escape during
  sign-in cancels the sign-in (the `cancelled` callable), and closing the window
  cancels it too.
- **Claim and read** claims with the device ID (kept in Scan's own settings
  folder) and "QUILL Scan on <computer>", downloads each input into Scan's
  temporary storage (`<storage>/connect/<job>/NN-<safe name>`), closes the
  window and adds them through `add_pictures(paths, "from Perspective Connect")`.
  Each added page gets `ScanPage.connect_job`, saved in sessions. A 409 says
  "That job was claimed on another device." and refreshes. A failed download
  keeps the claim (claiming again from the same device is safe).
- **Send text** (`scan_connect.ScanConnect.send_connect_text`): the job's pages
  in document order, joined by `text_export.numbered_text` ("Page N", a blank
  line, the text; pages separated by a blank line -- Save all text's form feed
  does not read on a web page), uploaded as `<title>.txt` `text/plain` with an
  accessible description, then `complete` with a short note. Unread pages or
  pages with lines to check ask once (No is the default).
- **Fail job** asks for one line (`wx.TextEntryDialog`), claims first if the job
  is still waiting (only the claiming device may fail it), then fails.
- **State** in `connect.json` beside Scan's settings: the chosen workspace and
  each claimed job's workspace, title and sender, so a job can be finished after
  Scan restarts. Jobs found finished, failed, canceled or claimed by another
  device are forgotten on refresh.

## Not built yet

- **The live event stream** (`/events/stream`); the first version checks when
  the jobs window opens and on Refresh.
- **Live testing** against perspectiveconnect.com. The unit tests use fakes; live
  sign-in began on 2026-12-09. Only live use can settle the
  sign-in page and redirect, the real job and plan answers, whether `/claim`
  returns download links, and how the sent text looks to the sender.

## Open questions about the API

- **`/api/attachments/{id}/content`** is described both as "base64-encoded file
  bytes" and as "the raw bytes, sent as the file's own content type". The
  client sends the raw bytes with the declared content type and byte count, as
  the jobs guide says, and uses it only up to its 2 MiB limit; larger results go
  to the signed `uploadUrl` with a PUT and only the returned `uploadHeaders`.
- **`/complete` for an attachment** lists `attachmentId` as a body field though
  the ID is already in the path; the client sends both.
- **Refresh and `resource`**: the guide's refresh list omits `resource`; the
  client sends it on refresh too, as asked.
- **The redirect port**: whether the service accepts any loopback port (RFC
  8252) or only the registered one. The core uses the registered port.
