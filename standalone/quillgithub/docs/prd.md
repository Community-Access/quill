# Quill GitHub product requirements

**Status:** Implemented from shared QUILL GitHub Workbench code

Quill GitHub is a standalone app for GitHub work:

- GitHub account management
- GitHub Workbench
- Issues and pull requests
- Reviews and workflow runs
- Local text editor
- Command palette
- Accessible status bar
- Optional hosted AI

The standalone app reuses `quill/core/github`, `quill/ui/github_*`, and
`quill/ui/workbench_frame.py`. It does not duplicate provider or Workbench logic.
