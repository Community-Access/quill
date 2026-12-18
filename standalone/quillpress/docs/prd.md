# QuillPress product requirements

**Status:** Implemented from shared QUILL WordPress and form code

QuillPress is a standalone WordPress publishing and form-authoring app:

- WordPress connections and publishing
- WordPress Workbench
- Local rich-text and plain-text editing
- Forms
- Media and page actions
- Command palette
- Accessible status bar
- Optional hosted AI

Bug-fix requirements:

- Asynchronous Paste Image and Picture Maker uploads must complete against the
  document that initiated them. They must not insert or change featured-image
  metadata in a different active document.
- Bulk role undo must preserve the exact prior role set per successfully
  changed entry and must not overwrite a role changed after the original
  action.

The standalone app reuses `quill/core/wordpress`, `quill/ui/wordpress_*`,
`quill/core/forms` and `quill/ui/forms_*`.
