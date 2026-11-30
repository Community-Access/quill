/*
 * QuillVille runtime bootstrap -- see runtime_bootstrap.h.
 *
 * Flow (Windows):
 *   1. Ask (accessible Yes/No MessageBox) whether to download the runtime.
 *   2. Download the installer to %TEMP% with URLDownloadToFileW, driving a
 *      Win32 progress dialog from an IBindStatusCallback. The progress bar is a
 *      standard msctls_progress32 control (screen readers report its value),
 *      the status static text updates ("Downloading... 45%"), and the window
 *      title mirrors the percentage so JAWS/NVDA announce it as it changes.
 *   2b. VERIFY it before it runs (the installer is the code-execution root of
 *      every QuillVille app): its SHA-256 must be one of the digests compiled
 *      into the launcher, or its Authenticode signature must be valid and name
 *      the compiled publisher. Neither configured, or neither matching: refuse,
 *      say so, delete the file. See ql_runtime_verifiable / ql_digest_in_list.
 *   3. Run the installer and wait. It (Inno Setup) shows its own accessible
 *      install progress.
 *   4. Report success/failure to the caller, which then re-resolves.
 */

#include "runtime_bootstrap.h"

#ifndef _WIN32
int ql_bootstrap_runtime(const char *display_name, const char *runtime_url,
                         const char *allowed_sha256, const char *publisher) {
    (void)display_name;
    (void)runtime_url;
    (void)allowed_sha256;
    (void)publisher;
    return 1; /* self-heal is Windows-only for now */
}
#else

#ifndef WIN32_LEAN_AND_MEAN
#  define WIN32_LEAN_AND_MEAN
#endif
#include <windows.h>
#include <commctrl.h>
#include <urlmon.h>
#include <shellapi.h>
#include <shlobj.h>
#include <objbase.h>
#include <wincrypt.h>
#include <wintrust.h>
#include <softpub.h>
#include <bcrypt.h>
#include <wininet.h>
#include <stdio.h>
#include <string.h>

#pragma comment(lib, "urlmon.lib")
#pragma comment(lib, "comctl32.lib")
#pragma comment(lib, "shell32.lib")
#pragma comment(lib, "ole32.lib")
#pragma comment(lib, "uuid.lib")  /* IID_IBindStatusCallback */
#pragma comment(lib, "bcrypt.lib")
#pragma comment(lib, "wintrust.lib")
#pragma comment(lib, "crypt32.lib")
#pragma comment(lib, "wininet.lib")

/* The whole transfer may take no longer than this (230 MB on a slow link). */
#define QL_DOWNLOAD_DEADLINE_MS (30ULL * 60ULL * 1000ULL)

/* ------------------------------------------------------------------ */
/* Accessible progress dialog                                          */
/* ------------------------------------------------------------------ */

typedef struct {
    HWND hwnd;
    HWND bar;
    HWND label;
    const char *display_name;
    int last_pct;
    volatile LONG cancelled; /* Cancel button, Escape or the close box */
} QlProgress;

#define QL_ID_CANCEL_DOWNLOAD 2

static LRESULT CALLBACK ql_progress_wndproc(HWND h, UINT m, WPARAM w, LPARAM l) {
    QlProgress *p = (QlProgress *)GetWindowLongPtrW(h, GWLP_USERDATA);
    if (m == WM_CLOSE ||
        (m == WM_COMMAND && LOWORD(w) == QL_ID_CANCEL_DOWNLOAD)) {
        /* Close, Escape and Cancel abort the transfer (OnProgress returns
         * E_ABORT); the window itself is destroyed by the caller. */
        if (p) InterlockedExchange(&p->cancelled, 1);
        return 0;
    }
    return DefWindowProcW(h, m, w, l);
}

static HWND g_progress_hwnd = NULL;

static void ql_progress_pump(void) {
    MSG msg;
    while (PeekMessageW(&msg, NULL, 0, 0, PM_REMOVE)) {
        /* IsDialogMessage turns Escape into IDCANCEL and gives Tab/Enter to
         * the Cancel button, so the window is operable from the keyboard. */
        if (g_progress_hwnd && IsDialogMessageW(g_progress_hwnd, &msg)) continue;
        TranslateMessage(&msg);
        DispatchMessageW(&msg);
    }
}

