# Stage the media tools an app declares into the shared QuillVille Runtime.
#
# WHY THIS IS NOT IN build_runtime.ps1
# ------------------------------------
# It used to be, and that put ffmpeg + ffprobe + libmpv -- 304 MB, 41% of the
# runtime -- into every app that installs the runtime, including the four that
# never call them. Quill Weather's installer was 191 MB to read out a forecast.
#
# The 2026-07-20 runtime/component plan (S2) puts the media tools beside the
# runtime, not inside it, and the app layer already declares who needs what:
#   quill.apps.radio / .studio REQUIRED_COMPONENTS = ("ffmpeg", "mpv")
#   quill.apps.podcasts                             = ("ffmpeg",)
#   weather, inkwell, beacon, social, converter, player: nothing.
# So each media app's own build_release.ps1 stages exactly what it declares,
# after the shared runtime is built. An app that declares nothing calls nothing
# and ships a runtime 304 MB lighter -- with no per-app opt-out list to keep in
# step, because staging is opt-IN.
#
# The apps that DO need the tools are no bigger than before and keep working
# offline the moment their installer finishes: the tools are still inside the
# installer payload, just contributed by the app rather than by the runtime.
# They land in the runtime's tools\ directory, which is exactly where
# quill.core.speech.ffmpeg.ffmpeg_search_dirs and mpv_engine.find_libmpv
# already look (via QUILL_APP_ROOT), so no runtime code changes at all.
#
# This mirrors how the OptiLab Core adapter is already staged into the shared
# runtime by the app build script rather than by the runtime build.
#
# SECURITY: both directories are copied verbatim into a shipped artifact, so
# they must be vetted staging directories passed explicitly by the caller.
# Neither this script nor build_runtime.ps1 will resolve ffmpeg from the
# builder's PATH or libmpv from the user-writable
# %APPDATA%\Quill\engine-packs\mpv: either could be poisoned by a stale or
# malicious local file and would then be planted, unverified, into the runtime
# every QuillVille app on the machine shares.

