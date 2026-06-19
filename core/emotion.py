"""
情感识别模块
- 文本情感：调用 LLM 做细粒度分类（适配学习场景）
- 语音情感：基于声学特征的简单判断（占位）
- 输出统一格式：情感标签 + 置信度 + 调整策略
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from typing import Optional

from loguru import logger

from config import settings


# ---------- 数据结构 ----------
@dataclass
class EmotionResult:
    label: str          # 情感标签
    confidence: float   # 置信度 0~1
    intensity: str      # 强度: low / medium / high
    strategy: str       # 应对策略描述

    def to_dict(self):
        return {
            "label": self.label,
            "confidence": round(self.confidence, 3),
            "intensity": self.intensity,
            "strategy": self.strategy,
        }


# ---------- 策略映射 ----------
EMOTION_STRATEGY = {
    "confused": "放慢节奏，分步骤讲解，多用类比",
    "frustrated": "先共情鼓励，再拆解问题，避免堆术语",
    "bored": "加入趣味案例和互动提问，提升参与感",
    "curious": "深入拓展相关知识，提供延伸阅读",
    "happy": "保持积极氛围，趁热打铁推进下一个知识点",
    "neutral": "正常节奏，可适当加速",
    "anxious": "安抚情绪，强调『这道题不会很正常』，先建立信心",
    "excited": "匹配高能量，简短有力，节奏明快",
}


# ---------- 关键词兜底 ----------
KEYWORDS = {
    "confused": ["不懂", "没懂", "没明白", "?", "？", "糊涂", "啥意思", "什么意思", "为什么", "怎么会", "咋"],
    "frustrated": ["烦", "崩溃", "气死", "搞不懂", "难死", "算不出来", "脑子瓦特"],
    "bored": ["无聊", "没意思", "困", "走神"],
    "curious": ["为什么", "怎么实现", "原理是", "能再讲讲", "还有吗", "延伸"],
    "happy": ["懂了", "明白了", "原来如此", "太棒了", "哈哈", "666"],
    "anxious": ["怎么办", "考不过", "挂科", "来不及", "紧张", "担心"],
    "excited": ["太爽了", "牛逼", "哇", "amazing", "神器"],
}


# ---------- 主类 ----------
class EmotionDetector:
    """情感识别器"""

    def __init__(self, llm_client=None, llm_model: str = None):
        """
        :param llm_client: OpenAI兼容客户端（可选）
        """
        self.llm_client = llm_client
        self.llm_model = llm_model or settings.LLM_MODEL
        self.enabled = settings.EMOTION_ENABLED

    # ---------- 文本 ----------
    def detect_text(self, text: str) -> EmotionResult:
        """检测文本情感"""
        if not self.enabled or not text:
            return EmotionResult("neutral", 1.0, "low", EMOTION_STRATEGY["neutral"])

        # 1. 优先 LLM
        if self.llm_client:
            try:
                return self._detect_with_llm(text)
            except Exception as e:
                logger.warning(f"LLM情感识别失败，使用规则兜底: {e}")

        # 2. 规则兜底
        return self._detect_with_rules(text)

    def _detect_with_rules(self, text: str) -> EmotionResult:
        text_lower = text.lower()
        scores = {}
        for label, words in KEYWORDS.items():
            hit = sum(1 for w in words if w in text_lower)
            if hit:
                scores[label] = hit
        if not scores:
            return EmotionResult("neutral", 0.7, "low", EMOTION_STRATEGY["neutral"])

        label = max(scores, key=scores.get)
        confidence = min(0.5 + 0.2 * scores[label], 0.95)
        intensity = "high" if scores[label] >= 2 else "medium"
        return EmotionResult(label, confidence, intensity, EMOTION_STRATEGY.get(label, ""))

    def _detect_with_llm(self, text: str) -> EmotionResult:
        prompt = f"""你是情感识别专家。请分析下面学习者的发言属于哪种情感。
可选标签：confused / frustrated / bored / curious / happy / neutral / anxious / excited

要求：
1. 仅返回 JSON，不要解释
2. 格式：{{"label": "...", "confidence": 0.0~1.0, "intensity": "low|medium|high"}}

学习者发言："{text}"
"""
        resp = self.llm_client.chat.completions.create(
            model=self.llm_model,
            messages=[{"role": "user", "content": prompt}],
            temperature=0,
            max_tokens=100,
        )
        content = resp.choices[0].message.content.strip()
        # 尝试解析 JSON
        match = re.search(r"\{.*?\}", content, re.S)
        if not match:
            raise ValueError(f"LLM未返回有效JSON: {content}")
        data = json.loads(match.group(0))
        label = data.get("label", "neutral")
        return EmotionResult(
            label=label,
            confidence=float(data.get("confidence", 0.7)),
            intensity=data.get("intensity", "medium"),
            strategy=EMOTION_STRATEGY.get(label, ""),
        )

    # ---------- 语音 ----------
    def detect_voice(self, audio_path: str) -> EmotionResult:
        """
        语音情感（简化版占位，可对接 Wav2Vec2-Emotion 等模型）
        """
        # TODO: 接入 wav2vec2 / speech emotion recognition 模型
        return EmotionResult("neutral", 0.5, "low", EMOTION_STRATEGY["neutral"])


# ---------- 自测 ----------
if __name__ == "__main__":
    detector = EmotionDetector()
    samples = [
        "这个公式到底怎么来的啊?",
        "我懂了!原来是这样!",
        "烦死了,做了一下午还是错的",
        "那这个和之前的有什么联系吗?",
    ]
    for s in samples:
        r = detector.detect_text(s)
        print(f"[{s}] -> {r.to_dict()}")