static int ql_progress_create(QlProgress *p, const char *display_name) {
    static const wchar_t *cls = L"QuillVilleRuntimeBootstrap";
    INITCOMMONCONTROLSEX icc;
    icc.dwSize = sizeof(icc);
    icc.dwICC = ICC_PROGRESS_CLASS;
    InitCommonControlsEx(&icc);

    WNDCLASSW wc;
    ZeroMemory(&wc, sizeof(wc));
    wc.lpfnWndProc = ql_progress_wndproc;
    wc.hInstance = GetModuleHandleW(NULL);
    wc.lpszClassName = cls;
    wc.hCursor = LoadCursorW(NULL, (LPCWSTR)IDC_ARROW);
    wc.hbrBackground = (HBRUSH)(COLOR_BTNFACE + 1);
    RegisterClassW(&wc);

    p->display_name = display_name;
    p->last_pct = -1;

    wchar_t title[256];
    swprintf(title, 256, L"Installing the QuillVille Runtime");

    int w = 440, h = 180;
    int sx = GetSystemMetrics(SM_CXSCREEN), sy = GetSystemMetrics(SM_CYSCREEN);
    p->hwnd = CreateWindowExW(
        WS_EX_DLGMODALFRAME | WS_EX_TOPMOST | WS_EX_CONTROLPARENT,
        cls, title,
        WS_CAPTION | WS_SYSMENU | WS_VISIBLE,
        (sx - w) / 2, (sy - h) / 2, w, h,
        NULL, NULL, wc.hInstance, NULL);
    if (!p->hwnd) return -1;
    g_progress_hwnd = p->hwnd;
    SetWindowLongPtrW(p->hwnd, GWLP_USERDATA, (LONG_PTR)p);

    p->label = CreateWindowExW(
        0, L"STATIC", L"Preparing to download the shared runtime...",
        WS_CHILD | WS_VISIBLE, 16, 16, w - 40, 40, p->hwnd, NULL, wc.hInstance, NULL);
    p->bar = CreateWindowExW(
        0, PROGRESS_CLASSW, NULL,
        WS_CHILD | WS_VISIBLE, 16, 64, w - 40, 22, p->hwnd, NULL, wc.hInstance, NULL);
    SendMessageW(p->bar, PBM_SETRANGE32, 0, 1000);
    /* Name the progress bar for assistive tech via the window text. */
    SetWindowTextW(p->bar, L"Runtime download progress");
    {
        HWND cancel = CreateWindowExW(
            0, L"BUTTON", L"Cancel", WS_CHILD | WS_VISIBLE | WS_TABSTOP | BS_DEFPUSHBUTTON,
            w - 40 - 80 + 16, 94, 80, 26, p->hwnd,
            (HMENU)(INT_PTR)QL_ID_CANCEL_DOWNLOAD, wc.hInstance, NULL);
        if (cancel) SetFocus(cancel);
    }
    ShowWindow(p->hwnd, SW_SHOW);
    UpdateWindow(p->hwnd);
    ql_progress_pump();
    return 0;
}

static void ql_progress_set(QlProgress *p, int pct, ULONG done, ULONG total) {
    if (pct < 0) pct = 0;
    if (pct > 100) pct = 100;
    SendMessageW(p->bar, PBM_SETPOS, (WPARAM)(pct * 10), 0);
    if (pct != p->last_pct) {
        p->last_pct = pct;
        wchar_t line[256], title[256];
        if (total > 0) {
            swprintf(line, 256,
                L"Downloading the QuillVille Runtime... %d%%  (%lu of %lu MB)",
                pct, (unsigned long)(done / (1024 * 1024)),
                (unsigned long)(total / (1024 * 1024)));
        } else {
            swprintf(line, 256, L"Downloading the QuillVille Runtime... %d%%", pct);
        }
        SetWindowTextW(p->label, line);
        /* Title mirrors % so screen readers announce the change. */
        swprintf(title, 256, L"Installing the QuillVille Runtime - %d%%", pct);
        SetWindowTextW(p->hwnd, title);
    }
    ql_progress_pump();
}

