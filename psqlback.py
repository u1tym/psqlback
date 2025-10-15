#!/usr/bin/env python3
"""
PostgreSQL Backup and Restore Tool

This tool provides backup and restore functionality for PostgreSQL databases.
It supports both custom format and SQL format backups with compression.
"""

import argparse
import json
import logging
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path
from typing import Dict, List, Optional, Tuple


class PostgreSQLBackup:
    """PostgreSQL backup and restore utility class."""

    def __init__(self, db_config_path: str, backup_config_path: str):
        """
        Initialize the backup utility.

        Args:
            db_config_path: Path to database configuration file
            backup_config_path: Path to backup configuration file
        """
        self.db_config = self._load_config(db_config_path)
        self.backup_config = self._load_config(backup_config_path)
        self._setup_logging()

    def _load_config(self, config_path: str) -> Dict:
        """
        Load configuration from JSON file.

        Args:
            config_path: Path to configuration file

        Returns:
            Configuration dictionary

        Raises:
            FileNotFoundError: If config file doesn't exist
            json.JSONDecodeError: If config file is invalid JSON
        """
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except FileNotFoundError:
            raise FileNotFoundError(f"Configuration file not found: {config_path}")
        except json.JSONDecodeError as e:
            raise json.JSONDecodeError(f"Invalid JSON in {config_path}: {e}")

    def _setup_logging(self) -> None:
        """Setup logging configuration."""
        log_format = '%(asctime)s - %(levelname)s - %(message)s'
        logging.basicConfig(
            level=logging.INFO,
            format=log_format,
            handlers=[
                logging.StreamHandler(sys.stdout),
                logging.FileHandler('psqlback.log', encoding='utf-8')
            ]
        )
        self.logger = logging.getLogger(__name__)

    def _get_tool_path(self, tool_name: str) -> str:
        """
        Get full path to PostgreSQL tool.

        Args:
            tool_name: Name of the tool (pg_dump, pg_restore, psql)

        Returns:
            Full path to the tool
        """
        tools_path = self.db_config.get('postgresql_tools_path', '')
        tool_filename = self.db_config.get(f'{tool_name}_path', f'{tool_name}.exe')

        if tools_path:
            return os.path.join(tools_path, tool_filename)
        else:
            return tool_filename.replace('.exe', '')  # Remove .exe for PATH tools

    def _build_pg_dump_command(self, output_path: str, objects: List[str] = None) -> List[str]:
        """
        Build pg_dump command with appropriate options.

        Args:
            output_path: Path for backup file
            objects: List of specific tables/sequences to backup (None for all)

        Returns:
            List of command arguments
        """
        cmd = [self._get_tool_path('pg_dump')]

        # Database connection parameters
        cmd.extend([
            '-h', self.db_config['host'],
            '-p', str(self.db_config['port']),
            '-U', self.db_config['username'],
            '-d', self.db_config['database']
        ])

        # Backup format
        if self.backup_config.get('backup_format', 'custom') == 'custom':
            cmd.extend(['-Fc'])  # Custom format
        else:
            cmd.extend(['-Fp'])  # Plain SQL format

        # Schema and data options
        if not self.backup_config.get('include_schema', True):
            cmd.append('--data-only')
        elif not self.backup_config.get('include_data', True):
            cmd.append('--schema-only')

        # Specific objects (tables/sequences)
        if objects:
            for obj in objects:
                cmd.extend(['-t', obj])
        else:
            # Use configuration file settings
            tables = self.backup_config.get('tables', [])
            if tables:
                for table in tables:
                    cmd.extend(['-t', table])

            sequences = self.backup_config.get('sequences', [])
            if sequences:
                for sequence in sequences:
                    cmd.extend(['-t', sequence])

        # Output file
        cmd.extend(['-f', output_path])

        return cmd

    def _build_psql_command(self, input_file: str) -> List[str]:
        """
        Build psql command for restore.

        Args:
            input_file: Path to backup file

        Returns:
            List of command arguments
        """
        cmd = [self._get_tool_path('psql')]

        # Database connection parameters
        cmd.extend([
            '-h', self.db_config['host'],
            '-p', str(self.db_config['port']),
            '-U', self.db_config['username'],
            '-d', self.db_config['database']
        ])

        # Input file
        cmd.extend(['-f', input_file])

        return cmd

    def _build_pg_restore_command(self, input_file: str) -> List[str]:
        """
        Build pg_restore command for custom format restore.

        Args:
            input_file: Path to backup file

        Returns:
            List of command arguments
        """
        cmd = [self._get_tool_path('pg_restore')]

        # Database connection parameters
        cmd.extend([
            '-h', self.db_config['host'],
            '-p', str(self.db_config['port']),
            '-U', self.db_config['username'],
            '-d', self.db_config['database']
        ])

        # Clean and create options
        cmd.extend(['-c', '-C'])

        # Input file
        cmd.append(input_file)

        return cmd

    def _get_backup_filename(self, table_or_sequence: str = None, timestamp: str = None) -> str:
        """
        Generate backup filename with timestamp.

        Args:
            table_or_sequence: Name of table or sequence for individual files
            timestamp: Timestamp string (if None, uses current time)

        Returns:
            Backup filename
        """
        if timestamp is None:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')

        format_type = self.backup_config.get('backup_format', 'custom')
        file_naming = self.backup_config.get('file_naming', 'table_sequence')

        if table_or_sequence:
            if file_naming == 'table_sequence':
                prefix = table_or_sequence
            else:
                prefix = f"backup_{table_or_sequence}"
        else:
            prefix = "backup"

        if format_type == 'custom':
            return f"{prefix}_{timestamp}.dump"
        else:
            return f"{prefix}_{timestamp}.sql"

    def _ensure_backup_folder(self) -> None:
        """Ensure backup folder exists."""
        backup_folder = self.backup_config.get('backup_folder', './backups')
        Path(backup_folder).mkdir(parents=True, exist_ok=True)

    def backup(self) -> List[str]:
        """
        Perform database backup.

        Returns:
            List of paths to created backup files

        Raises:
            subprocess.CalledProcessError: If backup command fails
        """
        self.logger.info("Starting database backup...")

        # Ensure backup folder exists
        self._ensure_backup_folder()

        # Generate unified timestamp for all backup files
        unified_timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
        self.logger.info(f"Using unified timestamp: {unified_timestamp}")

        separate_files = self.backup_config.get('separate_files', False)
        backup_files = []

        if separate_files:
            # Backup each table and sequence individually
            tables = self.backup_config.get('tables', [])
            sequences = self.backup_config.get('sequences', [])

            if not tables and not sequences:
                self.logger.warning("No tables or sequences specified for separate backup")
                return []

            # Backup tables
            for table in tables:
                backup_file = self._backup_single_object(table, 'table', unified_timestamp)
                if backup_file:
                    backup_files.append(backup_file)

            # Backup sequences
            for sequence in sequences:
                backup_file = self._backup_single_object(sequence, 'sequence', unified_timestamp)
                if backup_file:
                    backup_files.append(backup_file)
        else:
            # Single backup file
            backup_file = self._backup_all(unified_timestamp)
            if backup_file:
                backup_files.append(backup_file)

        self.logger.info(f"Backup completed. Created {len(backup_files)} file(s)")
        return backup_files

    def _backup_single_object(self, object_name: str, object_type: str, timestamp: str) -> str:
        """
        Backup a single table or sequence.

        Args:
            object_name: Name of table or sequence
            object_type: Type of object ('table' or 'sequence')
            timestamp: Unified timestamp for filename

        Returns:
            Path to created backup file
        """
        self.logger.info(f"Backing up {object_type}: {object_name}")

        # Generate backup filename with unified timestamp
        filename = self._get_backup_filename(object_name, timestamp)
        backup_folder = self.backup_config.get('backup_folder', './backups')
        output_path = os.path.join(backup_folder, filename)

        # Build command for single object
        cmd = self._build_pg_dump_command(output_path, [object_name])

        # Set environment variable for password
        env = os.environ.copy()
        env['PGPASSWORD'] = self.db_config['password']

        self.logger.info(f"Executing backup command: {' '.join(cmd)}")

        try:
            # Execute backup command
            result = subprocess.run(
                cmd,
                env=env,
                capture_output=True,
                text=True,
                check=True
            )

            self.logger.info(f"Backup completed successfully: {output_path}")

            # Compress if using SQL format and compression is enabled
            if (self.backup_config.get('backup_format', 'custom') == 'sql' and
                self.backup_config.get('compress', True)):
                self._compress_file(output_path)
                output_path += '.gz'

            return output_path

        except subprocess.CalledProcessError as e:
            self.logger.error(f"Backup failed for {object_name}: {e.stderr}")
            return None

    def _backup_all(self, timestamp: str) -> str:
        """
        Backup all specified tables and sequences to a single file.

        Args:
            timestamp: Unified timestamp for filename

        Returns:
            Path to created backup file
        """
        self.logger.info("Backing up all objects to single file")

        # Generate backup filename with unified timestamp
        filename = self._get_backup_filename(None, timestamp)
        backup_folder = self.backup_config.get('backup_folder', './backups')
        output_path = os.path.join(backup_folder, filename)

        # Get all objects to backup
        tables = self.backup_config.get('tables', [])
        sequences = self.backup_config.get('sequences', [])
        all_objects = tables + sequences

        # Build command
        cmd = self._build_pg_dump_command(output_path, all_objects)

        # Set environment variable for password
        env = os.environ.copy()
        env['PGPASSWORD'] = self.db_config['password']

        self.logger.info(f"Executing backup command: {' '.join(cmd)}")

        try:
            # Execute backup command
            result = subprocess.run(
                cmd,
                env=env,
                capture_output=True,
                text=True,
                check=True
            )

            self.logger.info(f"Backup completed successfully: {output_path}")

            # Compress if using SQL format and compression is enabled
            if (self.backup_config.get('backup_format', 'custom') == 'sql' and
                self.backup_config.get('compress', True)):
                self._compress_file(output_path)
                output_path += '.gz'

            return output_path

        except subprocess.CalledProcessError as e:
            self.logger.error(f"Backup failed: {e.stderr}")
            return None

    def _compress_file(self, file_path: str) -> None:
        """
        Compress file using gzip.

        Args:
            file_path: Path to file to compress
        """
        try:
            subprocess.run(['gzip', file_path], check=True)
            self.logger.info(f"File compressed: {file_path}.gz")
        except subprocess.CalledProcessError as e:
            self.logger.error(f"Compression failed: {e}")
            raise

    def restore(self, backup_file_or_folder: str) -> None:
        """
        Restore database from backup file(s).

        Args:
            backup_file_or_folder: Path to backup file or folder containing backup files

        Raises:
            subprocess.CalledProcessError: If restore command fails
        """
        self.logger.info(f"Starting database restore from: {backup_file_or_folder}")

        if not os.path.exists(backup_file_or_folder):
            raise FileNotFoundError(f"Backup file or folder not found: {backup_file_or_folder}")

        # Check if it's a file or folder
        if os.path.isfile(backup_file_or_folder):
            # Single file restore
            self._restore_single_file(backup_file_or_folder)
        else:
            # Folder restore - restore all backup files in the folder
            self._restore_folder(backup_file_or_folder)

    def _restore_single_file(self, backup_file: str) -> None:
        """
        Restore from a single backup file.

        Args:
            backup_file: Path to backup file
        """
        self.logger.info(f"Restoring from single file: {backup_file}")

        # Determine restore command based on file extension
        if backup_file.endswith('.dump'):
            cmd = self._build_pg_restore_command(backup_file)
        elif backup_file.endswith('.sql') or backup_file.endswith('.sql.gz'):
            cmd = self._build_psql_command(backup_file)
        else:
            raise ValueError(f"Unsupported backup file format: {backup_file}")

        # Set environment variable for password
        env = os.environ.copy()
        env['PGPASSWORD'] = self.db_config['password']

        self.logger.info(f"Executing restore command: {' '.join(cmd)}")

        try:
            # Execute restore command
            result = subprocess.run(
                cmd,
                env=env,
                capture_output=True,
                text=True,
                check=True
            )

            self.logger.info("Restore completed successfully")

        except subprocess.CalledProcessError as e:
            self.logger.error(f"Restore failed: {e.stderr}")
            raise

    def _restore_folder(self, backup_folder: str) -> None:
        """
        Restore from all backup files in a folder.

        Args:
            backup_folder: Path to folder containing backup files
        """
        self.logger.info(f"Restoring from folder: {backup_folder}")

        # Find all backup files in the folder
        backup_files = []
        for file in os.listdir(backup_folder):
            if file.endswith(('.dump', '.sql', '.sql.gz')):
                backup_files.append(os.path.join(backup_folder, file))

        if not backup_files:
            raise ValueError(f"No backup files found in folder: {backup_folder}")

        # Sort files to ensure consistent restore order
        backup_files.sort()

        self.logger.info(f"Found {len(backup_files)} backup files to restore")

        # Restore each file
        for backup_file in backup_files:
            self.logger.info(f"Restoring: {os.path.basename(backup_file)}")
            self._restore_single_file(backup_file)

        self.logger.info("All files restored successfully")


