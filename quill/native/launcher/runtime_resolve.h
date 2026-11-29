/*
 * QuillVille runtime resolver -- public surface.
 *
 * Included by launcher.c. The QlRuntime struct is filled in by
 * ql_resolve_runtime(); the caller passes the result to set_quill_env()
 * and to the spawn routine.
 */
#ifndef QL_RUNTIME_RESOLVE_H
#define QL_RUNTIME_RESOLVE_H

#include <stddef.h>

#define QL_PATH_MAX 4096

#define QL_SLOT_MAX 32

typedef struct QlRuntime {
    char python[QL_PATH_MAX];      /* absolute path to python.exe (or POSIX bin/python3) */
    char install_root[QL_PATH_MAX]; /* directory to set as QUILL_APP_ROOT */
    char data_dir[QL_PATH_MAX];    /* directory the child should treat as portable root */
    /* The release-channel runtime slot named by [runtime] slot= in the
     * quill-app-version.ini beside the launcher ("3.14-beta"), or "" when the
     * ini has none -- then the Stable folder "3.14" is used, as before.
     * Filled in even when resolution fails, so the caller can choose where a
     * missing runtime is repaired from. */
    char slot[QL_SLOT_MAX];
    /* 1 when the launcher sits beside a data folder (a portable copy) but no
     * interpreter beside it could be found. Resolution then FAILS rather than
     * borrowing the shared runtime: that is the host's runtime, and the copy's
     * data would go to the host's profile instead of its own data folder, the
     * silent leak a portable copy exists to avoid. The caller says the copy is
     * incomplete and does not try to repair it from the network. */
    int portable_incomplete;
} QlRuntime;

#ifdef _WIN32
#include <wchar.h>
/* Every path in this launcher is UTF-8 in a char buffer and goes to Windows
 * through the wide API. The ANSI ones (the "A" suffix, fopen, getenv) read the
 * bytes in the ANSI code page and replace any character outside it with "?", so
 * a copy under a user name with an accent, or a folder in another script, was
 * "not found" or, worse, found somewhere else. Both return 0 on success. */
int ql_utf8_to_wide(const char *s, wchar_t *out, size_t out_count);
int ql_wide_to_utf8(const wchar_t *w, char *out, size_t out_size);
/* An environment variable as UTF-8; -1 and "" when it is unset. */
int ql_getenv_utf8(const wchar_t *name, char *out, size_t out_size);
#endif

/* Return the absolute path of the running executable (UTF-8) in `out` (size `out_size`).
 * Returns 0 on success, -1 on failure. */
int ql_get_self_path(char *out, size_t out_size);

/* Resolve a runtime given the launcher's own path. On success, fills in
 * out->python with an absolute path to a runnable Python interpreter and
 * out->install_root / out->data_dir. On failure, out->python[0] is set to 0
 * and the function returns -1. */
int ql_resolve_runtime(const char *self_path, QlRuntime *out);

/* Read and validate [runtime] slot= from <self_dir>/quill-app-version.ini.
 * Returns 0 and fills `out` with e.g. "3.14-beta"; -1 when absent or invalid
 * (out is then ""). Valid: <digits>.<digits>, optionally -beta or -dev. */
int ql_runtime_slot(const char *self_dir, char *out, size_t out_size);

/* Where a missing runtime in `slot` is downloaded from. Swaps `base_url`'s (the
 * compiled-in URL) /runtime-.../ segment for /runtime-<slot>/ -- runtime-3.14,
 * runtime-3.14-beta -- and returns -1 for a Dev slot: Dev runtimes do not
 * repair themselves ("Reinstall the Dev build"). Returns 0 on success. */
int ql_runtime_url_for_slot(const char *base_url, const char *slot, char *out, size_t out_size);

#endif /* QL_RUNTIME_RESOLVE_H */
