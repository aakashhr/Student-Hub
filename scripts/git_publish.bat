@echo off
REM Commits every file and pushes to https://github.com/27sarvamb-ai/student-record-management-system
cd /d "%~dp0.."
set GIT="C:\Program Files\Git\cmd\git.exe"
if not exist %GIT% set GIT=git
set MSG=StudentHub: Student Record Management System with data structures
if exist .git set MSG=Update StudentHub
if not exist .git %GIT% init -b main
%GIT% add -A
%GIT% commit -m "%MSG%" -m "Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>" -m "Claude-Session: https://claude.ai/code/session_01KwtYjzkrZ8zUaz7DBfYTDr"
%GIT% branch -M main
%GIT% remote remove origin 2>nul
%GIT% remote add origin https://github.com/27sarvamb-ai/student-record-management-system.git
%GIT% push -u origin main
echo.
echo Done. Open https://github.com/27sarvamb-ai/student-record-management-system