function Remove-QuillStagedTree {
    # Remove-Item -Recurse on a deep node_modules tree fails at random with "The
    # directory is not empty": Windows deletes asynchronously, and an indexer or
    # virus scanner holding a folder for a moment leaves it behind. Restaging an
    # existing runtime (stage_runtime_tools.ps1) hit it on every run, at a
    # different folder each time, and retrying Remove-Item alone did not clear
    # it. rd /s /q does, so it follows each failed pass.
    param([Parameter(Mandatory = $true)][string]$Path)
    for ($attempt = 1; $attempt -le 5; $attempt++) {
        if (-not (Test-Path -LiteralPath $Path)) { return }
        Remove-Item -LiteralPath $Path -Recurse -Force -ErrorAction SilentlyContinue
        if (-not (Test-Path -LiteralPath $Path)) { return }
        & cmd.exe /d /c "rd /s /q `"$Path`"" 2>$null
        if (-not (Test-Path -LiteralPath $Path)) { return }
        Start-Sleep -Milliseconds (250 * $attempt)
    }
    throw "Could not remove the old staged copy at '$Path' -- close anything using it and retry."
}

function Stage-QuillMediaTools {
    [CmdletBinding()]
    param(
        # The built shared runtime (dist\QuillVilleRuntime) to stage into.
        [Parameter(Mandatory = $true)][string]$RuntimeDist,
        # A vetted directory holding ffmpeg.exe (and optionally ffprobe.exe).
        [string]$FfmpegDir = "",
        # A vetted directory holding libmpv-2.dll. Omit for apps that declare
        # only ffmpeg (Cast) -- 110 MB they have no use for. Radio and Studio
        # both declare mpv: Radio as its playback engine, Studio for the
        # player preview its build has always bundled.
        [string]$LibmpvDir = "",
        # A vetted directory holding deno.exe and DENO-LICENSE.txt
        # (scripts\fetch_build_deps.py --only deno). yt-dlp's JavaScript runtime
        # for YouTube's challenges; staged by the app that plays YouTube
        # (Radio), found by quill.core.js_runtime.find_deno.
        [string]$DenoDir = "",
        # A vetted directory holding runtime.node and COPILOT-CLI-LICENSE.txt
        # (scripts\fetch_build_deps.py --only copilot). The SDK 2 native runtime
        # library is staged in every shared runtime, without any CLI wrapper or
        # executable.
        [string]$CopilotDir = "",
        # A vetted directory holding codex-app-server.exe, its code-mode helper
        # codex-code-mode-host.exe, CODEX-LICENSE.txt and
        # CODEX-NOTICE.txt (scripts\fetch_build_deps.py --only codex). OpenAI's
        # Codex app-server, found by quill.core.ai.codex_binary; staged by
        # build_runtime.ps1 into every shared runtime, unmodified.
        [string]$CodexDir = "",
        # IntelliSense layer 4 (docs\design\intellisense.md), staged by
        # build_runtime.ps1 into every shared runtime from the pinned cache
        # (scripts\fetch_build_deps.py --only nodejs --only language-servers
        # --only ripgrep): node.exe with NODE-LICENSE.txt; the language servers
        # (node_modules from a lockfile, each package's licence inside it, and
        # LANGUAGE-SERVERS-LICENSES.txt); rg.exe with its three licence files.
        [string]$NodeDir = "",
        [string]$LanguageServersDir = "",
        [string]$RipgrepDir = "",
        # A vetted WordPress Playground bundle (scripts\fetch_build_deps.py
        # --only wp-playground-cli): pinned CLI, PHP.wasm, WordPress core and
        # each npm package's licence. The WordPress Workbench runs it locally.
        [string]$WpPlaygroundDir = ""
    )

    if (-not (Test-Path (Join-Path $RuntimeDist "QuillVilleRuntime.exe"))) {
        throw "Stage-QuillMediaTools: '$RuntimeDist' is not a built shared runtime."
    }

    if ($FfmpegDir) {
        $source = Join-Path $FfmpegDir "ffmpeg.exe"
        if (-not (Test-Path $source)) {
            throw "ffmpeg.exe not found in -FfmpegDir '$FfmpegDir'."
        }
        $target = Join-Path $RuntimeDist "tools\ffmpeg"
        New-Item -ItemType Directory -Force $target | Out-Null
        Copy-Item $source $target -Force
        # ffprobe is NOT optional dead weight: it reads M4B/M4A chapter marks
        # for audiobooks and measures track durations. Dropping it breaks
        # chaptered audiobooks in Cast and Studio.
        $ffprobe = Join-Path $FfmpegDir "ffprobe.exe"
        if (Test-Path $ffprobe) { Copy-Item $ffprobe $target -Force }
        # This FFmpeg build is GPLv3: its licence and source offer ship beside
        # it, as mpv's do. One copy lives in the package (quill\data\notices\
        # ffmpeg), which QUILL's own on-demand install writes out as well,
        # because the pinned zip's own copies are not extracted.
        $notices = Join-Path $PSScriptRoot "..\quill\data\notices\ffmpeg"
        $noticeFiles = @(Get-ChildItem $notices -File -Filter *.txt -ErrorAction SilentlyContinue)
        if ($noticeFiles.Count -lt 2) {
            throw "FFmpeg licence notices not found in '$notices' -- FFmpeg ships with its licence."
        }
        $noticeFiles | ForEach-Object { Copy-Item $_.FullName $target -Force }
        Write-Host "Staged ffmpeg and its licence notices into the shared runtime."
    }

    if ($LibmpvDir) {
        $source = Join-Path $LibmpvDir "libmpv-2.dll"
        if (-not (Test-Path $source)) {
            throw "libmpv-2.dll not found in -LibmpvDir '$LibmpvDir'."
        }
        $target = Join-Path $RuntimeDist "tools\mpv"
        New-Item -ItemType Directory -Force $target | Out-Null
        Copy-Item $source $target -Force
        # mpv is LGPL/GPL: its licence and source-offer texts ship beside it.
        Get-ChildItem $LibmpvDir -File -Filter *.txt -ErrorAction SilentlyContinue |
            ForEach-Object { Copy-Item $_.FullName $target -Force }
        Write-Host "Staged libmpv into the shared runtime."
    }

    if ($DenoDir) {
        $source = Join-Path $DenoDir "deno.exe"
        if (-not (Test-Path $source)) {
            throw "deno.exe not found in -DenoDir '$DenoDir'."
        }
        $license = Join-Path $DenoDir "DENO-LICENSE.txt"
        if (-not (Test-Path $license)) {
            throw "DENO-LICENSE.txt not found in -DenoDir '$DenoDir' -- deno ships with its licence."
        }
        $target = Join-Path $RuntimeDist "tools\deno"
        New-Item -ItemType Directory -Force $target | Out-Null
        Copy-Item $source $target -Force
        Copy-Item $license $target -Force
        Write-Host "Staged deno into the shared runtime."
    }

    # The two AI engines, each with the licence files that must ride with it.
    # Every named file is required, so a stage missing its licence fails here
    # rather than shipping an incomplete runtime. Copilot is only the SDK's
    # pinned native runtime library; Codex remains its named files.
    $engines = @(
        @{ Dir = $CopilotDir; Name = "copilot"; Copy = "files"; Files = @(
            "runtime.node", "COPILOT-CLI-LICENSE.txt") },
        @{ Dir = $CodexDir; Name = "codex"; Copy = "files"; Files = @(
            "codex-app-server.exe", "codex-code-mode-host.exe", "CODEX-LICENSE.txt",
            "CODEX-NOTICE.txt") },
        @{ Dir = $NodeDir; Name = "nodejs"; Copy = "files"; Files = @(
            "node.exe", "NODE-LICENSE.txt") },
        @{ Dir = $LanguageServersDir; Name = "language-servers"; Copy = "tree"; Files = @(
            "package.json", "package-lock.json", "LANGUAGE-SERVERS-LICENSES.txt") },
        @{ Dir = $RipgrepDir; Name = "ripgrep"; Copy = "files"; Files = @(
            "rg.exe", "COPYING", "LICENSE-MIT", "UNLICENSE") },
        @{ Dir = $WpPlaygroundDir; Name = "wp-playground-cli"; Copy = "tree"; Files = @(
            "package.json", "package-lock.json", "PLAYGROUND-LICENSES.txt", ".quill-playground-pruned-v1",
            "node_modules\@wp-playground\cli\wp-playground.js",
            "node_modules\@wp-playground\cli\sqlite-database-integration.zip",
            "node_modules\@php-wasm\node-8-3\package.json",
            "wordpress-7.1.4.zip") }
    )
    foreach ($engine in $engines) {
        if (-not $engine.Dir) { continue }
        foreach ($file in $engine.Files) {
            if (-not (Test-Path -LiteralPath (Join-Path $engine.Dir $file))) {
                throw "$file not found in the $($engine.Name) directory '$($engine.Dir)' -- it ships with its licence."
            }
        }
        $target = Join-Path $RuntimeDist "tools\$($engine.Name)"
        if ($engine.Copy -eq "tree") {
            if (Test-Path -LiteralPath $target) { Remove-QuillStagedTree $target }
            New-Item -ItemType Directory -Force $target | Out-Null
            # -Force so the dot-named marker is listed and copied too.
            Get-ChildItem -LiteralPath $engine.Dir -Force |
                ForEach-Object { Copy-Item -LiteralPath $_.FullName $target -Recurse -Force }
        } else {
            New-Item -ItemType Directory -Force $target | Out-Null
            foreach ($file in $engine.Files) {
                Copy-Item -LiteralPath (Join-Path $engine.Dir $file) $target -Force
            }
        }
        Write-Host "Staged $($engine.Name) into the shared runtime."
    }
}
