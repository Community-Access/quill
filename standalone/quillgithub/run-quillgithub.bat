@echo off
rem QUILL GitHub, from this checkout rather than from an installed build.
rem
rem A shim over scripts\run_app.cmd, which finds a Python that can import wx
rem (so a stray or empty venv is skipped) and sets the dev-build flags for
rem every app.
setlocal EnableExtensions
set "QUILL_RUN_MODULE=quill.apps.quillgithub"
set "QUILL_RUN_TAG=run-quillgithub"
call "%~dp0..\..\scripts\run_app.cmd" %*
exit /b %ERRORLEVEL%
