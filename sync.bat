@echo off
chcp 65001 >nul
echo ========================================
echo   Douyin Gallery Sync to GitHub Pages
echo ========================================
echo.

cd /d "%~dp0"

echo [1/4] Regenerating index.html...
python generate_gallery.py
if %errorlevel% neq 0 (
    echo ERROR: Failed to generate HTML. Check Python installation.
    pause
    exit /b 1
)
echo.

echo [2/4] Staging files...
git add -A
echo.

echo [3/4] Committing...
for /f "delims=" %%i in ('powershell -Command "Get-Date -Format 'yyyy-MM-dd HH:mm'"') do set DATETIME=%%i
git commit -m "update gallery - %DATETIME%"
echo.

echo [4/4] Pushing to GitHub...
git push origin main
if %errorlevel% neq 0 (
    echo.
    echo ERROR: Push failed. Check your network or GitHub credentials.
    pause
    exit /b 1
)

echo.
echo ========================================
echo   Sync complete!
echo   GitHub Pages will update in 1-2 min.
echo ========================================
pause
