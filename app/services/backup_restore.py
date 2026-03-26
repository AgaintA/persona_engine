"""Backup & Restore - 对话导出/导入功能"""

import json
import os
from datetime import datetime
from typing import Optional, List, Dict, Any
from pathlib import Path


class BackupManager:
    """备份管理器"""

    def __init__(self, backup_dir: str = "data/backups"):
        self.backup_dir = Path(backup_dir)
        self.backup_dir.mkdir(parents=True, exist_ok=True)

    def export_agent(
        self,
        agent_id: str,
        agent_repo,
        memory_repo,
        event_repo,
        signal_repo,
    ) -> str:
        """导出 Agent 数据"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"{agent_id}_{timestamp}.json"
        filepath = self.backup_dir / filename

        errors = []

        # 收集所有数据
        data = {
            "version": "1.0",
            "exported_at": datetime.now().isoformat(),
            "agent_id": agent_id,
            "agent": None,
            "memories": [],
            "events": [],
            "signals": [],
        }

        # 导出 Agent
        try:
            agent = agent_repo.get(agent_id)
            data["agent"] = {
                "profile": agent.model_dump(mode="json"),
            }
        except Exception as e:
            errors.append(f"Failed to export agent: {e}")

        # 导出 Memories
        try:
            memories = memory_repo.list_by_agent(agent_id)
            data["memories"] = [m.model_dump(mode="json") for m in memories]
        except Exception as e:
            errors.append(f"Failed to export memories: {e}")

        # 导出 Events
        try:
            events = event_repo.list_by_agent(agent_id)
            data["events"] = [e.model_dump(mode="json") for e in events]
        except Exception as e:
            errors.append(f"Failed to export events: {e}")

        # 导出 Signals (简化版)
        try:
            signals = signal_repo.list_by_agent(agent_id)
            data["signals"] = [{"turn_id": s.turn_id, "created_at": s.created_at.isoformat()} for s in signals[:100]]
        except Exception as e:
            errors.append(f"Failed to export signals: {e}")

        if errors:
            data["errors"] = errors

        # 写入文件
        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        return str(filepath)

    def import_agent(
        self,
        filepath: str,
        agent_repo,
        memory_repo,
        event_repo,
        signal_repo,
    ) -> Dict[str, Any]:
        """导入 Agent 数据"""
        with open(filepath, "r", encoding="utf-8") as f:
            data = json.load(f)

        result = {
            "success": False,
            "agent_id": data.get("agent_id"),
            "imported": {
                "agent": False,
                "memories": 0,
                "events": 0,
            },
            "errors": [],
        }

        # 导入 Agent
        if data.get("agent"):
            try:
                agent_data = data["agent"]["profile"]
                from app.types.schemas import AgentProfile
                agent = AgentProfile(**agent_data)

                existing = agent_repo.get(agent.agent_id)
                if not existing:
                    agent_repo.create(agent.agent_id, agent.user_id)

                try:
                    agent_repo.update(agent)
                except TypeError:
                    agent_repo.update(agent.agent_id, agent)

                result["imported"]["agent"] = True
            except Exception as e:
                result["errors"].append(f"Failed to import agent: {e}")

        # 导入 Memories
        if data.get("memories"):
            try:
                from app.types.schemas import MemoryItem
                for mem_data in data["memories"]:
                    memory = MemoryItem(**mem_data)
                    memory_repo.create(memory)
                result["imported"]["memories"] = len(data["memories"])
            except Exception as e:
                result["errors"].append(f"Failed to import memories: {e}")

        # 导入 Events
        if data.get("events"):
            try:
                from app.types.schemas import EventItem
                for evt_data in data["events"]:
                    event = EventItem(**evt_data)
                    event_repo.create(event)
                result["imported"]["events"] = len(data["events"])
            except Exception as e:
                result["errors"].append(f"Failed to import events: {e}")

        result["success"] = not result["errors"]
        if not result["errors"]:
            result.pop("errors")
        return result

    def list_backups(self) -> List[Dict[str, Any]]:
        """列出所有备份"""
        backups = []
        for filepath in self.backup_dir.glob("*.json"):
            stat = filepath.stat()
            backups.append({
                "filename": filepath.name,
                "filepath": str(filepath),
                "size": stat.st_size,
                "modified": datetime.fromtimestamp(stat.st_mtime).isoformat(),
            })
        return sorted(backups, key=lambda x: x["modified"], reverse=True)

    def delete_backup(self, filepath: str) -> bool:
        """删除备份"""
        try:
            os.remove(filepath)
            return True
        except Exception:
            return False

    def export_conversation(
        self,
        agent_id: str,
        messages: List[Dict],
    ) -> str:
        """导出会话记录"""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        filename = f"conversation_{agent_id}_{timestamp}.json"
        filepath = self.backup_dir / filename

        data = {
            "version": "1.0",
            "exported_at": datetime.now().isoformat(),
            "agent_id": agent_id,
            "message_count": len(messages),
            "messages": messages,
        }

        with open(filepath, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)

        return str(filepath)
