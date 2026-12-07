/*
 * QuillVille native launcher -- a tiny Windows executable that resolves a
 * Python runtime and spawns `python.exe -m quill.apps.<product>` inside it.
 *
 * This replaces the prior practice of stamping a copy of pythonw.exe with
 * rcedit (see _stamp_quill_launcher in scripts/build_windows_distribution.py),
 * which was a repackaged-Python binary that AV heuristics routinely flagged.
 *
 * One source file compiles to one executable per product. The product identity
 * is supplied at build time via -DPRODUCT_* macros (see CMakeLists.txt):
 *
 *   PRODUCT_NAME         -- internal/executable name (e.g. "quill-radio")
 *   PRODUCT_DISPLAY_NAME -- user-facing name (e.g. "Quill Radio")
 *   PRODUCT_VERSION      -- dotted version string (e.g. "2.2.0")
 *   PRODUCT_PYTHON_MODULE -- Python module to invoke (e.g. "quill.apps.radio")
 *   PRODUCT_REPO         -- update-feed repo (used by the updater)
 *   PRODUCT_APP_ID       -- AppUserModelID for taskbar grouping
 *
 * Runtime resolution order (see runtime_resolve.c):
 *
 *   1. Shared QuillVille runtime at %LOCALAPPDATA%\QuillVille\Runtime\<suite-major>\
 *      when the marker file (quillville-runtime.json) is present and valid.
 *   2. Private embedded runtime beside this launcher (the onedir's python.exe
 *      or _internal\python.exe from PyInstaller).
 *   3. pythonw.exe beside this launcher (legacy fallback during transition).
 *
 * If none of the above yield a runnable interpreter, the launcher shows a
 * clean error message and exits with code 2 -- never a crash dialog.
 *
 * Once the interpreter runs, its stdout and stderr go to a launch log, and a
 * non-zero exit is reported in one dialog with the reason in words -- see
 * launch_report.c. A GUI child with no console otherwise dies in silence.
 *
 * Cross-platform: this same source compiles on macOS and Linux. The Windows
 * path uses Win32 APIs; the POSIX path uses execve. The product macros are
 * shared.
 */

#include "runtime_resolve.h"
#include "runtime_bootstrap.h"
#include "launch_report.h"
#include "cmdline.h"
#include "product.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
/* MSVC deprecates the POSIX name strdup; the C standard conformant
 * alternative is _strdup. The launcher's only strdup calls are in
 * build_argv() and they want a heap-allocated copy of a C string --
 * the same behavior as _strdup. Suppress the warning at the file
 * scope; alternative would be four #pragma warning(push/pop) pairs
 * around each call site, which is more noise than the warning. */
#  pragma warning(disable : 4996)
#  ifndef WIN32_LEAN_AND_MEAN
#    define WIN32_LEAN_AND_MEAN
#  endif
#  include <windows.h>
#  include <shellapi.h>
#  include <io.h>
#  define QL_PATH_SEP "\\"
#  define QL_PATH_SEP_CHAR '\\'
#  define QL_EXE_EXT ".exe"
#else
#  include <unistd.h>
#  include <sys/wait.h>
#  include <libgen.h>
#  define QL_PATH_SEP "/"
#  define QL_PATH_SEP_CHAR '/'
#  define QL_EXE_EXT ""
#endif

#define QL_MAX_PATH_ 4096

/* The fixed width we allocate for path buffers. */
#ifndef QL_PATH_MAX
#  define QL_PATH_MAX 4096
#endif

/* ------------------------------------------------------------------ */
/* argv construction: [python, "-m", <module>, ...userArgs]          */
/* ------------------------------------------------------------------ */