static void ql_progress_destroy(QlProgress *p) {
    if (p->hwnd) {
        g_progress_hwnd = NULL;
        DestroyWindow(p->hwnd);
        p->hwnd = NULL;
    }
    ql_progress_pump();
}

/* ------------------------------------------------------------------ */
/* IBindStatusCallback (C vtable) driving the progress dialog          */
/* ------------------------------------------------------------------ */

typedef struct {
    IBindStatusCallback iface;
    LONG ref;
    QlProgress *progress;
    ULONGLONG started; /* GetTickCount64 at the start of the transfer */
} QlCallback;

static QlCallback *ql_cb_from(IBindStatusCallback *This) {
    return (QlCallback *)This;
}

static HRESULT STDMETHODCALLTYPE cb_QueryInterface(IBindStatusCallback *This, REFIID riid, void **ppv) {
    if (IsEqualIID(riid, &IID_IUnknown) || IsEqualIID(riid, &IID_IBindStatusCallback)) {
        *ppv = This;
        This->lpVtbl->AddRef(This);
        return S_OK;
    }
    *ppv = NULL;
    return E_NOINTERFACE;
}
static ULONG STDMETHODCALLTYPE cb_AddRef(IBindStatusCallback *This) {
    return (ULONG)InterlockedIncrement(&ql_cb_from(This)->ref);
}
static ULONG STDMETHODCALLTYPE cb_Release(IBindStatusCallback *This) {
    return (ULONG)InterlockedDecrement(&ql_cb_from(This)->ref);
}
static HRESULT STDMETHODCALLTYPE cb_OnStartBinding(IBindStatusCallback *This, DWORD r, IBinding *b) {
    (void)This; (void)r; (void)b; return S_OK;
}
static HRESULT STDMETHODCALLTYPE cb_GetPriority(IBindStatusCallback *This, LONG *pr) {
    (void)This; if (pr) *pr = 0; return S_OK;
}
static HRESULT STDMETHODCALLTYPE cb_OnLowResource(IBindStatusCallback *This, DWORD r) {
    (void)This; (void)r; return S_OK;
}
static HRESULT STDMETHODCALLTYPE cb_OnProgress(IBindStatusCallback *This, ULONG done, ULONG total,
                                               ULONG code, LPCWSTR text) {
    (void)code; (void)text;
    QlCallback *cb = ql_cb_from(This);
    int pct = (total > 0) ? (int)((done * 100ULL) / total) : 0;
    ql_progress_set(cb->progress, pct, done, total);
    if (cb->progress->cancelled) return E_ABORT;
    if (GetTickCount64() - cb->started > QL_DOWNLOAD_DEADLINE_MS) return E_ABORT;
    return S_OK;
}
static HRESULT STDMETHODCALLTYPE cb_OnStopBinding(IBindStatusCallback *This, HRESULT hr, LPCWSTR e) {
    (void)This; (void)hr; (void)e; return S_OK;
}
static HRESULT STDMETHODCALLTYPE cb_GetBindInfo(IBindStatusCallback *This, DWORD *f, BINDINFO *bi) {
    (void)This; (void)f; (void)bi; return S_OK;
}
static HRESULT STDMETHODCALLTYPE cb_OnDataAvailable(IBindStatusCallback *This, DWORD f, DWORD sz,
                                                    FORMATETC *fe, STGMEDIUM *sm) {
    (void)This; (void)f; (void)sz; (void)fe; (void)sm; return S_OK;
}
static HRESULT STDMETHODCALLTYPE cb_OnObjectAvailable(IBindStatusCallback *This, REFIID riid, IUnknown *u) {
    (void)This; (void)riid; (void)u; return S_OK;
}

