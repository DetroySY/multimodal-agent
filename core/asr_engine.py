"""
ASR 语音识别引擎（基于 OpenAI Whisper）
"""
from __future__ import annotations

from pathlib import Path
from typing import Union

from loguru import logger

from config import settings


class ASREngine:
    """语音转文字"""

    def __init__(self, model_size: str = None):
        self.model_size = model_size or settings.ASR_MODEL
        self._model = None

    def _load(self):
        if self._model is not None:
            return
        try:
            import whisper
        except ImportError:
            raise ImportError("请先安装: pip install openai-whisper")
        logger.info(f"正在加载 Whisper 模型: {self.model_size}")
        self._model = whisper.load_model(self.model_size)
        logger.info("Whisper 模型加载完成")

    def transcribe(self, audio: Union[str, Path, bytes]) -> str:
        """
        转录音频为文字
        :param audio: 文件路径 或 bytes
        :returns: 中文文本
        """
        self._load()

        # 如果是 bytes，写成临时文件
        if isinstance(audio, bytes):
            import tempfile, os
            tmp = tempfile.NamedTemporaryFile(suffix=".wav", delete=False)
            tmp.write(audio)
            tmp.close()
            audio_path = tmp.name
        else:
            audio_path = str(audio)

        result = self._model.transcribe(audio_path, language="zh", fp16=False)
        text = result.get("text", "").strip()
        logger.info(f"ASR 识别结果: {text}")
        return text


if __name__ == "__main__":
    print("ASR 引擎测试：请传入音频文件路径")