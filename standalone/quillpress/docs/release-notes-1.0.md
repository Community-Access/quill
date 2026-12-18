# QuillPress 1.0

**Status:** Initial standalone implementation

QuillPress exposes the shared WordPress publishing, form, editor and Workbench
code as a standalone Windows app.

## Bug fixes

- Picture uploads now stay with the document that started the upload. If you
  move to another document while an upload finishes, QuillPress does not insert
  the picture or change the featured image in that other document.
- Bulk Change Role Undo restores every original role for each changed person,
  including multiple roles and empty role sets, and leaves later role changes
  untouched.
