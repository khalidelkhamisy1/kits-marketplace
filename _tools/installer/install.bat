@echo off
rem Kits plugins installer for Claude Code. Runs install.ps1 for this run only, without changing the PowerShell policy.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1" %*