static IBindStatusCallbackVtbl g_cb_vtbl = {
    cb_QueryInterface, cb_AddRef, cb_Release,
    cb_OnStartBinding, cb_GetPriority, cb_OnLowResource,
    cb_OnProgress, cb_OnStopBinding, cb_GetBindInfo,
    cb_OnDataAvailable, cb_OnObjectAvailable
};

/* ------------------------------------------------------------------ */
/* Verification: the installer runs only if it is provably ours         */
/* ------------------------------------------------------------------ */

/* True when the launcher was built with a way to verify the installer. */
static int ql_runtime_verifiable(const char *allowed_sha256, const char *publisher) {
    return (allowed_sha256 && *allowed_sha256) || (publisher && *publisher);
}

/* Is the 64-hex digest `hex` one of the entries of `list` (separated by ';',
 * ',' or whitespace, any case)? An empty list matches nothing. */
static int ql_digest_in_list(const char *list, const char *hex) {
    if (!list || !*list || !hex || strlen(hex) != 64) return 0;
    const char *p = list;
    while (*p) {
        while (*p == ';' || *p == ',' || *p == ' ' || *p == '\t') ++p;
        const char *q = p;
        while (*q && *q != ';' && *q != ',' && *q != ' ' && *q != '\t') ++q;
        if ((size_t)(q - p) == 64 && _strnicmp(p, hex, 64) == 0) return 1;
        p = q;
    }
    return 0;
}

/* SHA-256 of an open file handle (read from the start), as 64 lowercase hex. */
static int ql_sha256_of_handle(HANDLE f, char out_hex[65]) {
    BCRYPT_ALG_HANDLE alg = NULL;
    BCRYPT_HASH_HANDLE h = NULL;
    UCHAR digest[32];
    int ok = 0;
    static UCHAR buf[64 * 1024];
    LARGE_INTEGER zero;
    zero.QuadPart = 0;
    if (!SetFilePointerEx(f, zero, NULL, FILE_BEGIN)) return 0;
    if (BCryptOpenAlgorithmProvider(&alg, BCRYPT_SHA256_ALGORITHM, NULL, 0) < 0) return 0;
    if (BCryptCreateHash(alg, &h, NULL, 0, NULL, 0, 0) < 0) goto done;
    for (;;) {
        DWORD got = 0;
        if (!ReadFile(f, buf, sizeof(buf), &got, NULL)) goto done;
        if (got == 0) break;
        if (BCryptHashData(h, buf, got, 0) < 0) goto done;
    }
    if (BCryptFinishHash(h, digest, sizeof(digest), 0) < 0) goto done;
    for (int i = 0; i < 32; ++i) snprintf(out_hex + i * 2, 3, "%02x", digest[i]);
    ok = 1;
done:
    if (h) BCryptDestroyHash(h);
    BCryptCloseAlgorithmProvider(alg, 0);
    return ok;
}

/* Valid Authenticode signature whose signer's display name equals `publisher`. */
static int ql_signed_by(const wchar_t *path, const char *publisher) {
    if (!publisher || !*publisher) return 0;
    wchar_t wpub[256];
    if (MultiByteToWideChar(CP_UTF8, 0, publisher, -1, wpub, 256) <= 0) return 0;

    WINTRUST_FILE_INFO fi;
    ZeroMemory(&fi, sizeof(fi));
    fi.cbStruct = sizeof(fi);
    fi.pcwszFilePath = path;
    WINTRUST_DATA wd;
    ZeroMemory(&wd, sizeof(wd));
    wd.cbStruct = sizeof(wd);
    wd.dwUIChoice = WTD_UI_NONE;
    wd.fdwRevocationChecks = WTD_REVOKE_NONE;
    wd.dwUnionChoice = WTD_CHOICE_FILE;
    wd.pFile = &fi;
    wd.dwStateAction = WTD_STATEACTION_VERIFY;
    wd.dwProvFlags = WTD_SAFER_FLAG;
    GUID action = WINTRUST_ACTION_GENERIC_VERIFY_V2;

    int ok = 0;
    if (WinVerifyTrust((HWND)INVALID_HANDLE_VALUE, &action, &wd) == ERROR_SUCCESS) {
        CRYPT_PROVIDER_DATA *pd = WTHelperProvDataFromStateData(wd.hWVTStateData);
        CRYPT_PROVIDER_SGNR *sg = pd ? WTHelperGetProvSignerFromChain(pd, 0, FALSE, 0) : NULL;
        CRYPT_PROVIDER_CERT *pc = sg ? WTHelperGetProvCertFromChain(sg, 0) : NULL;
        if (pc && pc->pCert) {
            wchar_t name[256];
            if (CertGetNameStringW(pc->pCert, CERT_NAME_SIMPLE_DISPLAY_TYPE, 0, NULL,
                                   name, 256) > 1 && _wcsicmp(name, wpub) == 0) {
                ok = 1;
            }
        }
    }
    wd.dwStateAction = WTD_STATEACTION_CLOSE;
    WinVerifyTrust((HWND)INVALID_HANDLE_VALUE, &action, &wd);
    return ok;
}