static int build_argv(
    const char *python_path,
    const char *module,
    int argc_in,
    char *const argv_in[],
    char ***argv_out
) {
    /* Child argv layout: [python, "-m", module, <user args>, NULL].
     * User args are argv_in[1..argc_in-1] (argv_in[0], this launcher's own
     * path, is dropped). That is 3 + (argc_in - 1) = argc_in + 2 strings, plus
     * one NULL terminator = argc_in + 3 slots. (This was argc_in + 4, which
     * left a stray NULL slot BEFORE the terminator and made the returned
     * child_argc one too large -- the spawn loop then hit that NULL and
     * dereferenced it in MultiByteToWideChar/strlen, crashing the launcher on
     * every real launch. The resolver unit tests never exercised this path.) */
    int n = argc_in + 3;
    char **out = (char **)calloc((size_t)n, sizeof(char *));
    if (!out) return -1;
    out[0] = strdup(python_path);
    out[1] = strdup("-m");
    out[2] = strdup(module);
    if (!out[0] || !out[1] || !out[2]) {
        free(out[0]); free(out[1]); free(out[2]); free(out);
        return -1;
    }
    for (int i = 1; i < argc_in; ++i) {
        out[2 + i] = strdup(argv_in[i]);
        if (!out[2 + i]) {
            for (int j = 0; j < 2 + i; ++j) free(out[j]);
            free(out);
            return -1;
        }
    }
    out[n - 1] = NULL;
    *argv_out = out;
    return n - 1; /* argc for the child */
}

/* ------------------------------------------------------------------ */
/* Environment: forward PATH, USERPROFILE, TEMP, plus QUILL_APP_ROOT  */
/* ------------------------------------------------------------------ */

#ifdef _WIN32
/* Paths travel through this launcher as UTF-8 and reach Windows wide. The "A"
 * calls read them in the ANSI code page and lost every character outside it. */
static DWORD attributes_utf8(const char *path) {
    wchar_t w[QL_PATH_MAX];
    if (ql_utf8_to_wide(path, w, QL_PATH_MAX) != 0) return INVALID_FILE_ATTRIBUTES;
    return GetFileAttributesW(w);
}

static void set_env_utf8(const wchar_t *name, const char *value) {
    wchar_t w[QL_PATH_MAX];
    if (ql_utf8_to_wide(value, w, QL_PATH_MAX) == 0) SetEnvironmentVariableW(name, w);
}
#endif

static int set_quill_env(
    const char *install_root,
    const char *data_dir,
    const char *self_path
) {
    /* QUILL_LAUNCHER_DIR: the folder this launcher sits in. On a shared-runtime
     * install QUILL_APP_ROOT is the *runtime's* folder, so without this the app
     * had no way to find files its own installer put beside its launcher --
     * which is where the bundled dictation models live, deliberately outside
     * the runtime every QuillVille app shares. */
    if (self_path && *self_path) {
        char launcher_dir[QL_PATH_MAX];
        snprintf(launcher_dir, sizeof(launcher_dir), "%s", self_path);
        char *cut = strrchr(launcher_dir, '\\');
        char *slash = strrchr(launcher_dir, '/');
        if (!cut || (slash && slash > cut)) cut = slash;
        if (cut) {
            *cut = 0;
#ifdef _WIN32
            set_env_utf8(L"QUILL_LAUNCHER_DIR", launcher_dir);
#else
            setenv("QUILL_LAUNCHER_DIR", launcher_dir, 1);
#endif
        }
    }
    if (install_root && *install_root) {
#ifdef _WIN32
        set_env_utf8(L"QUILL_APP_ROOT", install_root);
#else
        setenv("QUILL_APP_ROOT", install_root, 1);
#endif
    }
    if (data_dir && *data_dir) {
        char portable[QL_PATH_MAX];
        snprintf(portable, sizeof(portable), "%s" QL_PATH_SEP "data", data_dir);
#ifdef _WIN32
        DWORD attr = attributes_utf8(portable);
        if (attr != INVALID_FILE_ATTRIBUTES &&
            (attr & FILE_ATTRIBUTE_DIRECTORY)) {
            set_env_utf8(L"QUILL_PORTABLE", "1");
        }
#else
        /* POSIX equivalent: stat() the directory. The runtime_resolve module
         * has already validated the layout, so a simple existence check
         * suffices here. */
        struct stat st;
        if (stat(portable, &st) == 0 && S_ISDIR(st.st_mode)) {
            setenv("QUILL_PORTABLE", "1", 1);
        }
#endif
    }
    /* Always set the product identity for child log/UA strings. */
#ifdef _WIN32
    SetEnvironmentVariableA("QUILL_PRODUCT_NAME", PRODUCT_NAME);
    SetEnvironmentVariableA("QUILL_PRODUCT_DISPLAY", PRODUCT_DISPLAY_NAME);
    SetEnvironmentVariableA("QUILL_PRODUCT_VERSION", PRODUCT_VERSION);
    /* The Python process must be ready to dump fatal native/Python stacks even
     * if a top-level import fails before the app reaches its own main(). */
    SetEnvironmentVariableA("PYTHONFAULTHANDLER", "1");
#else
    setenv("QUILL_PRODUCT_NAME", PRODUCT_NAME, 1);
    setenv("QUILL_PRODUCT_DISPLAY", PRODUCT_DISPLAY_NAME, 1);
    setenv("QUILL_PRODUCT_VERSION", PRODUCT_VERSION, 1);
    setenv("PYTHONFAULTHANDLER", "1", 1);
#endif
    return 0;
}

