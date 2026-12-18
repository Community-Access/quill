# QUILL Tasks local prototype

This slice follows one fictional task from offline keyboard capture in a native wxPython window to encrypted sync and editing in a browser. Flask's app factory handles two routes and serves one Jinja page. Its synchronous request model is sufficient for the prototype relay. Task titles and completion states are decrypted by the desktop and browser.

## Start here

Read the [user guide](docs/userguide.md) for a keyboard walkthrough, the [development release notes](docs/release-notes-development.md) for current features and limits, or the [announcement draft](docs/announcement.md) for a short introduction. The [product requirements](docs/prd.md) define the release gates.

## Run on Windows

From this directory, use Python with a matching wxPython wheel. The commands below are for PowerShell and keep dependencies in a virtual environment.

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe desktop.py
```

1. Start with the server stopped. In Quick Add, enter “Fictional library book” and press Enter. Focus remains in Quick Add. Select the task, activate Complete or reopen, then Undo last edit. Focus returns to the selected task after each action. Ctrl+N returns to Quick Add.
2. Close and reopen the desktop app from the same working directory. The task and its outbox survive. In a second terminal in the same directory, run `.\.venv\Scripts\python.exe server.py`. Choose Sync in the desktop app.
3. Open `http://127.0.0.1:5058/` on the same computer. Use Development enrollment in the desktop app to copy the temporary workspace ID and key into the browser. Press Unlock. Use fictional tasks only.
4. Leave the page open. Rename the task on desktop and sync. Without refreshing the page, edit its older title on the web and press Save title. The two versions now appear with conflict labels. Sync the desktop again to see both versions. This slice retains divergent versions for inspection. It has no conflict-resolution dialog.
5. Close the processes when finished. The default disposable state lives under `.demo` in the working directory. Use a new directory or separate QUILL_CLIENT_DB and QUILL_RELAY_DB paths for a fresh demo.

## Repeat the automated loop

Install the requirements, then install Playwright and Chromium in the same environment. Stop any process using loopback port 5058 before starting. Run the following commands from the prototype directory in an interactive desktop session.

```powershell
.\.venv\Scripts\python.exe -m pip install playwright
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe smoke_loop.py --native-python .\.venv\Scripts\python.exe
```

On Linux, use a graphical display and the Python executable containing wx for the native argument. The test prefers a system chromium executable when available. Omitting the native argument runs the persistence and real-browser path only. Tests use a temporary directory and start and stop their own Flask process.

## What the tests establish

Verified in the Linux x86-64 workspace on 3 December 2026: wxGTK 4.2.3 running against an X display received simulated keyboard input, retained capture focus, and selected the task after complete and undo. Flask 3.1.3 ran through its localhost entry point. Headless Chromium loaded the Jinja page, unlocked via Web Crypto, found controls by accessible role/name, activated buttons by keyboard and restored edit focus after save. The offline database reopened, duplicate sends produced one relay event, and a reused ID with changed bytes returned HTTP 409. Desktop and browser retained both concurrent titles. The relay database did not contain the fixture titles or raw key.

Windows x64 installation and focus have not been tested. Windows ARM64 packaging and runtime have not been tested. JAWS, NVDA and Narrator speech and focus have each **not been tested**. For each hardware/reader pairing, repeat the five manual steps and record control name, role, selection, actual speech, restored focus, architecture and reader version. Linux keyboard results do not establish Windows accessibility.

## Protocol and boundaries

- client.py owns SQLite persistence and a durable outbox. An edit inserts a new full task version and pending flag in one transaction. Undo writes a compensating edit. The desktop undo target lasts for the current window session.
- Python cryptography AESGCM and browser Web Crypto use AES-256-GCM, random 96-bit nonces and authenticated workspace/event context. The encrypted payload contains task ID, parent versions, title and completion state. The relay retains ciphertext history with opaque workspace/event IDs, ordering, sizes and request timing. Clients display all versions with no successor, sorted by ID. Replaying identical bytes is idempotent. Diverging edits create two visible heads.
- server.py exposes GET and POST /api/v1/vaults/{workspace}/events and uses a disposable SQLite relay database. POST accepts id and blob only. The server has no API for keys. GET returns the entire small workspace history. This prototype has no paging, pruning, production identity, PostgreSQL backend, access-control system, signed update, key rotation or reviewed multi-device enrollment.
- The desktop stores the development key beside the encrypted events in the local SQLite profile. Anyone who can read that file can decrypt it. Enrollment is a manually copied development secret; avoid real data and shared clipboard history. The local relay and its browser code must be trusted, and other local processes can access the relay. Browser enrollment and unknown-outcome retries live in page memory. Keep the page open until Save is acknowledged. Production durability and recovery remain open.
- Desktop sync is manual, with a blocking loopback request and a three-second per-request timeout. The browser edits existing titles. Future work includes accessible conflict reconciliation and background sync. This slice intentionally limits its operating assumptions to a single developer on loopback.
