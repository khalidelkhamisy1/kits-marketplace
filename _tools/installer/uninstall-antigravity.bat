@echo off
rem Removes the kits plugins from Antigravity. Other plugins stay.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" -Tool antigravity -Uninstall %*
