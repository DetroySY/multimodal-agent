"""
TTS 语音合成引擎（基于 Edge-TTS，免费无需Key）
"""
from __future__ import annotations

import asyncio
from pathlib import Path
from typing import Union

from loguru import logger

from config import settings, AUDIO_DIR


class TTSEngine:
    """文字转语音"""

    def __init__(self, voice: str = None):
        self.voice = voice or settings.TTS_VOICE

    async def _synthesize(self, text: str, output: Path) -> Path:
        try:
            import edge_tts
        except ImportError:
            raise ImportError("请先安装: pip install edge-tts")

        communicate = edge_tts.Communicate(text, voice=self.voice)
        await communicate.save(str(output))
        return output

    def synthesize(self, text: str, filename: str = "tts_output.mp3") -> Path:
        """同步入口"""
        output = AUDIO_DIR / filename
        asyncio.run(self._synthesize(text, output))
        logger.info(f"TTS 已生成: {output}")
        return output


if __name__ == "__main__":
    tts = TTSEngine()
    out = tts.synthesize("你好，这是一个测试。")
    print(f"音频文件: {out}")