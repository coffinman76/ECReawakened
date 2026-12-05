@echo off
rem FF7EC offline account editor. Put this file and the editor folder in the server folder (next to launcher.py).
cd /d "%~dp0"
if exist "%~dp0editor\editor.py" (set "ED=%~dp0editor\editor.py") else (set "ED=%~dp0editor.py")
if exist "%~dp0python\python.exe" (set "PY=%~dp0python\python.exe") else if exist "%~dp0..\python\python.exe" (set "PY=%~dp0..\python\python.exe") else (set "PY=python")
"%PY%" "%ED%"
if errorlevel 1 pause