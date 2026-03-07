"""Tests for backup_restore module"""

import pytest
import os
import tempfile
from pathlib import Path
from app.services.backup_restore import BackupManager


class TestBackupManager:
    def test_init_creates_directory(self):
        """Test that init creates backup directory"""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = BackupManager(backup_dir=os.path.join(tmpdir, "backups"))
            assert os.path.exists(manager.backup_dir)

    def test_export_conversation(self):
        """Test conversation export"""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = BackupManager(backup_dir=os.path.join(tmpdir, "backups"))

            messages = [
                {"role": "user", "content": "Hello"},
                {"role": "assistant", "content": "Hi there!"}
            ]

            filepath = manager.export_conversation("agent_001", messages)

            assert os.path.exists(filepath)

            # Verify content
            import json
            with open(filepath, "r") as f:
                data = json.load(f)
                assert data["agent_id"] == "agent_001"
                assert data["message_count"] == 2

    def test_list_backups(self):
        """Test listing backups"""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = BackupManager(backup_dir=os.path.join(tmpdir, "backups"))

            # Create a test file
            manager.export_conversation("agent_001", [{"role": "user", "content": "test"}])

            backups = manager.list_backups()
            assert len(backups) >= 1

    def test_delete_backup(self):
        """Test deleting backup"""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = BackupManager(backup_dir=os.path.join(tmpdir, "backups"))

            filepath = manager.export_conversation("agent_001", [{"role": "user", "content": "test"}])

            # Delete
            success = manager.delete_backup(filepath)
            assert success == True

            # Verify deleted
            assert not os.path.exists(filepath)
