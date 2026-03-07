"""应用配置"""
import os
from pathlib import Path
from dotenv import load_dotenv

# 加载 .env 文件
PROJECT_ROOT = Path(__file__).parent.parent
load_dotenv(PROJECT_ROOT / ".env")

# 项目根目录
APP_DIR = PROJECT_ROOT / "app"

# Prompt 模板路径
PROMPTS_DIR = APP_DIR / "prompts"
SYSTEM_CORE_PATH = PROMPTS_DIR / "system_core.txt"
SAFETY_RULES_PATH = PROMPTS_DIR / "safety_rules.txt"
OUTPUT_CONTRACT_PATH = PROMPTS_DIR / "output_contract.txt"

# 测试数据路径
FIXTURES_DIR = APP_DIR / "fixtures"
DEFAULT_PROFILE_PATH = FIXTURES_DIR / "default_agent_profile.json"

# LLM 配置
LLM_API_KEY = os.getenv("LLM_API_KEY", "")
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4")

# 是否使用 Mock LLM
USE_MOCK_LLM = os.getenv("USE_MOCK_LLM", "true").lower() == "true"

# 演化参数
EVOLUTION_ALPHA = 0.05    # 长期信号权重
EVOLUTION_BETA = 0.12    # 事件影响权重
EVOLUTION_GAMMA = 0.02   # 近期趋势权重
EVOLUTION_DELTA = 0.03   # 回弹权重

# Memory 配置
MEMORY_SALIENCE_THRESHOLD = 0.72
MEMORY_REPEATED_PATTERN_COUNT = 3
MEMORY_MAX_INJECTION = 6

# 调试模式
DEBUG_MODE = os.getenv("DEBUG_MODE", "true").lower() == "true"

# 数据库配置
USE_SQLITE = os.getenv("USE_SQLITE", "false").lower() == "true"
SQLITE_DB_PATH = os.getenv("SQLITE_DB_PATH", "data/persona.db")
