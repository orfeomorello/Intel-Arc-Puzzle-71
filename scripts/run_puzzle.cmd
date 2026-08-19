@echo off
REM Wrapper so you do not need to change PowerShell execution policy.
cd /d "%~dp0.."
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_puzzle.ps1" %*
