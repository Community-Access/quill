/*
 * QuillVille runtime resolver.
 *
 * Given the path of the launcher executable (self_path), populates a QlRuntime
 * struct with the absolute path of a runnable Python interpreter and the
 * install-root directory (used to set QUILL_APP_ROOT in the child process).
 *
 * Resolution order:
 *   1. Private embedded runtime beside the launcher: <dir>/python.exe
 *      (Windows onedir) or <dir>/_internal/python.exe (PyInstaller), or
 *      <dir>/pythonw.exe (legacy fallback during the transition from the old
 *      stamped-launcher design; removed in a later release).
 *   2. Shared QuillVille runtime at $LOCALAPPDATA/QuillVille/Runtime/<major>/
 *      (Windows) or $XDG_DATA_HOME/quillville/Runtime/<major>/ (POSIX).
 *      Validated by the presence of quillville-runtime.json with a parseable
 *      "python" key matching the current CPython major.minor.
 *
 *      RELEASE CHANNEL SLOTS (2026-10). When the quill-app-version.ini beside
 *      the launcher says [runtime] slot=3.14-beta (or 3.14-dev), the folder is
 *      Runtime/<slot>/ instead, and there is NO fallback to the Stable folder:
 *      a Beta app silently running Stable's copy of the code is exactly the
 *      mix-up slots exist to prevent. A missing slot= keeps the old behaviour.
 *      Python mirror: quill/core/updater/runtime_slots.py, and
 *      tests/unit/native/test_runtime_resolver.py.
 *
 * WHY PRIVATE FIRST (2026-09-15). This order was the other way round --
 * "prefer the shared runtime once it is installed" -- and that made every
 * portable bundle stop being portable on any machine where some other
 * QuillVille app had installed the shared runtime. A launcher that ships an
 * interpreter beside it IS a self-contained install (the portable zips and
 * the main QUILL distribution); a launcher shipped ALONE (the thin installers
 * did this until they were retired on 2026-10-11) still reaches branch 2, so
 * nothing about the shared-runtime story changes. Two bugs came out of the
 * old order:
 *
 *   * QUILL Lite's portable zip died at launch with "No module named
 *     quill.apps.lite" -- it was running a shared runtime frozen in August,
 *     before QUILL Lite existed, while its own interpreter with the whole app
 *     in it sat unused in the same folder. The shared runtime is validated by
 *     CPython major.minor only, so a runtime that predates an app matches
 *     forever.
 *   * data_dir (and therefore QUILL_PORTABLE, set by launcher.c) is only
 *     populated on the private branch, so a portable copy that borrowed the
 *     shared runtime silently wrote its data to the machine profile instead
 *     of its own data\ folder.
 *
 * The function never crashes. If nothing resolves, runtime.python[0] is set to
 * 0 and the caller (launcher.c) shows a clean error dialog.
 *
 * -- Reuse note: the marker file format -------------------------------------
 * The quillville-runtime.json contract is owned by the Python side:
 *     quill/core/runtime_marker.py    (write_marker, read_marker,
 *                                      installed_version, needs_install)
 * The Python side is the source of truth -- it writes the marker, the C
 * side reads it. If you change the JSON shape (e.g. add a "build_date"
 * field), update both: the writer in runtime_marker.py and the
 * read_python_version_from_marker() parser below. A unit test in
 * tests/unit/native/test_runtime_resolver.py exercises the Python mirror
 * of this algorithm; keep them aligned.
 *
 * The hand-rolled JSON parser below is intentionally minimal -- the marker
 * is always a small {"python": "X.Y.Z", "build": "YYYY-MM-DD"} object
 * produced by runtime_marker.write_marker(). A real JSON parser would
 * add a dependency for no gain; the parser only looks for the "python"
 * string value.
 */

#include "runtime_resolve.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#  ifndef WIN32_LEAN_AND_MEAN
#    define WIN32_LEAN_AND_MEAN
#  endif
#  include <windows.h>
#  include <shlwapi.h>
#  pragma comment(lib, "shlwapi.lib")
#  define PATH_SEP_CHAR '\\'
#  define PATH_SEP_STR "\\"
#  define EXE_EXT ".exe"
#else
#  include <sys/stat.h>
#  include <libgen.h>
#  include <limits.h>
#  include <unistd.h>
#  define PATH_SEP_CHAR '/'
#  define PATH_SEP_STR "/"
#  define EXE_EXT ""
#endif

/* ------------------------------------------------------------------ */
/* Path helpers                                                        */
/* ------------------------------------------------------------------ */