/* ------------------------------------------------------------------ */
/* Error reporting: clean, screen-reader-friendly messages.           */
/* ------------------------------------------------------------------ */

static void show_error(
    const char *title,
    const char *message
) {
    fprintf(stderr, "%s: %s\n", title, message);
#ifdef _WIN32
    /* MessageBoxW with MB_OK | MB_ICONERROR | MB_SETFOREGROUND. Use the
     * ASCII path -- the messages are ASCII English on Windows by design
     * (the user-facing localized string is the installer's responsibility). */
    {
        wchar_t wmessage[QL_PATH_MAX], wtitle[256];
        if (ql_utf8_to_wide(message, wmessage, QL_PATH_MAX) == 0 &&
            ql_utf8_to_wide(title, wtitle, 256) == 0) {
            MessageBoxW(NULL, wmessage, wtitle, MB_OK | MB_ICONERROR | MB_SETFOREGROUND);
        } else {
            MessageBoxA(NULL, message, title, MB_OK | MB_ICONERROR | MB_SETFOREGROUND);
        }
    }
#else
    (void)title;
#endif
}

static int fail_no_runtime(const char *display_name, const char *self_path, int portable) {
    char msg[1024];
    if (ql_looks_like_archive_preview(self_path)) {
        /* The exe was double-clicked inside the zip: Explorer (or 7-Zip, or
         * WinRAR) copied that one file to a scratch folder and ran it there,
         * alone. "Incomplete copy" is true but useless; say what to do. */
        const char *exe_name = strrchr(self_path, '\\');
        const char *slash = strrchr(self_path, '/');
        if (!exe_name || (slash && slash > exe_name)) exe_name = slash;
        exe_name = exe_name ? exe_name + 1 : self_path;
        ql_archive_preview_message(display_name, exe_name, msg, sizeof(msg));
    } else if (portable || PRODUCT_RUNTIME_URL[0] == '\0') {
        /* A portable launcher (built --no-runtime-download): its Python lives
         * in its own folder and nothing is downloaded, so say what is wrong. */
        snprintf(msg, sizeof(msg),
            "This portable copy of %s is incomplete: pythonw.exe and the files "
            "beside it are missing from its folder.\n\n"
            "Unpack the whole portable zip again, keeping every file together, "
            "or check whether antivirus quarantined part of it. "
            "The application will now exit.",
            display_name);
    } else {
        snprintf(msg, sizeof(msg),
            "%s could not find a Python runtime.\n\n"
            "Please reinstall %s. The application will now exit.",
            display_name, display_name);
    }
    show_error(display_name, msg);
    return 2;
}

static int fail_spawn_failed(const char *display_name, const char *python_path) {
    char msg[1024];
    snprintf(msg, sizeof(msg),
        "%s could not start Python.\n\nPython path: %s\n\n"
        "Please reinstall %s.",
        display_name, python_path, display_name);
    show_error(display_name, msg);
    return 3;
}

