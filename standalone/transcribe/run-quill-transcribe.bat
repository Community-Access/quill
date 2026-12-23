@echo off
rem QUILL Transcribe, from this checkout rather than from an installed build.
rem
rem A shim over scripts\run_app.cmd, which finds a Python that can import wx
rem (so a stray or empty venv is skipped) and sets the dev-build flags for
rem every app.
setlocal EnableExtensions
set "QUILL_RUN_MODULE=quill.apps.transcribe"
set "QUILL_RUN_TAG=run-quill-transcribe"
call "%~dp0..\..\scripts\run_app.cmd" %*
exit /b %ERRORLEVEL%
