@echo off
pushd "%~dp0"
if exist ".runtime\python.exe" (
    ".runtime\python.exe" -X utf8 -m budget_app %*
) else (
    python -X utf8 -m budget_app %*
)
set "result=%errorlevel%"
popd
exit /b %result%
