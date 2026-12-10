@echo off
rem Start QUILL Capture from this checkout, not from an installed copy.
setlocal EnableExtensions DisableDelayedExpansion
set "QUILL_RUN_MODULE=standalone.capture.launcher"
set "QUILL_RUN_TAG=run-quill-capture"
set "QUILL_DEV_BUILD=1"
if not defined QUILL_DATA_DIR set "QUILL_DATA_DIR=%USERPROFILE%\quill-capture-dev-data"
rem Source testing must not install packages or download components implicitly.
set "QUILL_NO_AUTO_DEPS=1"
if /i "%~1"=="--check" set "QUILL_RUN_MODULE=standalone.capture.source_check"
call "%~dp0scripts\run_app.cmd" %*
exit /b %ERRORLEVEL%