static void path_join(char *out, size_t out_size, const char *a, const char *b) {
    size_t la = strlen(a);
    if (la == 0) {
        snprintf(out, out_size, "%s", b);
        return;
    }
    char sep = a[la - 1];
    if (sep == '/' || sep == '\\') {
        snprintf(out, out_size, "%s%s", a, b);
    } else {
        snprintf(out, out_size, "%s%c%s", a, PATH_SEP_CHAR, b);
    }
}

#ifdef _WIN32
int ql_utf8_to_wide(const char *s, wchar_t *out, size_t out_count) {
    if (!s || !out || out_count == 0) return -1;
    out[0] = 0;
    int n = MultiByteToWideChar(CP_UTF8, 0, s, -1, out, (int)out_count);
    if (n <= 0) {
        out[0] = 0;
        return -1;
    }
    return 0;
}

int ql_wide_to_utf8(const wchar_t *w, char *out, size_t out_size) {
    if (!w || !out || out_size == 0) return -1;
    out[0] = 0;
    int n = WideCharToMultiByte(CP_UTF8, 0, w, -1, out, (int)out_size, NULL, NULL);
    if (n <= 0) {
        out[0] = 0;
        return -1;
    }
    return 0;
}

int ql_getenv_utf8(const wchar_t *name, char *out, size_t out_size) {
    wchar_t value[QL_PATH_MAX];
    if (!out || out_size == 0) return -1;
    out[0] = 0;
    DWORD n = GetEnvironmentVariableW(name, value, QL_PATH_MAX);
    if (n == 0 || n >= QL_PATH_MAX) return -1;
    return ql_wide_to_utf8(value, out, out_size);
}

static DWORD attributes_of(const char *p) {
    wchar_t w[QL_PATH_MAX];
    if (ql_utf8_to_wide(p, w, QL_PATH_MAX) != 0) return INVALID_FILE_ATTRIBUTES;
    return GetFileAttributesW(w);
}

static FILE *open_for_read(const char *p) {
    wchar_t w[QL_PATH_MAX];
    if (ql_utf8_to_wide(p, w, QL_PATH_MAX) != 0) return NULL;
    return _wfopen(w, L"rb");
}
#else
static FILE *open_for_read(const char *p) {
    return fopen(p, "rb");
}
#endif

static int path_exists(const char *p) {
#ifdef _WIN32
    DWORD attr = attributes_of(p);
    return attr != INVALID_FILE_ATTRIBUTES;
#else
    struct stat st;
    return stat(p, &st) == 0;
#endif
}

static int path_is_dir(const char *p) {
#ifdef _WIN32
    DWORD attr = attributes_of(p);
    return attr != INVALID_FILE_ATTRIBUTES && (attr & FILE_ATTRIBUTE_DIRECTORY);
#else
    struct stat st;
    return stat(p, &st) == 0 && S_ISDIR(st.st_mode);
#endif
}

static int path_is_dir_in(const char *dir, const char *name) {
    char joined[QL_PATH_MAX];
    path_join(joined, sizeof(joined), dir, name);
    return path_is_dir(joined);
}

static int path_is_file(const char *p) {
#ifdef _WIN32
    DWORD attr = attributes_of(p);
    return attr != INVALID_FILE_ATTRIBUTES && !(attr & FILE_ATTRIBUTE_DIRECTORY);
#else
    struct stat st;
    return stat(p, &st) == 0 && S_ISREG(st.st_mode);
#endif
}

/* ------------------------------------------------------------------ */
/* Self path: returns the absolute path of the running executable.   */
/* ------------------------------------------------------------------ */

int ql_get_self_path(char *out, size_t out_size) {
#ifdef _WIN32
    wchar_t wide[QL_PATH_MAX];
    DWORD n = GetModuleFileNameW(NULL, wide, QL_PATH_MAX);
    if (n == 0 || n >= QL_PATH_MAX) return -1;
    return ql_wide_to_utf8(wide, out, out_size);
#else
    ssize_t n = readlink("/proc/self/exe", out, out_size - 1);
    if (n < 0) return -1;
    out[n] = '\0';
    return 0;
#endif
}

