"""Tests for backup_restore module"""

import pytest
import os
import tempfile
from pathlib import Path
from app.services.backup_restore import BackupManager
from app.repositories import (
    InMemoryAgentRepository,
    InMemoryEventRepository,
    InMemoryMemoryRepository,
    InMemorySignalRepository,
)
from app.types.enums import EventType
from app.types.schemas import AgentProfile, EventItem, MemoryItem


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

    def test_import_agent_roundtrip(self):
        """Test importing agent data into in-memory repositories"""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = BackupManager(backup_dir=os.path.join(tmpdir, "backups"))
            agent_repo = InMemoryAgentRepository()
            memory_repo = InMemoryMemoryRepository()
            event_repo = InMemoryEventRepository()
            signal_repo = InMemorySignalRepository()

            profile = agent_repo.create("agent_001", "user_001")
            memory_repo.create(
                MemoryItem(
                    memory_id="mem_001",
                    agent_id="agent_001",
                    type="user_fact",
                    summary="User likes concise answers",
                )
            )
            event_repo.create(
                EventItem(
                    event_id="evt_001",
                    agent_id="agent_001",
                    event_type=EventType.REPAIR,
                    title="Repair attempt",
                    summary="The user clarified their intent.",
                )
            )

            export_path = manager.export_agent(
                "agent_001",
                agent_repo=agent_repo,
                memory_repo=memory_repo,
                event_repo=event_repo,
                signal_repo=signal_repo,
            )

            new_agent_repo = InMemoryAgentRepository()
            new_memory_repo = InMemoryMemoryRepository()
            new_event_repo = InMemoryEventRepository()
            new_signal_repo = InMemorySignalRepository()

            result = manager.import_agent(
                export_path,
                agent_repo=new_agent_repo,
                memory_repo=new_memory_repo,
                event_repo=new_event_repo,
                signal_repo=new_signal_repo,
            )

            assert result["success"] is True
            assert new_agent_repo.get("agent_001") is not None
            assert len(new_memory_repo.list_by_agent("agent_001")) == 1
            assert len(new_event_repo.list_by_agent("agent_001")) == 1

    def test_export_import_preserves_memory_embedding_cache(self):
        """Embedding cache should survive backup roundtrips."""
        with tempfile.TemporaryDirectory() as tmpdir:
            manager = BackupManager(backup_dir=os.path.join(tmpdir, "backups"))
            agent_repo = InMemoryAgentRepository()
            memory_repo = InMemoryMemoryRepository()
            event_repo = InMemoryEventRepository()
            signal_repo = InMemorySignalRepository()

            agent_repo.create("agent_embed", "user_embed")
            memory_repo.create(
                MemoryItem(
                    memory_id="mem_embed",
                    agent_id="agent_embed",
                    type="relationship_memory",
                    summary="We built a recurring ritual.",
                    embedding_text="ritual relationship memory",
                    embedding_vector={"tok:ritual": 0.8, "tok:relationship": 0.6},
                )
            )

            export_path = manager.export_agent(
                "agent_embed",
                agent_repo=agent_repo,
                memory_repo=memory_repo,
                event_repo=event_repo,
                signal_repo=signal_repo,
            )

            new_agent_repo = InMemoryAgentRepository()
            new_memory_repo = InMemoryMemoryRepository()
            new_event_repo = InMemoryEventRepository()
            new_signal_repo = InMemorySignalRepository()

            result = manager.import_agent(
                export_path,
                agent_repo=new_agent_repo,
                memory_repo=new_memory_repo,
                event_repo=new_event_repo,
                signal_repo=new_signal_repo,
            )

            restored_memory = new_memory_repo.get("mem_embed")
            assert result["success"] is True
            assert restored_memory is not None
            assert restored_memory.embedding_text == "ritual relationship memory"
            assert restored_memory.embedding_vector["tok:ritual"] == 0.8
