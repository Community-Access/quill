@echo off
setlocal
if exist "%~dp0.venv\Scripts\python.exe" (
  set "PY=%~dp0.venv\Scripts\python.exe"
) else if exist "%~dp0..\..\.venv\Scripts\python.exe" (
  set "PY=%~dp0..\..\.venv\Scripts\python.exe"
) else (
  set "PY=python"
)
"%PY%" -m quill.apps.quillgithub %*