static int dirname_of(const char *path, char *out, size_t out_size) {
#ifdef _WIN32
    /* Use a temporary buffer so we can mutate in place. */
    if (strlen(path) >= out_size) return -1;
    strncpy(out, path, out_size - 1);
    out[out_size - 1] = '\0';
    /* By hand rather than PathRemoveFileSpecA, which reads the bytes in the
     * ANSI code page. A path separator is never a trail byte in UTF-8. */
    char *cut = strrchr(out, '\\');
    char *slash = strrchr(out, '/');
    if (!cut || (slash && slash > cut)) cut = slash;
    if (!cut) return -1;
    if (cut == out + 2 && out[1] == ':') cut++; /* keep a drive root */
    *cut = '\0';
    return 0;
#else
    if (strlen(path) >= out_size) return -1;
    strncpy(out, path, out_size - 1);
    out[out_size - 1] = '\0';
    char *d = dirname(out);
    if (!d) return -1;
    /* dirname may return a pointer into out, or a static string. */
    if (d != out) {
        size_t dl = strlen(d);
        memmove(out, d, dl + 1);
    }
    return 0;
#endif
}

/* Case-insensitive prefix compare, portable (no _strnicmp on POSIX). */
static int ql_strnicmp(const char *a, const char *b, size_t n) {
    for (size_t i = 0; i < n; ++i) {
        char ca = a[i], cb = b[i];
        if (ca >= 'A' && ca <= 'Z') ca = (char)(ca - 'A' + 'a');
        if (cb >= 'A' && cb <= 'Z') cb = (char)(cb - 'A' + 'a');
        if (ca != cb) return ca < cb ? -1 : 1;
        if (ca == '\0') return 0;
    }
    return 0;
}

/* ------------------------------------------------------------------ */
/* Shared runtime probe                                                */
/* ------------------------------------------------------------------ */

/* Tiny JSON reader: finds the value of "python" in a small JSON object.
 * Avoids a JSON dependency. The marker is always produced by
 * quill.core.runtime_marker.write_marker; format is stable. */
static int read_python_version_from_marker(
    const char *path,
    char *out, size_t out_size
) {
    FILE *f = open_for_read(path);
    if (!f) return -1;
    char buf[512];
    size_t n = fread(buf, 1, sizeof(buf) - 1, f);
    fclose(f);
    if (n == 0) return -1;
    buf[n] = '\0';
    const char *key = "\"python\"";
    const char *p = strstr(buf, key);
    if (!p) return -1;
    p += strlen(key);
    while (*p == ' ' || *p == '\t' || *p == '\n' || *p == '\r') p++;
    if (*p != ':') return -1;
    p++;
    while (*p == ' ' || *p == '\t' || *p == '\n' || *p == '\r') p++;
    if (*p != '"') return -1;
    p++;
    size_t i = 0;
    while (*p && *p != '"' && i < out_size - 1) {
        out[i++] = *p++;
    }
    out[i] = '\0';
    return (i > 0) ? 0 : -1;
}

/* The CPython major.minor this launcher runs, and the Stable runtime folder's
 * name. Moves in lockstep with EMBEDDED_PYTHON_VERSION in
 * scripts/build_windows_distribution.py, PYTHON_MAJOR in
 * quill/core/updater/runtime_slots.py and every installer's RuntimeVersion
 * (3.13 until 2026-10-11). A runtime whose marker names another minor is
 * refused, so a launcher and runtime from different majors never meet. */
#define QL_PYTHON_MAJOR "3.14"

static void launcher_python_baseline(char *out, size_t out_size) {
    snprintf(out, out_size, "%s", QL_PYTHON_MAJOR);
}

static int python_version_compatible(const char *marker_python) {
    char baseline[16];
    launcher_python_baseline(baseline, sizeof(baseline));
    /* Compare "X.Y" prefix. */
    size_t bl = strlen(baseline);
    if (strncmp(marker_python, baseline, bl) != 0) return 0;
    char next = marker_python[bl];
    return next == '\0' || next == '.';
}

/* A slot name is "<digits>.<digits>" with an optional "-beta" or "-dev".
 * Anything else in the ini is ignored rather than turned into a path. */
static int slot_is_valid(const char *slot) {
    const char *p = slot;
    int digits = 0;
    while (*p >= '0' && *p <= '9') { p++; digits++; }
    if (!digits || *p != '.') return 0;
    p++;
    digits = 0;
    while (*p >= '0' && *p <= '9') { p++; digits++; }
    if (!digits) return 0;
    if (*p == '\0') return 1;
    return strcmp(p, "-beta") == 0 || strcmp(p, "-dev") == 0;
}

