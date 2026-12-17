# Exercise the normal first-run question without typing into the desktop.
param(
    [Parameter(Mandatory)][System.Diagnostics.Process]$Capture,
    [switch]$FirstRun
)
$ErrorActionPreference = 'Stop'
if (-not ('CaptureSmoke.Native' -as [type])) {
    Add-Type -Namespace CaptureSmoke -Name Native -MemberDefinition @'
        [System.Runtime.InteropServices.DllImport("user32.dll")]
        public static extern IntPtr GetLastActivePopup(IntPtr hwnd);
        [System.Runtime.InteropServices.DllImport("user32.dll", CharSet=System.Runtime.InteropServices.CharSet.Unicode)]
        public static extern int GetWindowText(IntPtr hwnd, System.Text.StringBuilder text, int length);
        [System.Runtime.InteropServices.DllImport("user32.dll")]
        public static extern bool IsWindowEnabled(IntPtr hwnd);
        [System.Runtime.InteropServices.DllImport("user32.dll")]
        public static extern bool PostMessage(IntPtr hwnd, uint msg, IntPtr wParam, IntPtr lParam);
'@
}
$deadline = [DateTime]::UtcNow.AddSeconds(60)
$declined = -not $FirstRun
do {
    Start-Sleep -Milliseconds 200
    $Capture.Refresh()
    if ($Capture.HasExited) { throw "Capture exited during startup (code $($Capture.ExitCode))." }
    if ($Capture.MainWindowHandle -eq [IntPtr]::Zero) { continue }
    $window = $Capture.MainWindowHandle
    if (-not $declined) {
        $prompt = [CaptureSmoke.Native]::GetLastActivePopup($window)
        $title = [Text.StringBuilder]::new(128)
        $null = [CaptureSmoke.Native]::GetWindowText($prompt, $title, $title.Capacity)
        if ($title.ToString() -eq 'Guided Setup') {
            # wxMSW uses a native Task Dialog. TDM_CLICK_BUTTON with IDNO
            # addresses this process's owned modal without changing foreground.
            $declined = [CaptureSmoke.Native]::PostMessage($prompt, 0x466, 7, 0)
        }
    } elseif ($Capture.MainWindowTitle -eq 'QUILL Capture' -and [CaptureSmoke.Native]::IsWindowEnabled($window)) {
        if (-not $Capture.CloseMainWindow() -or -not $Capture.WaitForExit(15000) -or $Capture.ExitCode) {
            throw "Capture did not exit cleanly (PID $($Capture.Id))."
        }
        return
    }
} while ([DateTime]::UtcNow -lt $deadline)
throw "Capture startup timed out (window '$($Capture.MainWindowTitle)', Guided Setup declined: $declined)."