/* ------------------------------------------------------------------ */
/* Public entry                                                        */
/* ------------------------------------------------------------------ */

static void ql_report(const char *display_name, const char *text) {
    MessageBoxA(NULL, text, display_name, MB_OK | MB_ICONERROR | MB_SETFOREGROUND);
}

/* Reserve a unique, never-before-existing .exe name in a per-user folder
 * (%LOCALAPPDATA%\QuillVille\Setup, falling back to the user's %TEMP%), so no
 * other process can have pre-created the path we are about to run. */
static int ql_unique_dest(wchar_t *dest, size_t cap) {
    wchar_t dir[MAX_PATH], tmp[MAX_PATH];
    DWORD n = GetEnvironmentVariableW(L"LOCALAPPDATA", dir, MAX_PATH);
    int have = 0;
    if (n > 0 && n < MAX_PATH - 32) {
        wcscat(dir, L"\\QuillVille");
        CreateDirectoryW(dir, NULL);
        wcscat(dir, L"\\Setup");
        if (CreateDirectoryW(dir, NULL) || GetLastError() == ERROR_ALREADY_EXISTS) have = 1;
    }
    if (!have && !GetTempPathW(MAX_PATH, dir)) return -1;
    if (!GetTempFileNameW(dir, L"qvr", 0, tmp)) return -1; /* creates it, unique */
    DeleteFileW(tmp);
    size_t len = wcslen(tmp);
    if (len < 5 || len + 1 > cap) return -1;
    wcscpy(dest, tmp);
    wcscpy(dest + len - 4, L".exe");
    HANDLE r = CreateFileW(dest, GENERIC_WRITE, 0, NULL, CREATE_NEW,
                           FILE_ATTRIBUTE_NORMAL, NULL);
    if (r == INVALID_HANDLE_VALUE) return -1;
    CloseHandle(r);
    return 0;
}