#ifdef _WIN32
/*
 * Prefer the genuine, GUI-subsystem pythonw.exe over the console python.exe
 * when both sit beside a resolved private runtime.
 *
 * The launcher is itself a WIN32 (GUI) subsystem process with no console.
 * When it spawns a CONSOLE-subsystem child (python.exe), Windows allocates a
 * fresh console for that child -- a black window flashes for a screen-reader
 * user. CPython ships pythonw.exe precisely to avoid this: it is a one-line
 * trampoline (PC/WinMain.c: wWinMain -> Py_Main) built for the WINDOWS
 * subsystem, so it never gets a console. We spawn the UNMODIFIED pythonw.exe
 * -- we do NOT rename or rcedit-stamp it (that repackaged-interpreter shape is
 * what tripped the AV heuristic); the QUILL identity lives on THIS launcher.
 *
 * Only rewrites the path when the tail is exactly "\python.exe" and a sibling
 * "pythonw.exe" exists. The shared-runtime path (QuillVilleRuntime.exe) and the
 * legacy pythonw.exe fallback are already windowless and are left untouched.
 */
static void prefer_windowless_python(char *python_path, size_t size) {
    size_t len = strlen(python_path);
    const char *tail = "\\python.exe";
    size_t tlen = strlen(tail);
    if (len < tlen) return;
    if (_stricmp(python_path + (len - tlen), tail) != 0) return;
    char candidate[QL_PATH_MAX];
    snprintf(candidate, sizeof(candidate), "%.*s\\pythonw.exe",
             (int)(len - tlen), python_path);
    DWORD attr = attributes_utf8(candidate);
    if (attr != INVALID_FILE_ATTRIBUTES && !(attr & FILE_ATTRIBUTE_DIRECTORY)) {
        snprintf(python_path, size, "%s", candidate);
    }
}
#endif

/* ------------------------------------------------------------------ */
/* main / WinMain                                                      */
/* ------------------------------------------------------------------ */

#ifdef _WIN32
/*
 * When the CMake target sets WIN32_EXECUTABLE TRUE, the MSVC linker uses
 * /SUBSYSTEM:WINDOWS and looks for wWinMain (or WinMain) as the entry
 * point. The standard CRT startup that calls wmain (wmainCRTStartup) is
 * the CONSOLE-subsystem entry; if you use it under WINDOWS, the linker
 * still wants wWinMain at the symbol level.
 *
 * The simplest, most portable fix is a thin wWinMain shim that forwards
 * the Win32-flavored argv (which is already wide on Windows) to wmain.
 * We don't use the HINSTANCE / hPrevInstance / nCmdShow parameters.
 */
int wmain(int argc, wchar_t *wargv[]);

int WINAPI wWinMain(HINSTANCE hInstance, HINSTANCE hPrevInstance,
                    LPWSTR lpCmdLine, int nCmdShow)
{
    (void)hInstance;
    (void)hPrevInstance;
    (void)lpCmdLine;
    (void)nCmdShow;
    int argc = 0;
    LPWSTR *wargv = CommandLineToArgvW(GetCommandLineW(), &argc);
    if (!wargv) {
        return 1;
    }
    int rc = wmain(argc, wargv);
    LocalFree(wargv);
    return rc;
}

