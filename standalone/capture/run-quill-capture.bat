@echo off
rem Same entry point from the app's folder. Do not depend on the current directory.
setlocal EnableExtensions DisableDelayedExpansion
call "%~dp0..\..\run-quill-capture.bat" %*
exit /b %ERRORLEVEL%
