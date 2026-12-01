@echo off
rem Removes the kits plugins from Claude Code and deletes their folder.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" -Uninstall %*
