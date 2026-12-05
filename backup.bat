@echo off
REM ============================================
REM FaceTrack-HR MySQL backup script
REM ============================================
REM Reads the same DB_* variables used by the application:
REM   DB_USERNAME, DB_PASSWORD, DB_HOST, DB_PORT, DB_NAME
REM Requires mysqldump on PATH (or MYSQL_HOME\bin on PATH).
REM ============================================

setlocal enabledelayedexpansion

if "%DB_USERNAME%"=="" set "DB_USER=root"
if not "%DB_USERNAME%"=="" set "DB_USER=%DB_USERNAME%"
if "%DB_HOST%"=="" set "DB_HOST=localhost"
if "%DB_PORT%"=="" set "DB_PORT=3306"
if "%DB_NAME%"=="" set "DB_NAME=facetrack"
set "BACKUP_DIR=backups"

for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value') do set "DT=%%I"
set "TIMESTAMP=%DT:~0,4%-%DT:~4,2%-%DT:~6,2%_%DT:~8,2%-%DT:~10,2%-%DT:~12,2%"
set "BACKUP_FILE=%BACKUP_DIR%\%DB_NAME%_%TIMESTAMP%.sql"

if not exist "%BACKUP_DIR%" mkdir "%BACKUP_DIR%"

echo [%DATE% %TIME%] Starting database backup...
echo   Database: %DB_NAME%@%DB_HOST%:%DB_PORT%
echo   Output:   %BACKUP_FILE%

if "%DB_PASSWORD%"=="" (
    mysqldump --user=%DB_USER% --host=%DB_HOST% --port=%DB_PORT% --routines --triggers --single-transaction --result-file="%BACKUP_FILE%" %DB_NAME%
) else (
    mysqldump --user=%DB_USER% --password=%DB_PASSWORD% --host=%DB_HOST% --port=%DB_PORT% --routines --triggers --single-transaction --result-file="%BACKUP_FILE%" %DB_NAME%
)

if %ERRORLEVEL% EQU 0 (
    echo [%DATE% %TIME%] Backup completed successfully.
    for %%A in ("%BACKUP_FILE%") do echo   File size: %%~zA bytes
) else (
    echo [%DATE% %TIME%] Backup FAILED with error code %ERRORLEVEL%.
    echo   Check that mysqldump is installed and the DB_* variables are correct.
    exit /b %ERRORLEVEL%
)

echo.
echo Backups stored in: %BACKUP_DIR%
echo Latest backup: %BACKUP_FILE%
endlocal