def main():
    """Main function to handle command line arguments."""
    parser = argparse.ArgumentParser(
        description='PostgreSQL Backup and Restore Tool',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Backup database
  python psqlback.py backup -d db_config.json -b backup_config.json

  # Restore database
  python psqlback.py restore -d db_config.json -f backup_20241201_120000.dump
        """
    )

    subparsers = parser.add_subparsers(dest='command', help='Available commands')

    # Backup command
    backup_parser = subparsers.add_parser('backup', help='Backup database')
    backup_parser.add_argument(
        '-d', '--db-config',
        required=True,
        help='Path to database configuration file'
    )
    backup_parser.add_argument(
        '-b', '--backup-config',
        required=True,
        help='Path to backup configuration file'
    )

    # Restore command
    restore_parser = subparsers.add_parser('restore', help='Restore database')
    restore_parser.add_argument(
        '-d', '--db-config',
        required=True,
        help='Path to database configuration file'
    )
    restore_parser.add_argument(
        '-f', '--file',
        required=True,
        help='Path to backup file'
    )

    args = parser.parse_args()

    if not args.command:
        parser.print_help()
        sys.exit(1)

    try:
        if args.command == 'backup':
            backup_tool = PostgreSQLBackup(args.db_config, args.backup_config)
            backup_files = backup_tool.backup()
            if backup_files:
                print(f"Backup completed. Created {len(backup_files)} file(s):")
                for backup_file in backup_files:
                    print(f"  - {backup_file}")
            else:
                print("No backup files were created")

        elif args.command == 'restore':
            backup_tool = PostgreSQLBackup(args.db_config, args.db_config)
            backup_tool.restore(args.file)
            print("Restore completed successfully")

    except Exception as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == '__main__':
    main()
