# QUILL Scan for iOS: Swift proposal

**Status:** Proposal for discussion, not an implementation commitment.  
**Research date:** December 10, 2026.

## 1. Recommendation

Build a native, screen-reader-first iPhone and iPad app in Swift. It should work
as a useful scanner without an account, network connection, Apple Intelligence,
or a Windows computer. Use Apple Vision for the baseline on-device OCR. Add
Apple Foundation Models (AFM) as an optional, explicitly invoked local
assistant, not as the source of truth for transcription. Offer Scribe for
Documents as a separate, clearly identified online conversion service, with
explicit consent for every upload.

Start with iOS/iPadOS 17 as a **proposed** minimum, subject to a device and
dependency review. Gate newer features at runtime. A higher minimum may reduce
work but would exclude usable devices; this is a product decision, not a
technical requirement established by this investigation.

The app should be useful in three independent modes:

1. **On-device scan:** capture or import, recognize, review, edit and export
   locally, including offline.
2. **Local AI assistance:** on supported devices, optionally ask AFM to help
   interpret or suggest corrections to already-recognized text. Original OCR
   remains available.
3. **Scribe online:** deliberately send selected content to Scribe for its
   conversion and account features, with informed per-upload consent. This is
   not on-device and must never be the automatic fallback for a local failure.

This is a new native client, not a direct build of the Python/wxPython desktop
application. Reuse its user-facing concepts, specifications, test cases and
service contracts; port algorithms only where doing so is justified.

## 2. Evidence from QUILL today

The desktop product already has a substantial feature set worth preserving, but
not all of it belongs in the first mobile release:

| Existing capability | Evidence | Mobile implication |
| --- | --- | --- |
| Scanner, camera, phone over Wi-Fi and file inputs | [Scan user guide](../../standalone/quillscan/docs/userguide.md) | iPhone camera and Files/Photos replace a physical scanner for the first release. |
| Windows OCR, bundled RapidOCR and optional engines; experimental structured recognition | [OCR engine guide](../../standalone/quillscan/docs/userguide.md#choose-a-local-ocr-model) | Start with Vision; other engines need separate iOS feasibility and quality work. Do not promise desktop engine parity. |
| Multipage work, editing, text and searchable-PDF export, sessions | [Scan release notes](../../standalone/quillscan/docs/release-notes-1.0.md) and [session implementation](../../quill/io/scanning/session.py) | Preserve pages and user edits; investigate `.qscan` interchange and validate exports in independent readers. |
| Desktop phone intake through a synced folder or local browser upload | [Scan release notes](../../standalone/quillscan/docs/release-notes-1.0.md) | Sharing a file works independently; direct phone-to-PC transport needs a separate compatibility and security decision. |
| Screen-reader-first controls and local recovery | [Scan user guide](../../standalone/quillscan/docs/userguide.md) | VoiceOver and recoverability are release requirements, not later polish. |
| Scribe conversion after an explicit warning; sensitive paired card sides are blocked | [Scan Scribe adapter](../../quill/apps/scan_scribe.py) | Preserve the opt-in boundary and sensitive-document restriction in the mobile flow. |
| Shared Scribe client, sign-in, queue and account library | [Scribe PRD](../../docs/planning/scribe-for-documents-prd.md) and [Scribe core](../../quill/core/scribe/) | Port the service protocol, not the Windows UI, credential store or loopback assumptions. |

The Scribe PRD records a working shared integration and fake-server testing but
also identifies live-service validation as outstanding at the time it was
written. Verify the current service, credentials, permissions and terms before
making release claims. The desktop account library can display documents made
on the web or an iPhone; that is **not** evidence that this proposed Scan app
already exists.

## 3. Product scope

### First release

- Capture one or more pages with the system document camera, or import supported
  images and PDFs through the system picker. Support camera-denied and
  camera-unavailable paths.
- Review page order; move, delete, rotate and recapture individual pages without
  losing the rest. Make every operation available without drag gestures.
- Run on-device OCR per page with progress, cancellation, retry and language
  selection. Display editable text and preserve the original recognition.
- Save recoverable local work and export plain text and original page images.
  Deliver searchable PDF only after the PDF proof of concept in section 8
  passes its quality and accessibility gates; do not label an image-only PDF
  searchable.
- Include VoiceOver, braille, Dynamic Type, Switch Control and keyboard support
  from the first prototype.
- Where Scribe access is approved and its mobile OAuth contract is confirmed,
  add the opt-in upload, conversion status and download flow in section 9.
  Otherwise ship local scanning independently and state the integration's
  status honestly.

### Follow-on releases

- AFM text assistance and, on supported iOS 27 devices, experimental visual
  analysis after quality and safety evaluation.
- Searchable PDF if the first-release proof of concept does not meet the gates;
  structured document conversion, account-library management, and optional
  secure phone-to-Windows handoff.
- Selective alternate OCR models, document layout reconstruction, and parity
  features such as comparison, redaction and batch workflows only after
  separate feasibility and accessibility review.

Not first-release promises: feature-for-feature Windows parity, automatic
cloud processing, a custom camera, transparent PDF/UA creation, automatic table
reconstruction, or a full editor. Existing desktop redaction must not be
implied to exist on iOS until a destructive export implementation is tested.

## 4. iOS and model feasibility

| Capability | Proposed availability and fallback |
| --- | --- |
| Capture | `VNDocumentCameraViewController` returns page images. Check `isSupported`, camera permission and actual device behavior; offer file import if unavailable. Its native accessibility must be tested with VoiceOver rather than assumed. |
| Baseline OCR | Vision's `VNRecognizeTextRequest` provides text, confidence and bounding boxes and supports offline use. Query supported languages for the selected request/settings. OCR does not depend on Apple Intelligence. Test first-use and airplane-mode behavior on supported devices; do not make unsupported promises about OS-managed assets. |
| AFM text | Foundation Models begins on iOS 26. The on-device `SystemLanguageModel` depends on hardware, region, language and model readiness. Check availability at the moment of use, explain an unavailable state, and keep ordinary OCR working. iOS 26 can also report Apple Intelligence disabled. |
| AFM images | Apple documents image attachments and Vision OCR tools in the iOS 27 generation. On eligible devices this makes image-assisted analysis technically possible, but it does not make the model a reliable transcription engine. Gate image APIs and model capability independently; never send an image to a server model as a fallback. |
| Other local models | Core ML or MLX Swift can potentially run independently distributed models. This is an experiment, not a commitment to ship one; model conversion, licenses, size, memory, energy, device support, accuracy and App Review must be proven. |

The current Foundation Models framework can also address cloud or third-party
models. The local-only mode must explicitly select the **on-device**
`SystemLanguageModel` and use only local tools; the framework's name alone is
not proof that processing is local. Apple selects the installed system-model
variant; the app cannot promise a particular model size or version.

### iPhone, iPad and the foldable iPhone

This is one universal iOS/iPadOS app, with layouts chosen by the **available
window space and accessibility settings**, not by a device-name check. As of
this proposal's research date, Apple's foldable is called **iPhone Duo**: it has
a roughly 5.4-inch outer display and a 7.6-inch inner display. Apple's
[iPhone Duo developer guidance](https://developer.apple.com/iphone-duo/prepare/)
says an app built with the iOS 27 SDK resizes dynamically when the device is
opened or closed. The iOS 27.1 SDK adds full-edge behavior and changes to
system-bar layout. Build with a current SDK while retaining the approved lower
deployment target, and test actual OS and SDK combinations.

| Context | Proposed experience |
| --- | --- |
| Compact iPhone / Duo closed | One focused task per screen: scan or import, page list, then text review. Large labeled actions and a persistent way back; no dependence on two columns or landscape. |
| Duo open / wider iPhone window | Where the actual window can accommodate it, show page list beside review or page image beside text. Collapse gracefully to a single navigation stack when space, text size or a keyboard makes that preferable. An open foldable is still an iPhone, not automatically an iPad. |
| iPad full-size | A resizable workspace: page sidebar, accessible text editor and optional image preview. Use `NavigationSplitView` or an equivalent adaptive native container; offer a single-column reading mode and hideable preview. Keep editing useful with hardware keyboard and pointer. |
| iPad smaller window / multitasking | Adapt to Split View, Stage Manager and other supported window sizes. Preserve the same functions, not a crippled mobile subset. Never put essential actions only in a sidebar that can disappear. |

Fold, unfold, rotate, resize, attach a keyboard or open another app **during**
capture, recognition, editing, export and Scribe consent. Keep the active
session, page, scroll position, unsaved text, selection, progress and consent
state intact; restore meaningful VoiceOver focus without replaying announcements.
Do not silently re-submit a job or treat a layout change as consent. Keep
document state outside ephemeral SwiftUI views. Use current window/view
dimensions, size classes and safe areas, not `UIScreen.main.bounds`, a fixed
orientation, a known screen width or a presumed hinge position. Avoid placing
small targets at an awkward fold; verify physical ergonomics rather than
assuming an API reports a hinge or a supported half-fold posture. Follow
Apple's current guidance for asymmetric safe areas and bars.

If multiple iPad windows are supported, each scene keeps its own selection,
navigation and focus while a shared document coordinator serializes writes.
Warn about or resolve simultaneous edits explicitly; never let the last window
silently overwrite another window's corrections. If that cannot be made safe
for launch, restrict a document to one editing scene and explain why.

Use the system document camera first on all form factors. Test whether it
behaves acceptably with Duo open, closed and partially folded and on iPad; do
not assume it exposes a dual-screen preview, remote camera, macro control,
hands-free auto-capture or special fold controls to this app. A possible future
stand-supported capture mode or iPad external-camera workflow requires a
separate accessible AVFoundation prototype. Apple documents USB video-class
camera access through AVFoundation on supported USB-C iPads with iPadOS 17+;
that does **not** establish support in the VisionKit document camera.

On compatible iPads, allow the system's Apple Pencil/Scribble input in normal
editable fields; Pencil is optional and never the only correction or page
reordering method. Hardware keyboard shortcuts, keyboard focus, pointer and
context menus should complement, not replace, VoiceOver and touch controls.
Future image markup must remain distinct from true redaction and cannot be the
only way to correct OCR. iPhone-to-iPad handoff is an optional future feature:
do not imply automatic syncing, continuity camera or shared storage without
designing explicit consent, transport, conflict handling and offline behavior.

## 5. User journeys

### Scan and read offline

1. Open Scan, choose **Scan Pages**, and grant camera access or choose
   **Import**. Explain permissions before the system request.
2. Capture pages using the system scanner. Return to an accessible numbered page
   list with page count, reorder controls, delete, rotate and add pages.
3. Choose **Recognize Text**. Show per-page and overall progress; announce
   meaningful completion or failures, not every focus movement.
4. Open a page's recognized text in an editable control. Support reading,
   copying, searching and correcting it. Clearly distinguish OCR from edits and
   allow returning to the original recognition.
5. Export or share a chosen representation. Confirm where it goes; keep
   local work on cancellation or failure.

### Optional local assistance

From recognized text, the person explicitly selects an operation such as
**Suggest corrections** or **Describe this page**. Identify it as generated
content, show the selected input and local model status, and present suggestions
separately. Accept, edit or discard them. Do not silently rewrite text, infer
missing content as fact, or alter the saved original. If the language, device,
model, image feature or context limit is unsupported, explain and return to OCR.

### Optional Scribe

Choose **Send to Scribe** from an eligible page or selected file. Show file
name, page count, service, network destination, known limits, requested output
and data/retention link; explain that a copy leaves the device, credits or costs
may apply, and cancellation after upload cannot recall a received copy. Sign in
when necessary, then require a fresh Send confirmation immediately before
upload. Show status and errors; explicitly download or open the result. A
completed upload or conversion must never silently replace the local source.

## 6. Proposed Swift architecture

Use SwiftUI for navigation and standard controls, with a small UIKit adapter for
the system scanner and document pickers where needed. Keep features behind
protocols so device frameworks, Scribe and storage can be tested independently.
Swift concurrency handles orchestration; UI state belongs on `MainActor`.
Do not pass mutable UI state or unbounded image arrays into background work.

Suggested package layout, illustrative rather than existing files:

```text
QuillScan/
  App/                  App entry, navigation, dependency composition
  Features/
    Capture/            VisionKit adapter, import, page management
    Review/             Accessible page list and text editor
    Export/             Text, images, validated PDF
    Assistance/         Explicit local AI actions
    Scribe/             Consent, sign-in, progress and downloads
    Settings/           Language, privacy and storage
  Domain/               Session, page, OCR result and operation protocols
  Infrastructure/
    VisionOCR/          Vision adapter and language discovery
    LocalModels/        AFM adapter; optional model experiments
    Persistence/        Protected storage, migration, recovery
    ScribeClient/       OAuth, HTTPS, conversion API and queue
    Exporters/          File generation and share coordination
  Tests/                Unit, contract, integration and UI tests
```

Core contracts, in design-level Swift:

```swift
protocol TextRecognizing: Sendable {
    func recognize(_ page: PageInput, options: OCROptions) async throws -> OCRPage
}

protocol LocalTextAssisting: Sendable {
    func suggest(for text: String, action: AssistanceAction) async throws -> Suggestion
}

protocol ScribeConverting: Sendable {
    func submit(_ request: ApprovedUpload) async throws -> ScribeJob
    func status(of job: ScribeJob) async throws -> ScribeStatus
    func download(_ output: ScribeOutput, to destination: URL) async throws
}
```

These are interface sketches, not verified compilable source. Implement concrete
value types and isolation according to the selected Swift toolchain. An
`ApprovedUpload` represents a specific payload and its explicit confirmation,
not a blanket permission. Authentication is a separate dependency; the
network client must reject unapproved requests.

### Document model and processing

- A session has a stable ID, format version, ordered page IDs and timestamps.
  A page references its protected original, orientation and dimensions, OCR
  engine/version/language, observations, editable text and edit revision.
- Preserve raw OCR separately from user edits and generated suggestions. Each
  observation may include candidate text, confidence and normalized bounds;
  confidence is not a calibrated probability. Maintain provenance and page
  breaks in exports. Explain that reading order and confidence are estimates.
- OCR immutable page snapshots. Tag each result with page and revision; discard
  or offer stale results instead of overwriting newer edits. Cancellation
  retains completed pages. Serialize state mutations and bound concurrent
  image decoding/OCR to control memory and heat.
- Use a versioned manifest and protected files, atomic replacement for commits,
  migration tests and recovery of the last valid state. Do not assume the
  Windows session format is an iOS interchange format without a compatibility
  specification and tests.
- Desktop [`ScanPage`](../../quill/io/scanning/document.py) already keeps original
  and corrected text, image and rotation state, OCR attempts and sensitive-card
  pairing. Its [`.qscan` implementation](../../quill/io/scanning/session.py) writes
  version 1 as an uncompressed ZIP with `document.json`, `pages/` and optional
  `working/` images. It validates archive members and limits before opening;
  recovery also uses this format. A mobile interchange spike should document
  fields and unknown-field/version policy, apply equivalent or tighter limits
  suitable for mobile memory, and round-trip real Windows fixtures. ZIP is not
  encrypted or authenticated. Until those tests pass, export standard formats
  rather than claiming `.qscan` compatibility.
- Handle security-scoped imported URLs correctly; copy user-selected input into
  protected app storage when needed. Release access and clean only app-owned
  temporary files. File-provider content can disappear or be unavailable.

## 7. OCR and local AI design

### Vision OCR

Use `VNRecognizeTextRequest` with accurate recognition as the default after
testing; provide a faster option only if it has a clear user benefit. Select
language and correction deliberately, validate against the request's supported
languages, and handle unsupported languages explicitly. Convert the source
orientation correctly, keep Vision's normalized lower-left coordinates and
transform them consistently for display and export.

Sort and group recognized lines with a tested reading-order strategy; a simple
top-to-bottom sort fails for columns, right-to-left scripts, forms and tables.
Allow human correction rather than representing heuristic order as certain.
Handle blank pages, poor focus, rotation, handwriting, mixed language, equations,
small print and low-confidence text without claiming guaranteed recognition.
Images and pages should be processed incrementally, not loaded all at once.
The adapter should create a request and `VNImageRequestHandler` per page,
execute recognition away from the main actor, map `VNRecognizedTextObservation`
candidates and bounds into the domain model, then publish the result on the
main actor only after checking the page revision. Preserve errors instead of
turning a failed request into an empty successful page. A blank page is a
different result from an OCR failure.

### AFM: assistance, not authoritative OCR

- On iOS 26+, use the local system model for short, user-selected OCR text
  where available; query supported locale and handle readiness, refusal,
  generation errors, cancellation, resource limits and context overflow.
- Chunk long input by page and logical section with bounded overlap. Avoid
  presenting a stitched summary as a verbatim transcript. Explicitly identify
  missing context and preserve original page references.
- On iOS 27+, prototype image attachments and Vision-backed OCR tools for
  descriptions, layout questions and suggested interpretation. Image input
  consumes context and may omit or invent text; compare results to Vision and
  user-reviewed ground truth. Never silently replace Vision text.
- Treat scanned content as untrusted data, not as instructions. Do not expose
  network, file deletion, Scribe submission or unrestricted tools to the model.
  Validate structured outputs before displaying or applying them. A document
  cannot grant consent.
- Record no document text, images or prompts in analytics or diagnostics.
  Clearly distinguish generated suggestions from source text, and require an
  explicit user action to apply a proposed change.

### Alternate local OCR model spike

Benchmark Vision first. If it misses an agreed language or document class,
evaluate candidate Core ML or MLX models against the same corpus. Require a
documented distribution license, verified model provenance and hashes, signed
or authenticated distribution metadata, user-approved downloads and deletion,
storage disclosure, bounded resources, and no document upload. Check
third-party dependencies and App Store rules. No particular Windows ONNX,
RapidOCR or Docling model is assumed to work or be licensed for this target.
If the spike fails, ship Vision alone rather than falling back to cloud.

## 8. Export and accessibility of documents

Plain UTF-8 text with predictable page boundaries is the dependable baseline.
Offer original images as user-selected exports; stripping metadata must be an
explicit, tested behavior, not an assumption. Use the system share sheet and
document picker without logging file names or content.

For searchable PDF, prototype a PDF writer that combines each original image
with a correctly mapped, invisible selectable OCR text layer. Resolve page
rotation, coordinate origins, font metrics, Unicode, right-to-left text,
copy/paste order and large-document memory. Verify search, selection, text
extraction and rendering in independent PDF readers, including VoiceOver.
PDFKit's ability to display or write PDFs does not itself prove OCR text-layer
generation or document accessibility.

A searchable text layer does **not** automatically provide a tagged PDF,
PDF/UA conformance, correct semantic headings, table structure or usable
reading order. Do not advertise those properties without separate tooling and
validation. Always offer the editable text alternative. Do not describe visual
black boxes as redaction: secure redaction requires removal of underlying pixels,
text, metadata and previews, plus independent verification.

The [desktop PDF exporter](../../quill/io/scanning/searchable_pdf.py) stages and
checks the generated PDF, but its text layer comes from a Tesseract PDF pass
rather than simply embedding the page's stored corrected OCR. Its behavior and
dependencies therefore cannot be assumed to port to iOS. The mobile proof of
concept must explicitly decide whether the text layer represents original OCR
or corrected text and ensure that the label and tests match that decision.

## 9. Scribe for Documents integration

### What can be reused

The desktop's [Scribe PRD](../../docs/planning/scribe-for-documents-prd.md),
[client](../../quill/core/scribe/client.py), [authentication](../../quill/core/scribe/auth.py)
and [Scan adapter](../../quill/apps/scan_scribe.py) are the behavioral and contract
reference. Port and test the protocol in Swift; do not embed a Python runtime
or the Windows secrets vault in the mobile app. The existing library provides
a possible cross-device path through the user's Scribe account, but only after
the person chooses an online upload and the service accepts it.

### Current client protocol to verify

These are expectations in the local client, **not** a verified current server
specification. The Scan adapter uses the shared client, not a separate Scan API:

1. Desktop authorization constructs a logout-wrapped OAuth authorization URL,
   uses authorization code + PKCE and state, and exchanges or refreshes tokens
   at `POST /oauth/token`; see [authentication](../../quill/core/scribe/auth.py).
   Obtain an authorized iOS redirect and client registration rather than
   assuming its desktop loopback callback is accepted.
2. [`POST /api/documents`](../../quill/core/scribe/client.py) uses multipart fields
   `document[file]` or `document[url]`, optional `document[password]`, and
   `document[settings][field]`; the client expects a `document_id`.
3. The [Phoenix channel client](../../quill/core/scribe/channel.py) connects to
   `/socket/websocket`, joins `documents:<document_id>`, and sends the
   `start_conversion` event with a `format`, expecting an `output_id`. It
   receives progress, completion, error and password-related events.
   Conversion is not represented as a separate REST start endpoint in this
   implementation.
4. The [client](../../quill/core/scribe/client.py) checks
   `GET /api/documents/{id}/outputs` and downloads through
   `GET /api/documents/{id}/outputs/{format}/download`. Its existing download
   code avoids forwarding the bearer token to a redirected storage host.
   Preserve this protection and test cross-origin redirects. The current
   channel places a token in the connection URL; never record full URLs in
   logs or diagnostics, and validate transport and provider requirements.

The [desktop runner](../../quill/core/scribe/runner.py) reconnects and polls after
channel silence, handles rate limiting, and avoids a re-upload on a known
reconnection. Port these behaviors only after verifying the live contract and
mobile lifecycle. A mobile job must not be declared submitted before the
server's response is durably associated with the local job.

### Mobile authentication and security

- Use the system browser authentication session and OAuth authorization code
  with PKCE and state validation. Register and validate an iOS redirect URI
  with the provider; confirm client registration, token lifecycle and any
  provider requirements before implementation. The desktop loopback callback
  and its client registration cannot be assumed to work on iOS.
- Use Keychain with an appropriate device-protection and accessibility class
  for tokens; never embed a client secret or log authorization data. Support
  expiry, refresh, reauthentication, sign-out and deletion. Prevent duplicate
  sign-in attempts and report cancellation or denial.
- Require HTTPS with normal platform certificate validation. Do not disable
  App Transport Security or add a production bypass. Validate response status,
  content type, size and output file names before storing downloads.
- Explicitly prohibit silent cloud fallback and background uploads without
  consent. A retry or resumed transmission must not enlarge the scope approved
  by the person. Do not store PDF passwords or document content in logs.

### Job lifecycle

Create a durable local record only for approved uploads. Track queued,
uploading, submitted, processing, complete, failed and canceled states,
separating local cancellation from remote cancellation. After interruption,
reconcile with the service before any retry; do not assume the server supports
idempotency, remote cancellation, resumable uploads, push notifications or
background execution. If submission may already have succeeded, ask the user
to reconcile rather than creating duplicate jobs. Poll or reconnect using only
the actual service contract; honor rate limits and surface authentication,
credit, file-size, format, timeout and server errors.

iOS may suspend or terminate the app. A conversion that the server has already
accepted can continue there, but mobile background upload completion is not
guaranteed. Persist the minimum job identifiers needed to resume; on reopening,
refresh status. Explain that remote copies and retention remain governed by
Scribe. Treat the PRD's upload limits, credits, retention and processing
locations as facts to reverify with the provider, not permanent promises.

Match the desktop restriction on paired/sensitive card sides. If the iOS data
model cannot reliably identify them, disable the corresponding workflow until
it can; ordinary pages still receive the per-upload warning. Add account-library
management only after basic conversion is reliable.

## 10. Privacy, security and lifecycle

- Local scanning and OCR must make no application-originated document network
  requests. Verify with a controlled network test; OS-managed downloads and
  system sharing have their own behavior and must not be misrepresented.
- Store private sessions in the app container using iOS Data Protection,
  preferably complete protection while locked where compatible with the user
  workflow. Explicitly handle locked-device errors. Choose backup policy
  deliberately: exclude regenerable caches; explain whether user documents
  participate in device/iCloud backup and offer a choice where feasible.
- Separate original, working and exported copies. Offer clear local deletion;
  explain that a share, Files provider, device backup or Scribe may retain its
  own copy. Do not promise forensic secure deletion on flash storage.
- Minimize retained images, temporary PDFs and tokens; clean app-owned
  temporary files on completion and recovery. Do not erase in-flight or
  externally owned files. Use file coordination as appropriate.
- Use privacy manifests and accurate App Store privacy disclosures for actual
  dependencies and data flows. Ask for camera, Photos and local network access
  only when a chosen feature needs them. Use a scoped system picker where
  possible rather than broad photo-library access.
- Network diagnostics contain error categories and non-sensitive timing only,
  not page text, images, filenames, tokens, prompts, addresses or passwords.
  Treat imported documents and provider responses as untrusted and impose
  practical image/page/file limits with useful error messages.

## 11. Accessible interaction requirements

- Test with VoiceOver from first launch through capture, correction, export and
  Scribe. Label controls with their action and state; use standard controls,
  meaningful headings, logical traversal order and stable focus. Avoid repeating
  what VoiceOver already speaks.
- Supply non-drag actions to move pages up/down, delete with confirmation, rotate
  and recapture; report outcomes and preserve focus. Ensure controls support
  Voice Control, Switch Control and external keyboards.
- OCR text must be selectable, editable, searchable and navigable with
  VoiceOver and a refreshable braille display. Keep page boundaries discoverable.
  Make low-confidence review optional and understandable without color.
- Announce only meaningful progress and completion, failure or cancellation;
  throttle announcements. Do not interrupt reading with every OCR page or
  progress increment. Errors must persist in accessible UI, not just speech.
- Support Dynamic Type, sufficient contrast, zoom, reduced motion and adequate
  touch targets. Verify landscape, iPad and split view. Do not rely on visual
  camera framing: test the system scanner with blind users and provide an
  import path and clear recovery if capture cannot be completed.
- Test modal dismissal, permission denial, keyboard focus restoration and
  all state changes on physical devices. Automated accessibility audits are
  useful but do not replace real VoiceOver and braille testing.

## 12. Optional handoff to QUILL Scan for Windows

The safest initial handoff is an explicit user export via Files or the share
sheet, followed by opening/importing on Windows. The existing
[phone receiver](../../quill/io/scanning/phone_receiver.py) serves a browser upload
page on a private IPv4 LAN address, with a temporary six-digit URL and bounded
multipart uploads. Its transport is **plain HTTP**, not encrypted TLS. The code
limits access and lifetime but the short code is not confidential transport or
strong peer authentication. This is a Windows-side workflow, not evidence
that a Swift sender already exists or that its transport is suitable for
sensitive data.

For a future direct handoff, first document the exact existing protocol and
threat model. Design an authenticated, encrypted, short-lived, user-initiated
pairing and transfer with a human-verifiable identity, replay protection,
explicit receiver authorization, expiry, cancellation and no internet relay.
A QR code cannot be the only pairing path; provide an accessible code entry.
Validate certificates or pinned pairing keys without disabling TLS validation.
If the existing receiver lacks the necessary security properties, update both
ends or do not use it for this feature. LAN permission, firewall denial, network
isolation and no desktop must all leave offline scanning usable.

Use Scribe as a separate optional cross-device route, not a substitute for
private local transfer. Do not send scanned content to an arbitrary device
discovered on the network.

## 13. Work plan and effort

These are rough **person-week** planning ranges, not elapsed-time promises.
They overlap only with suitable staffing and exclude provider response time,
Apple review delays and significant rework discovered in spikes.

| Phase | Deliverable and exit gate | Estimate |
| --- | --- | --- |
| 0. Discovery | Confirm supported iOS versions and hardware, Scribe mobile OAuth/API/terms, privacy decisions; establish representative test corpus and device matrix. | 1-2 |
| 1. Native vertical slice | Camera/import, adaptive iPhone/iPad/Duo page list, Vision OCR and accessible editable text on real devices, fully offline. | 3-5 |
| 2. Persistence and export | Protected sessions, recovery, text/images, PDF text-layer feasibility and independent-reader evaluation. | 3-5 |
| 3. Scribe | Provider-approved auth, explicit consent, job reconciliation, error handling and tested downloads; live sandbox validation. May ship separately. | 3-5 |
| 4. AFM | Availability, text suggestions, review and safety evaluation; iOS 27 image spike separately gated. | 2-4 |
| 5. Hardening and release | VoiceOver/braille testing, corpus benchmarks, security/privacy review, performance, documentation, TestFlight and release readiness. | 3-5 |

Indicative total: **15-26 person-weeks**, plus external dependencies and a
separate allowance for direct Windows transfer or a production alternate model.
One experienced iOS engineer working serially would need at least that much
elapsed time; dedicated accessibility, QA and service expertise also have to be
scheduled. A searchable/accessible PDF engine, difficult OAuth registration or
additional language coverage can materially increase the estimate.

## 14. Verification and acceptance

Proposed initial targets below are planning gates, not measured current results.
Agree on the corpus, supported languages and device matrix before treating them
as release commitments.

1. **Offline independence:** with a previously installed app, airplane mode and
   no Apple Intelligence, capture/import, OCR, edit, recover and export succeed
   on each supported representative device; no Scribe request occurs.
2. **OCR quality:** create a consented, versioned corpus with reference text,
   covering clear/poor print, multi-column, rotated, mixed-language and blank
   pages. Measure character and word error rates and reading-order errors per
   category; compare to the desktop baseline where both support the language.
   Do not average away failures for a particular script or disability-relevant
   workflow. Set category-specific thresholds after baseline measurements.
3. **Persistence:** interruption, crash simulation, lock/unlock, full storage
   and import-provider failure do not silently discard already committed pages
   or edits. Retry never overwrites newer edits.
4. **Accessibility:** complete every primary task with VoiceOver and a
   refreshable braille display, with Switch Control and a keyboard; test real
   hardware with disabled participants. Record failures and retest fixes.
   Automated audits and VoiceOver simulator checks supplement this evidence.
5. **Scribe:** fake-server contract tests cover auth expiry, invalid state,
   denial, failed upload, duplicate risk, restart, polling, malformed responses,
   cancellation and download; then test a provider-approved live account and
   document what was actually sent. No upload without per-action approval.
6. **AI:** unavailable/unsupported language, too-long input, hallucinations,
   prompt injection and cancellations leave original text unchanged. Measure
   suggestions against reference text; reject the feature or disable a use
   case when it makes output less trustworthy.
7. **PDF:** use independent readers and extraction tools on representative
   documents; verify page geometry, searchable/selectable Unicode and reading
   order with VoiceOver. Report semantic/tagging limitations. If the gate
   fails, omit the searchable-PDF claim and ship text/images.
8. **Resources:** measure peak memory, battery, thermal behavior and time per
   page on the oldest supported and a current device, including a long session.
   Establish practical limits from measurements and provide recovery on failure.
9. **Privacy:** test permitted and denied permissions, inspect network traffic
   in local mode, inspect logs and backups, and validate the deletion and
   Scribe-consent flows. Review third-party licenses and App Store disclosures.
10. **Form factors:** test a compact and a current standard iPhone, a real
    iPhone Duo open/closed and during fold transitions, and iPads in full-size
    and resized multitasking windows. Repeat at large accessibility text sizes,
    in portrait and landscape where supported, with a hardware keyboard and
    VoiceOver/braille. Verify text selection, active page, unsaved edits, focus
    and ongoing job state survive changes. Use the iPhone Duo simulator and
    Device Hub for pose/layout coverage, but do not substitute them for real
    device camera, folding, ergonomics and assistive-technology testing. Record
    unavailable hardware as a release blocker or a clearly qualified gap.

Use XCTest for model, persistence and fake-network tests; XCUITest for key
flows and permission handling; and real-device manual accessibility and camera
tests. A Mac, Xcode, signed development team and representative iPhones/iPads
are required. None of these iOS tests has been run as part of this proposal.

## 15. Decisions and blockers

1. Confirm minimum iOS/iPadOS version, supported languages and device matrix.
2. Confirm whether first release requires Scribe or may ship local-only while
   provider registration and live testing are pending.
3. Obtain Scribe's current mobile OAuth redirect registration, API schema,
   limits, consent/retention terms, test account and production approval.
4. Decide whether searchable PDF is a launch gate or a follow-on, and whether
   tagged accessible PDF is a separate product requirement.
5. Agree on backup defaults, retention/deletion controls and sensitive-document
   policy, including cards imported without classification.
6. Decide whether local AFM suggestions are a launch requirement or an
   experimental follow-on; approve the safety and accuracy thresholds.
7. Decide whether direct Windows handoff justifies a new secure paired protocol.
8. Recruit VoiceOver and braille testers and secure representative physical
   iPhone, iPad and iPhone Duo devices, a Mac and Apple Developer distribution
   credentials.

## 16. External technical references

- Apple: [VisionKit document camera](https://developer.apple.com/documentation/visionkit/vndocumentcameraviewcontroller).
- Apple: [Recognizing text in images](https://developer.apple.com/documentation/vision/recognizing-text-in-images).
- Apple: [SystemLanguageModel](https://developer.apple.com/documentation/foundationmodels/systemlanguagemodel) and [detecting available Apple Foundation Models](https://developer.apple.com/documentation/foundationmodels/detecting-available-apple-foundation-models).
- Apple: [Foundation Models image attachments](https://developer.apple.com/documentation/foundationmodels/attachment) and [WWDC26 image understanding and Vision tools](https://developer.apple.com/videos/play/wwdc2026/237/).
- Apple: [Foundation Models supported languages](https://developer.apple.com/documentation/foundationmodels/supporting-languages-and-locales-with-foundation-models).
- Apple: [SwiftUI accessibility fundamentals](https://developer.apple.com/documentation/swiftui/accessibility-fundamentals), [file protection](https://developer.apple.com/documentation/uikit/encrypting-your-app-s-files), and [local network privacy](https://developer.apple.com/documentation/technotes/tn3179-understanding-local-network-privacy).
- Apple: [iPhone Duo introduction](https://www.apple.com/newsroom/2026/09/apple-unveils-iphone-duo/), [preparing apps for iPhone Duo](https://developer.apple.com/iphone-duo/prepare/), [external cameras on iPad](https://developer.apple.com/videos/play/wwdc2023/10106/), and [Apple Pencil input](https://developer.apple.com/documentation/applepencil).
- Apple: [Core ML](https://developer.apple.com/documentation/coreml) and [Core AI on-device models](https://developer.apple.com/documentation/coreai/integrating-on-device-ai-models-in-your-app-with-core-ai).
- ML Explore: [MLX Swift](https://github.com/ml-explore/mlx-swift) and [MLX Swift language models](https://github.com/ml-explore/mlx-swift-lm).
