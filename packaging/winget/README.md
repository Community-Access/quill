# WinGet packaging drafts

These are local, reviewable manifest drafts and templates for QUILL's Windows
app family. They are **not** submitted to `microsoft/winget-pkgs` yet. The
draft manifest sets target every app with a published Stable Setup asset, as
checked on 2026-12-25:

| Package | Version | Release tag |
| --- | --- | --- |
| `CommunityAccess.QuillLite` | 1.1.2 | `quill-lite-v1.1.2` |
| `CommunityAccess.QuillRadio` | 3.0.4 | `quill-radio-v3.0.4` |
| `CommunityAccess.QuillWeather` | 3.2.1 | `quill-weather-v3.2.1-build.2` |
| `CommunityAccess.QuillVille` | 1.0.0 | `quill-quillville-v1.0.0-build.3` |
| `CommunityAccess.QuillScan` | 1.2.0 | `quill-quillscan-v1.2.0-build.1` |
| `CommunityAccess.PerspectiveMeetings` | 2.1.2 | `v2.1.2` in `Community-Access/perspective-meetings-windows` |

Every set passed `winget validate` with WinGet 1.30.320 on 2026-12-25. Their
package IDs are proposals and must be approved before the first public
contribution.

The mirrored `drafts/manifests/c/CommunityAccess/...` folders are shaped like
the official repository so `winget validate --manifest <version-folder>` can
validate each set. Each package has the required version, default-locale, and
installer files. The shared `templates/` files are the commented source for
future release generation; never hand-edit a draft, regenerate it:

```powershell
python -m scripts.winget.prepare --tag quill-radio-v3.0.4
python -m scripts.winget.prepare --app perspectivemeetings --tag v2.1.2
```

`--app` is needed only for an app released from its own repository: its tag,
`v2.1.2`, would otherwise read as one of QUILL's.

Choices the generator enforces:

- Install only the signed, version-specific Inno Setup installer; never a
  portable ZIP, beta build, or moving runtime installer.
- Match the installed Apps & Features entry: its display name, its publisher,
  and its uninstall key as `ProductCode`. The key is the .iss `AppId` with
  Inno's brace escaping applied, so the shared-runtime apps' key ends `}}_is1`.
- Mark self-updating packages `RequireExplicitUpgrade: true` so
  `winget upgrade --all` does not compete with the in-app updater.
- Quote free text that YAML would misread (a description with a colon).
- Keep any GitHub credential out of this repository. The protected release
  workflow and public submission steps are tracked in
  [the WinGet deployment guide](../../docs/planning/winget.md).

## Local validation

On a Windows development machine with the WinGet client installed, validate
every draft set:

```powershell
Get-ChildItem .\packaging\winget\drafts\manifests\c\CommunityAccess\*\* -Directory |
    ForEach-Object { winget validate --manifest $_.FullName }
```

Do not use `winget install --manifest` on the everyday development PC. Install,
upgrade and uninstall tests belong in Windows Sandbox: `sandbox/` holds a
ready-to-use `winget-test.wsb`, the in-Sandbox test script, and
`start-sandbox-test.ps1`, which opens it and leaves plain-text results in
`build\winget-sandbox`.
