@echo off
rem Kits plugins installer for Antigravity. Runs install.ps1 for this run only, without changing the PowerShell policy.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" -Tool antigravity %*
