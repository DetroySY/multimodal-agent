"""
全局配置
"""
import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).parent
DATA_DIR = BASE_DIR / "data"
IMAGE_DIR = DATA_DIR / "sample_images"
AUDIO_DIR = DATA_DIR / "audio"
MEMORY_DIR = DATA_DIR / "memory_db"

# 确保目录存在
for d in (DATA_DIR, IMAGE_DIR, AUDIO_DIR, MEMORY_DIR):
    d.mkdir(parents=True, exist_ok=True)


class Settings:
    # ====== VLM ======
    VLM_MODE = os.getenv("VLM_MODE", "api")  # api / local
    VLM_MODEL = os.getenv("VLM_MODEL", "qwen-vl-max")
    LLM_MODEL = os.getenv("LLM_MODEL", "qwen-plus")

    # ====== API Key ======
    DASHSCOPE_API_KEY = os.getenv("DASHSCOPE_API_KEY", "")
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")

    # 根据 key 决定 base_url
    @property
    def api_base(self) -> str:
        if self.DASHSCOPE_API_KEY:
            return "https://dashscope.aliyuncs.com/compatible-mode/v1"
        if self.OPENAI_API_KEY:
            return "https://api.openai.com/v1"
        return ""

    @property
    def api_key(self) -> str:
        return self.DASHSCOPE_API_KEY or self.OPENAI_API_KEY

    # ====== 语音 ======
    ASR_MODEL = os.getenv("ASR_MODEL", "base")
    TTS_VOICE = os.getenv("TTS_VOICE", "zh-CN-XiaoxiaoNeural")

    # ====== 情感 ======
    EMOTION_ENABLED = os.getenv("EMOTION_ENABLED", "true").lower() == "true"

    # ====== 记忆 ======
    MEMORY_DIR = str(MEMORY_DIR)
    MEMORY_TOP_K = int(os.getenv("MEMORY_TOP_K", "5"))


settings = Settings()