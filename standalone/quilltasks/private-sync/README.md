# QUILL Tasks private sync backend

This local engineering slice puts a real PostgreSQL service behind the existing Flask/Jinja, wxPython and SQLite workflow. The original prototype lives in the parent directory. This backend is reviewed as a separate change stacked on its branch. Use fictional tasks on loopback. The verification suite provisions its own keys, fictional identities, server, SQL roles, two databases and test data. No live identity provider is needed.

## Reproduce the integration test

Use a non-root account, Python 3.12, PostgreSQL 16 server binaries, and Chromium. The disposable database test starts PostgreSQL on a Unix socket in a private temporary directory and disables TCP. It expects a Unix test host. From this directory:

```sh
python -m venv .venv
. .venv/bin/activate
npm ci --ignore-scripts
python -m pip install -r requirements.txt playwright
python -m playwright install chromium
export PG_BIN="$(pg_config --bindir)"
python verify.py
```

If system PostgreSQL is unavailable, the Linux verification run used the pgserver 0.1.4 development package's bundled PostgreSQL 16.2 binaries. Set PG_BIN to its pginstall/bin directory. This is a reproducibility fixture, not a recommendation to deploy that PostgreSQL patch level.

To also operate the actual wx Sync button, run the same test in an interactive graphical session with WX_PYTHON set to the path of a Python interpreter with wxPython, requests, PyNaCl and cryptography. The suite starts the real native frame in that subprocess and checks that Inbox focus returns after keyboard activation.

## Service entry points

- db.migrate(owner_dsn) runs numbered transactional migrations under a PostgreSQL advisory lock. Keep the migration owner separate from the restricted runtime login. After creating a NOSUPERUSER NOBYPASSRLS runtime login named quill_runtime, apply roles.sql as owner. Use a dedicated database/schema with controlled search path and grants. The API refuses a superuser, bypass-RLS role, table owner or missing RLS on its four tenant tables.
- To start the loopback service, configure QUILL_DB_DSN for the runtime login, QUILL_VERIFY_PEM as the path to a trusted Ed25519 public key, QUILL_ISSUER and QUILL_AUDIENCE. Run python run.py. There is no default identity, shared signing secret or token-minting route. The test signer exists only inside verify.py. The app checks token signature, algorithm, issuer, audience, subject, issue and expiry times via PyJWT. Production identity provisioning and token renewal remain separate work.
- For a controlled local run with an already-issued valid access token, run python provision.py LOCAL_DB NEW_DEVICE_PROFILE NEW_OFFLINE_KIT. It prompts for the token, writes new local files exclusively, then registers an initial device. Secure the offline kit separately. Run python native.py LOCAL_DB DEVICE_PROFILE and supply a valid account token when prompted. Existing local tasks stay in SQLite and the Sync action uses the new backend. Profiles, keys and kits are development files. POSIX mode 0600 is not a substitute for Windows ACLs or OS-backed key storage.
- The browser shell at http://127.0.0.1:5059/ accepts a temporary workspace code, authenticated account token and an approved device credential. The suite exercises this through real Chromium. For interactive enrollment, install the locked browser libraries with npm ci --ignore-scripts in this directory. Open Replace a device in the browser or run python native.py --replace. Follow the [replacement guide](../docs/guide/tasks-guide-03-replace-a-device.md). The browser keeps unlocked material in tab memory. Desktop setup creates a separate development profile. Existing profiles remain available.

## Data and trust boundaries

Each request obtains its signature-verified subject and sets a transaction-local database identity. Each vault action checks durable membership. RLS independently filters membership, devices, vaults and ciphertext rows. The activated device credential must also match its subject, vault and unrevoked record. Public routes serve only the shell and static code. Personal workspaces have one owner in this slice. Administrative database access is explicitly outside the RLS boundary.

On bootstrap the desktop wraps its AES workspace key for the first device and for a separate recovery public key using libsodium SealedBox via PyNaCl. A new device starts pending; an approved device verifies its full public key through an independent channel before wrapping the workspace key for it. Account reauthentication alone cannot unwrap data. Recovery requires a fresh valid account token, a high-entropy recovery credential, and the separate kit private key. The server stores the recovery credential digest and sealed key only. Wrong or absent material leaves the existing vault intact. Approval and revocation share the sync transaction lock. Revocation stops future API fetches and commits; a revoked device retains any earlier plaintext/key copies. The kit remains reusable. Rotation after compromise, rekeying retained objects and kit replacement remain unbuilt.

SQLite appends complete encrypted task versions and marks them pending atomically. PostgreSQL allocates a sequence while holding the vault row lock through commit. The unique (vault, event ID) pair returns the original receipt for an identical retry. Altered bytes with that ID receive 409. Reads use sequence-keyset pagination. The desktop verifies sequence continuity and authenticated ciphertext, then commits the page with its cursor in one SQLite transaction. Divergent edits remain separate deterministic heads on both clients. The server sees IDs, membership, device records, sizes, order and access timing. The browser trusts the script delivered by Flask.

## Verified and pending

Fresh and populated v1 through v3 migrations, repeated migration, direct RLS filtering, ordinary cross-account requests, expired access tokens, pending/approved/revoked device behavior, wrong fingerprint, replacement device recovery, wrong/absent kit components, eight concurrent events sent twice, altered replay, gap-free two-row pages, interrupted local apply and retry, actual browser edit conflict and seeded plaintext/key absence in inspected PostgreSQL data columns are covered by verify.py. These are functional checks, not a security audit or a forensic examination of every log/backup.

Release blockers include a chosen managed account provider and accessible login/recovery UX, device-bound production credentials, browser-native key custody, reviewed revocation and key rotation, encrypted Windows local storage, database backup/restore and retention, TLS/deployment controls, rate limits and abuse handling, audit/logging review, performance/load tests and independent threat review. Windows x64, Windows ARM64 and JAWS/NVDA/Narrator have not been run. The server authenticates device access with a bearer credential; possession of an approved credential and a valid account token grants that device's authorized API actions. Keep the local proof isolated from real accounts and data.
