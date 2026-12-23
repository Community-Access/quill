@echo off
rem Audio Studio (safe mode), from this checkout rather than from an installed build.
rem
rem A shim over scripts\run_app.cmd, which finds a Python that can import wx
rem (so a stray or empty venv is skipped) and sets the dev-build flags for
rem every app.
setlocal EnableExtensions
set "QUILL_RUN_MODULE=quill.apps.studio"
set "QUILL_RUN_TAG=run-quill-studio-safe-mode"
call "%~dp0..\..\scripts\run_app.cmd" --safe-mode %*
exit /b %ERRORLEVEL%