int wmain(int argc, wchar_t *wargv[])
{
    /* Convert wide argv to UTF-8 narrow. */
    char **argv = (char **)calloc((size_t)argc + 1, sizeof(char *));
    if (!argv) return 1;
    for (int i = 0; i < argc; ++i) {
        int needed = WideCharToMultiByte(CP_UTF8, 0, wargv[i], -1, NULL, 0, NULL, NULL);
        if (needed <= 0) { free(argv); return 1; }
        argv[i] = (char *)malloc((size_t)needed);
        if (!argv[i]) { free(argv); return 1; }
        WideCharToMultiByte(CP_UTF8, 0, wargv[i], -1, argv[i], needed, NULL, NULL);
    }

    /* Get our own executable path. */
    char self_path[QL_PATH_MAX];
    if (ql_get_self_path(self_path, sizeof(self_path)) != 0) {
        show_error(PRODUCT_DISPLAY_NAME, "Could not determine install location.");
        for (int i = 0; i < argc; ++i) free(argv[i]);
        free(argv);
        return 4;
    }

    /* Resolve the runtime. */
    QlRuntime runtime;
    if (ql_resolve_runtime(self_path, &runtime) != 0 || !runtime.python[0]) {
        if (runtime.portable_incomplete) {
            /* A portable copy that lost its interpreter is never repaired from
             * the network and never run on the host's shared runtime: its data
             * would land in the host's profile. Say so and stop. */
            for (int i = 0; i < argc; ++i) free(argv[i]);
            free(argv);
            return fail_no_runtime(PRODUCT_DISPLAY_NAME, self_path, 1);
        }
        /* Self-heal: offer to download + install the shared runtime once, then
         * re-resolve. A feather-light "Companion" build (no bundled Python)
         * relies on this on its first launch; a full build only ever gets here
         * if its own runtime is missing. A portable launcher has no URL, so
         * ql_bootstrap_runtime returns at once and it says what is wrong. If
         * the user declines or it fails, fall back to the clean error. */
        /* Each slot repairs from its own tag (runtime-3.14, runtime-3.14-beta),
         * and a Dev app does not repair itself at all -- it says to reinstall. */
        char heal_url[1024];
        if (ql_runtime_url_for_slot(PRODUCT_RUNTIME_URL, runtime.slot,
                                    heal_url, sizeof(heal_url)) != 0) {
            char dev_msg[1024];
            snprintf(dev_msg, sizeof(dev_msg),
                "%s is a Dev version, and the engine it runs on is missing from "
                "this computer.\n\n"
                "Dev versions don't repair themselves. Reinstall the Dev build of %s, "
                "or install the Stable version from the QuillVille website. "
                "The application will now exit.",
                PRODUCT_DISPLAY_NAME, PRODUCT_DISPLAY_NAME);
            show_error(PRODUCT_DISPLAY_NAME, dev_msg);
            for (int i = 0; i < argc; ++i) free(argv[i]);
            free(argv);
            return 2;
        }
        int healed = ql_bootstrap_runtime(PRODUCT_DISPLAY_NAME, heal_url,
                                         PRODUCT_RUNTIME_SHA256, PRODUCT_RUNTIME_PUBLISHER);
        if (healed == QL_BOOTSTRAP_REPORTED) {
            /* The bootstrap already said what went wrong: one dialog, not two. */
            for (int i = 0; i < argc; ++i) free(argv[i]);
            free(argv);
            return 2;
        }
        if (healed != 0 ||
            ql_resolve_runtime(self_path, &runtime) != 0 || !runtime.python[0]) {
            for (int i = 0; i < argc; ++i) free(argv[i]);
            free(argv);
            return fail_no_runtime(PRODUCT_DISPLAY_NAME, self_path, 0);
        }
    }

    /* GUI apps: spawn the windowless pythonw.exe so no console flashes. */
    prefer_windowless_python(runtime.python, sizeof(runtime.python));

    /* Set environment for the child. */
    set_quill_env(runtime.install_root, runtime.data_dir, self_path);

    /* Build argv for the child. */
    char **child_argv = NULL;
    int child_argc = build_argv(runtime.python, PRODUCT_PYTHON_MODULE, argc, argv, &child_argv);
    if (child_argc < 0) {
        for (int i = 0; i < argc; ++i) free(argv[i]);
        free(argv);
        return fail_spawn_failed(PRODUCT_DISPLAY_NAME, runtime.python);
    }

    /* Convert child argv back to wide for CreateProcessW. */
    wchar_t **wchild = (wchar_t **)calloc((size_t)(child_argc + 1), sizeof(wchar_t *));
    if (!wchild) {
        for (int i = 0; i < argc; ++i) free(argv[i]);
        free(argv);
        return 1;
    }
    /* The interpreter path (argv[0]) was built from GetModuleFileNameA and
     * getenv, which was the ANSI code page and so lost any character outside it;
     * the resolver now reads every path wide and holds it as UTF-8, the same
     * as the user's arguments from the wide command line above. */
    for (int i = 0; i < child_argc; ++i) {
        UINT cp = CP_UTF8;
        int needed = MultiByteToWideChar(cp, 0, child_argv[i], -1, NULL, 0);
        wchild[i] = (needed > 0)
            ? (wchar_t *)malloc(((size_t)needed) * sizeof(wchar_t)) : NULL;
        if (!wchild[i]) {
            for (int j = 0; j < i; ++j) free(wchild[j]);
            free(wchild);
            for (int j = 0; j < argc; ++j) free(argv[j]);
            free(argv);
            return 1;
        }
        MultiByteToWideChar(cp, 0, child_argv[i], -1, wchild[i], needed);
    }
    wchild[child_argc] = NULL;

    /* Build wide python path and command line. */
    wchar_t wpython[QL_PATH_MAX];
    if (ql_utf8_to_wide(runtime.python, wpython, QL_PATH_MAX) != 0) {
        for (int i = 0; i < argc; ++i) free(argv[i]);
        free(argv);
        return fail_spawn_failed(PRODUCT_DISPLAY_NAME, runtime.python);
    }

    /* One command-line string for CreateProcessW, every argument quoted the
     * way the child's CRT will split it back (cmdline.c). These were joined
     * with bare spaces until 2026-10-04, so an interpreter under
     * "C:\portable\Quill Radio" reached Python as two words and Python tried
     * to run "...\Radio\pythonw.exe" as a script; a file opened from
     * "C:\My Music" arrived as two arguments. */
    wchar_t *wcmdline = ql_build_command_line((const wchar_t *const *)wchild, child_argc);
    if (!wcmdline) {
        for (int i = 0; i < argc; ++i) free(argv[i]);
        free(argv);
        return 1;
    }

    /* Spawn. */
    STARTUPINFOW si;
    ZeroMemory(&si, sizeof(si));
    si.cb = sizeof(si);
    PROCESS_INFORMATION pi;
    ZeroMemory(&pi, sizeof(pi));

    /*
     * The child's stdout and stderr go to a launch log. pythonw.exe has no
     * console, so without this a traceback at import time went nowhere and
     * the user saw nothing at all (2026-09-28: a portable Quill Radio that
     * "just doesn't return anything"). The log is truncated on every launch,
     * so it always holds the last run; ql_report_failed_exit reads its tail
     * when the child exits non-zero. Best effort: if the file cannot be
     * opened (a running instance holds it, or the folder is read-only) the
     * launch proceeds unlogged, exactly as before.
     */
    char log_path[QL_PATH_MAX] = {0};
    char log_header[QL_PATH_MAX];
    snprintf(log_header, sizeof(log_header), "%s %s launcher: %s -m %s",
             PRODUCT_DISPLAY_NAME, PRODUCT_VERSION, runtime.python,
             PRODUCT_PYTHON_MODULE);
    HANDLE hLog = INVALID_HANDLE_VALUE;
    if (ql_launch_log_path(runtime.data_dir, PRODUCT_NAME, log_path, sizeof(log_path)) == 0) {
        hLog = ql_open_launch_log(log_path, log_header);
        if (hLog == INVALID_HANDLE_VALUE) log_path[0] = 0;
    }
    if (hLog != INVALID_HANDLE_VALUE) {
        si.dwFlags |= STARTF_USESTDHANDLES;
        si.hStdInput = GetStdHandle(STD_INPUT_HANDLE);
        si.hStdOutput = hLog;
        si.hStdError = hLog;
    } else {
        /*
         * No log means pythonw.exe starts with no stderr at all, and
         * PYTHONFAULTHANDLER=1 then makes the interpreter refuse to start:
         * faulthandler has nowhere to write, Py_Initialize fails and the child
         * exits 1 before any QUILL code runs. That is exactly the second
         * launch, whose log the running instance holds: the single-instance
         * hand-off never ran and the user got "did not start ... exited with
         * code 1 and left no message" instead of the window coming forward
         * (2026-12-01). With nowhere to write a trace, there is nothing for
         * faulthandler to do, so it is cleared for this child only.
         */
        SetEnvironmentVariableA("PYTHONFAULTHANDLER", NULL);
    }
    ULONGLONG started_at = GetTickCount64();

    /*
     * A Job Object with JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE ties the whole child
     * process tree to this launcher: if the launcher dies (or the job handle is
     * closed), Windows terminates the interpreter and everything it spawned, so
     * a killed launcher never orphans a headless python. This mirrors CPython's
     * own venv redirector (PC/venvlauncher.c), which wraps its child the same
     * way. Best-effort: if the job can't be created we still launch.
     */
    HANDLE hJob = CreateJobObjectW(NULL, NULL);
    if (hJob) {
        JOBOBJECT_EXTENDED_LIMIT_INFORMATION jeli;
        ZeroMemory(&jeli, sizeof(jeli));
        /* BREAKAWAY_OK: the one-click update helper must outlive the app and
         * this launcher -- it waits for both to exit, then runs setup. With
         * kill-on-close alone Windows reaped it the moment the job closed,
         * so "Install and restart now" did nothing (2026-09-30). Only a
         * child that asks (CREATE_BREAKAWAY_FROM_JOB) leaves; an ordinary
         * grandchild is still reaped with the launcher. */
        jeli.BasicLimitInformation.LimitFlags =
            JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE | JOB_OBJECT_LIMIT_BREAKAWAY_OK;
        SetInformationJobObject(
            hJob, JobObjectExtendedLimitInformation, &jeli, sizeof(jeli));
    }

    /*
     * CREATE_NO_WINDOW is belt-and-suspenders: prefer_windowless_python() has
     * already steered us to pythonw.exe, but if only a console python.exe is
     * present this flag still suppresses the console window. CREATE_SUSPENDED
     * lets us assign the process to the job BEFORE its first instruction, so
     * any grandchildren are captured too.
     */
    BOOL ok = CreateProcessW(
        wpython,
        wcmdline,
        NULL, NULL,
        TRUE, /* inherit handles */
        CREATE_NO_WINDOW | CREATE_SUSPENDED,
        NULL,
        NULL,
        &si, &pi);

    /* The child holds its own inherited copy; ours can go at once. */
    if (hLog != INVALID_HANDLE_VALUE) CloseHandle(hLog);

    int exit_code = 0;
    if (!ok) {
        exit_code = fail_spawn_failed(PRODUCT_DISPLAY_NAME, runtime.python);
        if (hJob) CloseHandle(hJob);
    } else {
        if (hJob) AssignProcessToJobObject(hJob, pi.hProcess);
        ResumeThread(pi.hThread);
        CloseHandle(pi.hThread);
        WaitForSingleObject(pi.hProcess, INFINITE);
        DWORD code = 0;
        GetExitCodeProcess(pi.hProcess, &code);
        CloseHandle(pi.hProcess);
        /* Close the job only after the child has exited so the
         * kill-on-close limit never reaps a still-running interpreter. */
        if (hJob) CloseHandle(hJob);
        exit_code = (int)code;
        if (code != 0) {
            /* Exit 0 covers the ordinary close and the single-instance
             * hand-off (a second launch asks the first to come forward and
             * exits 0), so both stay silent. Anything else gets words. */
            ql_report_failed_exit(PRODUCT_DISPLAY_NAME, (unsigned long)code,
                                  GetTickCount64() - started_at, log_path,
                                  log_header);
        }
    }

    for (int i = 0; i < argc; ++i) free(argv[i]);
    free(argv);
    for (int i = 0; i < child_argc; ++i) free(child_argv[i]);
    free(child_argv);
    for (int i = 0; i < child_argc; ++i) free(wchild[i]);
    free(wchild);
    free(wcmdline);
    return exit_code;
}
#else
int main(int argc, char *argv[])
{
    char self_path[QL_PATH_MAX];
    if (ql_get_self_path(self_path, sizeof(self_path)) != 0) {
        fprintf(stderr, "%s: could not determine install location.\n", PRODUCT_DISPLAY_NAME);
        return 4;
    }

    QlRuntime runtime;
    if (ql_resolve_runtime(self_path, &runtime) != 0 || !runtime.python[0]) {
        return fail_no_runtime(PRODUCT_DISPLAY_NAME, self_path, runtime.portable_incomplete);
    }

    set_quill_env(runtime.install_root, runtime.data_dir, self_path);

    char **child_argv = NULL;
    int child_argc = build_argv(runtime.python, PRODUCT_PYTHON_MODULE, argc, argv, &child_argv);
    if (child_argc < 0) {
        return fail_spawn_failed(PRODUCT_DISPLAY_NAME, runtime.python);
    }

    pid_t pid = fork();
    if (pid < 0) {
        perror("fork");
        return fail_spawn_failed(PRODUCT_DISPLAY_NAME, runtime.python);
    }
    if (pid == 0) {
        execv(runtime.python, child_argv);
        perror("execv");
        _exit(127);
    }
    int status = 0;
    waitpid(pid, &status, 0);
    if (WIFEXITED(status)) return WEXITSTATUS(status);
    return 1;
}
#endif
