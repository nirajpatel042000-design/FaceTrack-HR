@echo off
REM ============================================
REM FaceTrack-HR Database Backup Script
REM ============================================
REM Usage: backup.bat
REM Requires: mysqldump in PATH or MYSQL_HOME set
REM ============================================

setlocal enabledelayedexpansion

REM ---- Configuration ----
set DB_USER=root
set DB_PASS=
set DB_HOST=localhost
set DB_PORT=3306
set DB_NAME=facetrack_hr
set BACKUP_DIR=backups

REM ---- Date/Time stamp ----
for /f "tokens=2 delims==" %%I in ('wmic os get localdatetime /value') do set DT=%%I
set TIMESTAMP=%DT:~0,4%-%DT:~4,2%-%DT:~6,2%_%DT:~8,2%_%DT:~10,2%
set BACKUP_FILE=%BACKUP_DIR%\facetrack_hr_%TIMESTAMP%.sql

REM ---- Create backup directory ----
if not exist "%BACKUP_DIR%" mkdir "%BACKUP_DIR%"

REM ---- Run mysqldump ----
echo [%DATE% %TIME%] Starting database backup...
echo   Database: %DB_NAME%@%DB_HOST%:%DB_PORT%
echo   Output:   %BACKUP_FILE%

mysqldump ^
    --user=%DB_USER% ^
    --password=%DB_PASS% ^
    --host=%DB_HOST% ^
    --port=%DB_PORT% ^
    --routines ^
    --triggers ^
    --single-transaction ^
    %DB_NAME% > "%BACKUP_FILE%"

if %ERRORLEVEL% EQU 0 (
    echo [%DATE% %TIME%] Backup completed successfully.
    echo   File size: %~z1 bytes
) else (
    echo [%DATE% %TIME%] Backup FAILED with error code %ERRORLEVEL%.
    echo   Check that mysqldump is installed and database credentials are correct.
)

echo.
echo Backups stored in: %BACKUP_DIR%
echo Latest backup: %BACKUP_FILE%
endlocal

