@echo off
REM PostgreSQL Restore Batch File
REM Usage: restore.bat [db_config] [backup_file]

set DB_CONFIG=%1
set BACKUP_FILE=%2

if "%DB_CONFIG%"=="" set DB_CONFIG=db_config.json
if "%BACKUP_FILE%"=="" (
    echo Error: Backup file not specified
    echo Usage: restore.bat [db_config] [backup_file]
    pause
    exit /b 1
)

echo Starting PostgreSQL restore...
echo DB Config: %DB_CONFIG%
echo Backup File: %BACKUP_FILE%

python psqlback.py restore -d %DB_CONFIG% -f %BACKUP_FILE%

if %ERRORLEVEL% EQU 0 (
    echo Restore completed successfully!
) else (
    echo Restore failed with error code %ERRORLEVEL%
    pause
)
