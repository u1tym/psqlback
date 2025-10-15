@echo off
REM PostgreSQL Backup Batch File
REM Usage: backup.bat [db_config] [backup_config]

set DB_CONFIG=%1
set BACKUP_CONFIG=%2

if "%DB_CONFIG%"=="" set DB_CONFIG=db_config.json
if "%BACKUP_CONFIG%"=="" set BACKUP_CONFIG=backup_config.json

echo Starting PostgreSQL backup...
echo DB Config: %DB_CONFIG%
echo Backup Config: %BACKUP_CONFIG%

python psqlback.py backup -d %DB_CONFIG% -b %BACKUP_CONFIG%

if %ERRORLEVEL% EQU 0 (
    echo Backup completed successfully!
) else (
    echo Backup failed with error code %ERRORLEVEL%
    pause
)
