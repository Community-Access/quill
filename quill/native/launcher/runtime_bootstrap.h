/*
 * QuillVille runtime bootstrap -- self-healing first-run install.
 *
 * When the launcher finds no runtime (neither the shared QuillVille runtime nor
 * a private one beside it), instead of just erroring it can offer to download
 * and install the shared runtime once. Every QuillVille app after that starts
 * instantly. The download shows an accessible progress dialog (a real Win32
 * progress bar, whose value is exposed to screen readers via MSAA, plus a
 * status line and a live percentage in the window title).
 *
 * Windows-only. On other platforms this is a no-op returning nonzero.
 */
#ifndef QL_RUNTIME_BOOTSTRAP_H
#define QL_RUNTIME_BOOTSTRAP_H

/*
 * Offer to download + install the shared QuillVille runtime.
 *
 *   display_name  user-facing product name for the prompts (e.g. "Quill Radio")
 *   runtime_url   HTTPS URL of the QuillVille Runtime installer (a GitHub
 *                 release asset). Redirects are followed.
 *
 * Returns 0 if the runtime was installed and the installer reported success
 * (the caller should then re-resolve the runtime). Returns nonzero if the user
 * declined, the download failed, or the install failed.
 *
 * Returns QL_BOOTSTRAP_REPORTED when it failed AFTER telling the person why in
 * a dialog of its own (download or launch of the installer failed). The caller
 * must then exit without a second dialog: two boxes for one failure is what a
 * screen-reader user has to dismiss twice. Any other nonzero value is a silent
 * failure (declined, no URL) the caller still has to explain.
 * Whatever it downloaded is deleted on every failure path.
 *
 * VERIFICATION (#2310). The installer is the code-execution root of every
 * QuillVille app, so it is run only if (a) its SHA-256 is one of
 * `allowed_sha256` (hex digests separated by ';' or ','; one per runtime slot),
 * or (b) it carries a valid Authenticode signature whose signer is `publisher`.
 * With neither configured nothing is downloaded and the person is told to
 * reinstall (fail closed). The file is saved under a unique name in a per-user
 * folder and held open read-only from the check until the installer starts.
 * Close, Escape and the Cancel button abort the transfer; it also stops after
 * thirty minutes.
 */
#define QL_BOOTSTRAP_REPORTED 2

int ql_bootstrap_runtime(const char *display_name, const char *runtime_url,
                         const char *allowed_sha256, const char *publisher);

#endif /* QL_RUNTIME_BOOTSTRAP_H */
