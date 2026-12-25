# KNOBE fixtures

Everything in this folder is copied, byte for byte, from the KNOBE Protocol
repository at <https://github.com/KnobeOne/knobe-protocol>, pinned at commit
`61c36b2a4212622973e7da81de0ec7c70148a7e6` (2026-11-21).

- `vectors/` is upstream `test-vectors/`: the nine conformance vectors, the
  seventeen adversarial files and the seven interpretation files, with their
  READMEs. License: CC0-1.0 (`vectors/LICENSE`).
- `knobe-demo.knobe.md` is the upstream sample file (`site/knobe-demo.knobe.md`),
  and the two `knobe-v1-*` files are an upstream source and its plain-language
  adaptation (`examples/`). License: CC BY 4.0, David Kyle and the KNOBE project.

KNOBE Protocol v1, Copyright (c) 2026 David Kyle, University of California,
Davis. Do not edit these files or let a tool change their line endings: each is
sealed, and a changed byte changes its verdict. To move the pin, copy the
folder again from the new commit and update the expected results in
`tests/unit/core/test_knobe_vectors.py` from the upstream READMEs.
