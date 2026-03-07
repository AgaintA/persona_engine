"""Repositories package"""

from .agent_repo import InMemoryAgentRepository
from .memory_repo import InMemoryMemoryRepository
from .event_repo import InMemoryEventRepository
from .signal_repo import InMemorySignalRepository

__all__ = [
    # In-memory repositories
    "InMemoryAgentRepository",
    "InMemoryMemoryRepository",
    "InMemoryEventRepository",
    "InMemorySignalRepository",
    # SQLite repositories (lazy loaded)
    "SQLiteAgentRepository",
    "SQLiteMemoryRepository",
    "SQLiteEventRepository",
    "SQLiteSignalRepository",
]


def __getattr__(name):
    """Lazy load SQLite repositories"""
    if name.startswith("SQLite"):
        from . import sqlite_repo
        return getattr(sqlite_repo, name)
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