int ql_runtime_slot(const char *self_dir, char *out, size_t out_size) {
    if (!out || out_size == 0) return -1;
    out[0] = '\0';
    if (!self_dir || !*self_dir) return -1;
    char ini[QL_PATH_MAX];
    path_join(ini, sizeof(ini), self_dir, "quill-app-version.ini");
    FILE *f = open_for_read(ini);
    if (!f) return -1;
    char line[256];
    int in_runtime = 0;
    int found = -1;
    while (fgets(line, sizeof(line), f)) {
        char *s = line;
        /* Inno writes the ini as UTF-8 or ANSI; skip a UTF-8 BOM. */
        if ((unsigned char)s[0] == 0xEF && (unsigned char)s[1] == 0xBB && (unsigned char)s[2] == 0xBF) s += 3;
        while (*s == ' ' || *s == '\t') s++;
        size_t n = strlen(s);
        while (n && (s[n - 1] == '\n' || s[n - 1] == '\r' || s[n - 1] == ' ' || s[n - 1] == '\t')) s[--n] = '\0';
        if (s[0] == '[') {
            in_runtime = (ql_strnicmp(s, "[runtime]", 9) == 0);
            continue;
        }
        if (in_runtime && ql_strnicmp(s, "slot=", 5) == 0) {
            const char *value = s + 5;
            if (strlen(value) < out_size && slot_is_valid(value)) {
                snprintf(out, out_size, "%s", value);
                found = 0;
            }
            break;
        }
    }
    fclose(f);
    return found;
}

int ql_runtime_url_for_slot(const char *base_url, const char *slot, char *out, size_t out_size) {
    if (!out || out_size == 0) return -1;
    out[0] = '\0';
    const char *dash = slot ? strrchr(slot, '-') : NULL;
    if (dash && strcmp(dash, "-dev") == 0) return -1;
    if (!base_url) base_url = "";
    /* Each runtime is published under a tag named for its slot (runtime-3.14,
     * runtime-3.14-beta), so swap the compiled URL's /runtime-.../ segment for
     * this slot's. Never runtime-latest: that tag holds 3.13 for the launchers
     * built before 2026-10-12, and a runtime from another Python installs into
     * a slot this launcher never looks in. */
    const char *seg = strstr(base_url, "/runtime-");
    const char *end = seg ? strchr(seg + 1, '/') : NULL;
    if (seg && end && slot && slot[0]) {
        snprintf(out, out_size, "%.*s/runtime-%s%s", (int)(seg - base_url), base_url, slot, end);
        return 0;
    }
    snprintf(out, out_size, "%s", base_url);
    return 0;
}

static int try_shared_runtime(const char *slot, char *out_python, size_t out_size, char *out_root, size_t out_root_size) {
    char base[QL_PATH_MAX];

#ifdef _WIN32
    char local[QL_PATH_MAX];
    if (ql_getenv_utf8(L"LOCALAPPDATA", local, sizeof(local)) != 0 || !*local) return -1;
    snprintf(base, sizeof(base),
        "%s\\QuillVille\\Runtime", local);
#else
    const char *xdg = getenv("XDG_DATA_HOME");
    if (!xdg || !*xdg) {
        const char *home = getenv("HOME");
        if (!home || !*home) return -1;
        snprintf(base, sizeof(base), "%s/.local/share/quillville/Runtime", home);
    } else {
        snprintf(base, sizeof(base), "%s/quillville/Runtime", xdg);
    }
#endif

    if (!path_exists(base)) return -1;

    /* Walk subdirectories: runtime/3.13/, runtime/3.14/, etc.
     * A build supports one minor (QL_PYTHON_MAJOR), so the directory is fixed.
     * A future runtime major can be added by reading the marker JSON's
     * "python" key. */
    char runtime_dir[QL_PATH_MAX];
    if (slot && *slot) {
        /* A release-channel slot: Runtime/3.14-beta, never Stable's folder. */
        path_join(runtime_dir, sizeof(runtime_dir), base, slot);
    } else {
        path_join(runtime_dir, sizeof(runtime_dir), base, QL_PYTHON_MAJOR);
    }
    if (!path_exists(runtime_dir)) return -1;

    char marker[QL_PATH_MAX];
    path_join(marker, sizeof(marker), runtime_dir, "quillville-runtime.json");
    if (!path_is_file(marker)) return -1;

    char marker_python[32];
    if (read_python_version_from_marker(marker, marker_python, sizeof(marker_python)) != 0) {
        return -1;
    }
    if (!python_version_compatible(marker_python)) {
        return -1;
    }

    /* The shared runtime is a PyInstaller onedir. The boot loader exe
     * (QuillVilleRuntime.exe) is the onedir root's only executable, and
     * IS the entry point the per-app C launchers spawn. The onedir does
     * not have a real python.exe at this location -- PyInstaller's
     * COLLECT places the bootloader at the onedir root and unpacks the
     * python interpreter at runtime from the bundled archive.
     *
     * Phase 4 (see docs/design/native-launcher-2026-07-24.md §7) drops
     * the PyInstaller bootloader in favour of a real embeddable CPython
     * (python.exe / python314.dll / Lib/) extracted at the same path.
     * When that lands, change the probe below back to "python.exe" /
     * "bin/python3". The Python mirror in
     * tests/unit/native/test_runtime_resolver.py must change in lockstep. */
#ifdef _WIN32
    char python[QL_PATH_MAX];
    path_join(python, sizeof(python), runtime_dir, "QuillVilleRuntime.exe");
    if (!path_is_file(python)) return -1;
    snprintf(out_python, out_size, "%s", python);
    snprintf(out_root, out_root_size, "%s", runtime_dir);
    return 0;
#else
    char python[QL_PATH_MAX];
    path_join(python, sizeof(python), runtime_dir, "QuillVilleRuntime");
    if (!path_is_file(python)) return -1;
    snprintf(out_python, out_size, "%s", python);
    snprintf(out_root, out_root_size, "%s", runtime_dir);
    return 0;
#endif
}