int ql_bootstrap_runtime(const char *display_name, const char *runtime_url,
                         const char *allowed_sha256, const char *publisher) {
    if (!runtime_url || !*runtime_url) return 1;

    /* 0. Never download what cannot be verified: say so before the 230 MB. */
    if (!ql_runtime_verifiable(allowed_sha256, publisher)) {
        ql_report(display_name,
            "The QuillVille Runtime is missing, and this copy cannot verify a "
            "download of it, so it will not fetch one. Reinstall the app from "
            "the QuillVille releases page; the installer includes the runtime.");
        return QL_BOOTSTRAP_REPORTED;
    }

    /* 1. Ask. MB_ICONQUESTION + default Yes; accessible standard dialog. */
    char prompt[1024];
    snprintf(prompt, sizeof(prompt),
        "%s needs the QuillVille Runtime, a one-time shared download of about "
        "230 MB.\n\n"
        "Every QuillVille app reuses it, so this happens only once -- after "
        "that, all of them start instantly.\n\n"
        "Download and install it now?",
        display_name);
    if (MessageBoxA(NULL, prompt, display_name,
                    MB_YESNO | MB_ICONQUESTION | MB_SETFOREGROUND) != IDYES) {
        return 1;
    }

    /* 2. Unique per-user destination. */
    wchar_t dest[MAX_PATH];
    if (ql_unique_dest(dest, MAX_PATH) != 0) {
        ql_report(display_name,
            "The QuillVille Runtime could not be downloaded: no safe place to "
            "save it was available.");
        return QL_BOOTSTRAP_REPORTED;
    }

    wchar_t wurl[2048];
    if (MultiByteToWideChar(CP_UTF8, 0, runtime_url, -1, wurl, 2048) <= 0) {
        DeleteFileW(dest);
        ql_report(display_name, "The QuillVille Runtime address is not valid.");
        return QL_BOOTSTRAP_REPORTED;
    }
    /* Never serve a stale cached object for this URL. */
    DeleteUrlCacheEntryW(wurl);

    QlProgress progress;
    ZeroMemory(&progress, sizeof(progress));
    if (ql_progress_create(&progress, display_name) != 0) {
        /* No UI -- fall back to a quiet download so we still self-heal. */
    }

    QlCallback cb;
    cb.iface.lpVtbl = &g_cb_vtbl;
    cb.ref = 1;
    cb.progress = &progress;
    cb.started = GetTickCount64();

    HRESULT hr = URLDownloadToFileW(NULL, wurl, dest, 0, &cb.iface);
    int cancelled = progress.cancelled != 0;
    ql_progress_destroy(&progress);
    if (FAILED(hr)) {
        DeleteFileW(dest); /* a partial download is not left behind */
        if (cancelled) return 1; /* the person said stop: no second dialog */
        ql_report(display_name,
            "The QuillVille Runtime could not be downloaded. Please check your "
            "internet connection and try again, or install the runtime manually "
            "from the QuillVille releases page.");
        return QL_BOOTSTRAP_REPORTED;
    }

    /* 2b. Verify. The handle is held (read-shared only) until the installer has
     * started, so the file cannot be rewritten, renamed or deleted between the
     * check and the run. */
    HANDLE lock = CreateFileW(dest, GENERIC_READ, FILE_SHARE_READ, NULL,
                              OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, NULL);
    char hex[65] = {0};
    int verified = 0;
    if (lock != INVALID_HANDLE_VALUE) {
        if (ql_sha256_of_handle(lock, hex) && ql_digest_in_list(allowed_sha256, hex)) {
            verified = 1;
        } else if (ql_signed_by(dest, publisher)) {
            verified = 1;
        }
    }
    if (!verified) {
        if (lock != INVALID_HANDLE_VALUE) CloseHandle(lock);
        DeleteFileW(dest);
        ql_report(display_name,
            "The QuillVille Runtime was downloaded, but it did not match the "
            "checksum or signature this app expects, so it was deleted and NOT "
            "run. Install the runtime from the QuillVille releases page.");
        return QL_BOOTSTRAP_REPORTED;
    }

    /* 3. Run the installer and wait. Inno shows its own accessible progress. */
    SHELLEXECUTEINFOW sei;
    ZeroMemory(&sei, sizeof(sei));
    sei.cbSize = sizeof(sei);
    sei.fMask = SEE_MASK_NOCLOSEPROCESS;
    sei.lpVerb = L"open";
    sei.lpFile = dest;
    sei.nShow = SW_SHOWNORMAL;
    if (!ShellExecuteExW(&sei) || !sei.hProcess) {
        CloseHandle(lock);
        DeleteFileW(dest); /* the installer could not run: do not leave it behind */
        ql_report(display_name,
            "The QuillVille Runtime was downloaded but its installer could not "
            "be started. Please try again, or install the runtime manually "
            "from the QuillVille releases page.");
        return QL_BOOTSTRAP_REPORTED;
    }
    WaitForSingleObject(sei.hProcess, INFINITE);
    DWORD code = 1;
    GetExitCodeProcess(sei.hProcess, &code);
    CloseHandle(sei.hProcess);
    CloseHandle(lock);
    DeleteFileW(dest);

    /* 0 == Inno "success". The caller re-resolves the runtime regardless. */
    return (code == 0) ? 0 : 1;
}

#endif /* _WIN32 */
