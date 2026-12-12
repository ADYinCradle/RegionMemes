@echo off
setlocal
pushd "%~dp0.."
powershell.exe -NoProfile -File ".\dev.ps1" -p beatjapboss -Ptrial runTrialClient
set "rc=%errorlevel%"
popd
if not "%rc%"=="0" pause
exit /b %rc%
