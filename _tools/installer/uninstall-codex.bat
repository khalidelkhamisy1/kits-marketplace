@echo off
rem Removes the kits plugins from Codex and deletes their folder.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" -Tool codex -Uninstall %*
