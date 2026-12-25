# KNOBE document provenance in QUILL and QUILL Lite

Design and compatibility record for issue #4155. A KNOBE is a single
`.knobe.md` file holding YAML frontmatter, a Markdown body and a sealed,
Base64-encoded record of where the document came from and how it may be used
(KNOBE Protocol v1, David Kyle, University of California, Davis).

## What is shared

One UI-independent package, `quill/core/knobe`, serves both editors:

- `inspect_bytes(data)` verifies a file's bytes and returns a `KnobeReport`.
  It never raises and never opens a file, follows a link or uses the network.
- `create_knobe(fields, body)` builds a new v1 file and verifies it before
  returning it.
- `derive_knobe(source, fields, body, ...)` builds a separate, linked
  adaptation of a verified source.
- `integrity_sentence(report)` and `provenance_text(report)` write every word
  either editor says or shows about a KNOBE, so the two cannot differ.

## What each editor does with it

Reading is in both editors and built once:

- **Open.** `read_knobe(path)` (`quill/core/knobe/reader.py`) is called by
  QUILL's `read_open_document` and by QUILL Lite's `open_prepare.prepare`. The
  document holds only the Markdown body and is read-only. When the body is
  ambiguous (several metadata blocks, or none) the whole file is shown, so a
  reader is never shown less than is there. The result is said once, with
  "Opened <name>".
- **Document Provenance.** One command, keyless in both editors, on the File
  menu (`power.document_provenance` in QUILL, `cmd_document_provenance` in
  QUILL Lite). `quill/ui/knobe_provenance.py` runs it and
  `quill/ui/knobe_provenance_dialog.py` is the one window: the record in a
  plain read-only box, and three buttons. Open Link in Browser opens the
  chosen source link, View Original File opens the stored file as a new
  untitled document, and Open Text as Editable Copy opens the body as a new
  untitled document with no record. The three are buttons in this window
  rather than three more menu commands, so the file's record is in front of
  the reader when one is chosen.
- **Save.** A `.knobe.md` is never written by the ordinary save path, in
  either editor: Save explains and opens Save As, a Save As name ending in
  `.knobe.md` is refused, and `write_document_as` refuses the name as a last
  line of defence.

Not built yet, and planned for QUILL only in the first release: Export as
KNOBE and Save as KNOBE Adaptation, the two commands that would call
`create_knobe` and `derive_knobe`. The functions and their tests are in
place; no command reaches them.

## Three results, never merged

- **Metadata** (`integrity`): `verified`, `failed` or `unreadable`. Compares
  the record with the seal stored inside it.
- **Document text** (`body`): `match`, `mismatch`, `no_seal` or `unchecked`,
  with a reason. Compares the Markdown body with the record's optional second
  seal.
- **File format** (`conformance`): `valid`, `warnings` or `invalid`, with the
  field-level issues.

A match means the file is consistent with its seal. Authorship, accuracy and
license remain the author's declarations, and the editors label them so.

What the reader hears, by result:

- Metadata and text match: "Metadata and document text verified."
- Metadata matches, no text seal: "Metadata verified. No document text seal."
- Metadata matches, text differs: "Metadata verified. Document text differs
  from its seal."
- Several metadata blocks: "Multiple metadata blocks. Checked block N of N.
  Metadata verified. Document text unchecked." The last block is evaluated and
  the body is not shown as authoritative; the original view is used.
- Metadata seal fails: "Metadata seal does not match. Document text
  unchecked." The record is shown marked UNVERIFIED.
- Seal matches but the record is malformed: "Metadata seal matches. File
  format is invalid." followed by the text result. Linked adaptation is
  unavailable.
- Unreadable or an unsupported version: "Metadata could not be read. Nothing
  was verified." or the version by name. The original stays readable.

## Upstream pin

- Repository: <https://github.com/KnobeOne/knobe-protocol>
- Commit: `61c36b2a4212622973e7da81de0ec7c70148a7e6` (2026-11-21)
- Reference used: `lens.py` (Apache-2.0). `quill/core/knobe/verify.py`,
  `canonical.py` and `conformance.py` are adapted from it; each file says what
  changed. The JavaScript engine and the MCP package are not packaged.
- Vectors: `tests/unit/core/fixtures/knobe/vectors` is upstream
  `test-vectors/` (CC0-1.0), byte for byte: 9 core, 17 adversarial and 7
  interpretation files. `tests/unit/core/test_knobe_vectors.py` asserts every
  published verdict.
- Python 3.14 with Unicode database 16.0.0 when the tests were written. On the
  day of the pin, QUILL's verifier and `lens.py` agreed on status, body
  result, conformance, computed hash, block count and issue count for all 123
  `.knobe.md` files in the upstream repository.
- Not yet done: a cross-runtime run against `knobe-core.js` under Node. No
  Node runtime is part of QUILL's test environment; the JavaScript engine's
  results reach the tests only through the published vector verdicts, which
  both upstream engines produced.

## Compatibility matrix

Each row is an upstream question, what QUILL does, and the test that holds it.

- **Unicode key ordering (upstream issue #53).** Keys sort by code point, as
  Python's `sort_keys` does, not by UTF-16 unit. Test:
  `test_keys_sort_by_code_point_not_utf16_unit`.
- **Unicode database differences (upstream issue #33).** NFC depends on the
  Unicode tables. When creating a file, QUILL refuses text containing a code
  point its Unicode version does not define, so a later version cannot change
  the seal. Reading is unchanged. Tests:
  `test_the_unicode_database_version_is_recorded`,
  `test_an_undefined_character_is_refused`.
- **CRLF at the payload markers (upstream issue #32).** The reference requires
  a bare line feed after each marker. QUILL reads a CRLF-marked file as the
  reference does: no metadata block, unreadable, original still viewable.
  QUILL always writes LF around the block. `.gitattributes` marks
  `*.knobe.md` as `-text` so Git never converts one. Test:
  `test_crlf_at_the_payload_markers_is_not_a_block`.
- **Proposed errata E13 and E14 (upstream PR #52).** Not adopted. The adopted
  rules are E1 to E12 and the pinned vectors. Test:
  `test_proposed_e13_e14_are_not_adopted` fails when the vector folder is
  re-pinned to a larger corpus, which is the moment to read new rulings.
- **Nested `payload_hash` (upstream issue #23).** Only the top-level field is
  left out of the hash. Vector: `adversarial/nested-payload-hash`.
- **`permits()` (upstream issues #42 and #44, PR #47).** Not used. License and
  use conditions are displayed as declarations; QUILL gives no automated
  permission verdict.

## Where QUILL differs from the upstream helpers on purpose

- `createKnobe` defaults the license to CC BY 4.0 and the privacy level to
  public. QUILL defaults neither: a missing license, privacy level, title,
  summary or contributor is an error the author must resolve.
- The body is sealed even when it is empty.
- The body is written exactly as given; normalization is used only to compute
  its hash.
- A body containing a line that is exactly a payload marker is refused, with
  the line number.
- An adaptation links only to a source whose metadata verified and whose
  format is not invalid. A source whose text is modified, unsealed or
  unchecked needs the author's explicit acknowledgement. Only the source's
  title, identifier and address cross into the parent entry; its license,
  privacy level and attribution are not copied.

## Limits

File 32 MB, decoded record 1 MB, nesting 64 levels, each diagnostic 300
characters. Values from a file are escaped before display (control
characters, bidirectional overrides, line separators), and only `http` and
`https` links are offered, for explicit opening.

## Outside the first release

Accounts, hosted registries, signing, MCP integration, automated capture of
AI provenance, PDF embedding and caption sealing.