/* ------------------------------------------------------------------ */
/* Private embedded runtime probe                                      */
/* ------------------------------------------------------------------ */

static int try_private_runtime(
    const char *self_dir,
    char *out_python, size_t out_size,
    char *out_root, size_t out_root_size
) {
    char candidate[QL_PATH_MAX];

    /* (a) PyInstaller onedir: <dir>/_internal/python.exe */
    path_join(candidate, sizeof(candidate), self_dir, "_internal" PATH_SEP_STR "python" EXE_EXT);
    if (path_is_file(candidate)) {
        snprintf(out_python, out_size, "%s", candidate);
        snprintf(out_root, out_root_size, "%s", self_dir);
        return 0;
    }

    /* (b) Flat-embedded layout: <dir>/python.exe (the main QUILL build). */
    path_join(candidate, sizeof(candidate), self_dir, "python" EXE_EXT);
    if (path_is_file(candidate)) {
        snprintf(out_python, out_size, "%s", candidate);
        snprintf(out_root, out_root_size, "%s", self_dir);
        return 0;
    }

    /* (c) Legacy pythonw.exe fallback (transition only). */
    path_join(candidate, sizeof(candidate), self_dir, "pythonw" EXE_EXT);
    if (path_is_file(candidate)) {
        snprintf(out_python, out_size, "%s", candidate);
        snprintf(out_root, out_root_size, "%s", self_dir);
        return 0;
    }

    return -1;
}

/* ------------------------------------------------------------------ */
/* Public entry point                                                 */
/* ------------------------------------------------------------------ */

int ql_resolve_runtime(const char *self_path, QlRuntime *out) {
    if (!out) return -1;
    memset(out, 0, sizeof(*out));
    out->python[0] = 0;
    out->install_root[0] = 0;
    out->data_dir[0] = 0;
    out->slot[0] = 0;

    /* 1. Beside the launcher: a self-contained install answers for itself.
     * dirname_of failing is not fatal here -- fall through to the shared
     * runtime rather than giving up on a path we could not split. */
    char self_dir[QL_PATH_MAX];
    int have_dir = (dirname_of(self_path, self_dir, sizeof(self_dir)) == 0);
    if (have_dir &&
        try_private_runtime(self_dir,
                            out->python, sizeof(out->python),
                            out->install_root, sizeof(out->install_root)) == 0) {
        /* data_dir == self_dir for portable detection (the storage_mode
         * helper looks for self_dir/data/). */
        snprintf(out->data_dir, sizeof(out->data_dir), "%s", self_dir);
        return 0;
    }

    /* A data folder beside the launcher is what makes a copy portable (the
     * launcher sets QUILL_PORTABLE from it). If that copy has lost its
     * interpreter, the next step would run the HOST's shared runtime with
     * QUILL_PORTABLE unset, so the copy's settings, recovery files and
     * documents would go to the host's profile -- silently, looking like a
     * working portable build. Stop here and let the caller say the copy is
     * incomplete. */
    if (have_dir && path_is_dir_in(self_dir, "data")) {
        out->portable_incomplete = 1;
        snprintf(out->data_dir, sizeof(out->data_dir), "%s", self_dir);
        return -1;
    }

    /* 2. Shared QuillVille runtime: the installed apps' only runtime, in the
     * slot the installer recorded beside this launcher (none: Stable). */
    if (dirname_of(self_path, self_dir, sizeof(self_dir)) == 0) {
        ql_runtime_slot(self_dir, out->slot, sizeof(out->slot));
    }
    if (try_shared_runtime(out->slot, out->python, sizeof(out->python),
                            out->install_root, sizeof(out->install_root)) == 0) {
        return 0;
    }

    return -1;
}
