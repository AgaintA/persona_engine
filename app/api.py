"""Web API - FastAPI 服务"""

import os
from typing import Optional

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.services.runtime_orchestrator import RuntimeOrchestrator
from app.repositories import (
    InMemoryAgentRepository,
    InMemoryMemoryRepository,
    InMemoryEventRepository,
    InMemorySignalRepository,
    SQLiteAgentRepository,
    SQLiteMemoryRepository,
    SQLiteEventRepository,
    SQLiteSignalRepository,
)
from app.llm.real_client import RealLLMClient
from app.llm.mock_client import MockLLMClient
from app.config import USE_SQLITE, SQLITE_DB_PATH
from app.services.backup_restore import BackupManager


app = FastAPI(title="Persona Evolution Engine API")

# 全局编排器
_orchestrator = None


def get_orchestrator() -> RuntimeOrchestrator:
    """获取或创建编排器"""
    global _orchestrator

    if _orchestrator is None:
        # 根据配置选择仓储类型
        if USE_SQLITE:
            agent_repo = SQLiteAgentRepository(SQLITE_DB_PATH)
            memory_repo = SQLiteMemoryRepository(SQLITE_DB_PATH)
            event_repo = SQLiteEventRepository(SQLITE_DB_PATH)
            signal_repo = SQLiteSignalRepository(SQLITE_DB_PATH)
            print(f"Using SQLite database: {SQLITE_DB_PATH}")
        else:
            agent_repo = InMemoryAgentRepository()
            memory_repo = InMemoryMemoryRepository()
            event_repo = InMemoryEventRepository()
            signal_repo = InMemorySignalRepository()
            print("Using in-memory storage")

        # 创建 LLM 客户端
        api_key = os.getenv("LLM_API_KEY", "")
        if api_key:
            base_url = os.getenv("LLM_BASE_URL", "https://api.minimax.chat")
            model = os.getenv("LLM_MODEL", "MiniMax-M2.5")
            llm_client = RealLLMClient(api_key, base_url, model)
        else:
            print("Warning: No LLM_API_KEY, using mock client")
            llm_client = MockLLMClient()

        _orchestrator = RuntimeOrchestrator(
            agent_repo=agent_repo,
            memory_repo=memory_repo,
            event_repo=event_repo,
            signal_repo=signal_repo,
            llm_client=llm_client,
        )

    return _orchestrator


# ========== Request/Response Models ==========

class ChatRequest(BaseModel):
    agent_id: str = "agent_001"
    user_id: str = "user_001"
    message: str
    history: list = []
    debug: bool = False


class ChatResponse(BaseModel):
    response_text: str
    agent_id: str
    debug: Optional[dict] = None


class ProfileResponse(BaseModel):
    agent_id: str
    traits: dict
    relationship: dict
    current_state: dict
    total_turns: int


class ResetRequest(BaseModel):
    agent_id: str = "agent_001"


# ========== API Endpoints ==========

@app.get("/")
def root():
    return {
        "message": "Persona Evolution Engine API",
        "version": "1.0.0",
        "storage": "sqlite" if USE_SQLITE else "memory"
    }


@app.get("/health")
def health():
    return {"status": "ok", "storage": "sqlite" if USE_SQLITE else "memory"}


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest):
    """处理对话"""
    orchestrator = get_orchestrator()

    # 确保 Agent 存在
    try:
        orchestrator.agent_repo.get(request.agent_id)
    except:
        orchestrator.agent_repo.create(request.agent_id, request.user_id)

    from app.types.schemas import TurnRequest, ConversationMessage

    # 构建请求
    turn_request = TurnRequest(
        agent_id=request.agent_id,
        user_id=request.user_id,
        user_input=request.message,
        history=request.history,
        debug=request.debug,
    )

    # 处理
    response = orchestrator.process_turn(turn_request, debug=request.debug)

    return ChatResponse(
        response_text=response.response_text,
        agent_id=request.agent_id,
        debug=response.debug if request.debug else None,
    )


@app.get("/profile/{agent_id}", response_model=ProfileResponse)
def get_profile(agent_id: str):
    """获取 Agent 档案"""
    orchestrator = get_orchestrator()

    try:
        profile = orchestrator.agent_repo.get(agent_id)
    except:
        raise HTTPException(status_code=404, detail="Agent not found")

    return ProfileResponse(
        agent_id=agent_id,
        traits=profile.traits.model_dump(),
        relationship=profile.relationship.model_dump(),
        current_state=profile.current_state.model_dump(),
        total_turns=profile.meta.total_turns,
    )


@app.post("/reset")
def reset_agent(request: ResetRequest):
    """重置 Agent"""
    orchestrator = get_orchestrator()
    orchestrator.reset_agent(request.agent_id)
    return {"message": f"Agent {request.agent_id} reset successfully"}


# ========== Backup/Restore Endpoints ==========

@app.get("/backup/list")
def list_backups():
    """列出所有备份"""
    manager = BackupManager()
    return {"backups": manager.list_backups()}


@app.post("/backup/export/{agent_id}")
def export_agent(agent_id: str):
    """导出 Agent 数据"""
    orchestrator = get_orchestrator()
    manager = BackupManager()

    filepath = manager.export_agent(
        agent_id=agent_id,
        agent_repo=orchestrator.agent_repo,
        memory_repo=orchestrator.memory_repo,
        event_repo=orchestrator.event_repo,
        signal_repo=orchestrator.signal_repo,
    )

    return {"message": "Export successful", "filepath": filepath}


@app.post("/backup/import")
def import_agent(filepath: str):
    """导入 Agent 数据"""
    orchestrator = get_orchestrator()
    manager = BackupManager()

    result = manager.import_agent(
        filepath=filepath,
        agent_repo=orchestrator.agent_repo,
        memory_repo=orchestrator.memory_repo,
        event_repo=orchestrator.event_repo,
        signal_repo=orchestrator.signal_repo,
    )

    return result


@app.post("/backup/conversation/export/{agent_id}")
def export_conversation(agent_id: str, messages: list):
    """导出会话记录"""
    manager = BackupManager()
    filepath = manager.export_conversation(agent_id, messages)
    return {"message": "Export successful", "filepath": filepath}


@app.delete("/backup")
def delete_backup(filepath: str):
    """删除备份"""
    manager = BackupManager()
    success = manager.delete_backup(filepath)
    if success:
        return {"message": "Backup deleted"}
    raise HTTPException(status_code=404, detail="Backup not found")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
