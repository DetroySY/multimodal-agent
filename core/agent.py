"""
多模态智能体主类
编排流程: 输入 → 语音转写 → 情感识别 → 记忆检索 → VLM理解 → LLM推理 → 语音合成 → 输出
"""
from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Union

from loguru import logger

from config import settings
from core.vlm_engine import VLMEngine
from core.asr_engine import ASREngine
from core.tts_engine import TTSEngine
from core.emotion import EmotionDetector, EmotionResult
from core.memory import SessionMemory


@dataclass
class AgentRequest:
    """用户请求"""
    text: Optional[str] = None         # 直接文本
    audio: Optional[bytes] = None      # 或音频bytes
    image: Optional[str] = None        # 图片路径
    user_id: str = "default"


@dataclass
class AgentResponse:
    """智能体响应"""
    reply: str                         # 主回复文本
    emotion: Optional[dict] = None     # 情感识别结果
    vlm_description: Optional[str] = None  # 图像理解结果
    memory_hits: Optional[list] = None  # 命中的长期记忆
    audio_path: Optional[str] = None   # TTS 输出路径


class MultimodalAgent:
    """多模态智能体"""

    SYSTEM_PROMPT = """你是「多模态智能学习伴侣」，具备以下能力：
1. 看见图片：理解截图、题目、图表等视觉信息
2. 听懂语音：识别用户的口头提问
3. 感知情感：根据学习者的情绪调整讲解方式
4. 记住历史：跨会话保持对用户学习进度的记忆

回答要求：
- 用友好、鼓励的语气，必要时先共情
- 讲题时分步骤，结构清晰
- 适当使用 emoji 让对话更轻松
- 如果情感是 frustrated/anxious，先安抚再讲题
"""

    def __init__(self, user_id: str = "default", enable_tts: bool = True):
        logger.info("正在初始化多模态智能体...")

        # 视觉
        self.vlm = VLMEngine()

        # 语音
        self.asr = ASREngine()
        self.tts = TTSEngine() if enable_tts else None

        # LLM 客户端（用于情感/推理）
        if settings.api_key:
            from openai import OpenAI
            self.llm = OpenAI(api_key=settings.api_key, base_url=settings.api_base)
        else:
            self.llm = None

        # 情感
        self.emotion = EmotionDetector(llm_client=self.llm)

        # 记忆
        self.memory = SessionMemory(user_id=user_id, max_history=20)

        logger.success("智能体初始化完成")

    # ---------- 主入口 ----------
    def chat(self, req: AgentRequest) -> AgentResponse:
        """处理一轮对话"""
        logger.info(f"[{req.user_id}] 收到请求 | text={bool(req.text)} audio={bool(req.audio)} image={bool(req.image)}")

        # 1. 语音 → 文本
        user_text = req.text or ""
        if req.audio and not user_text:
            user_text = self.asr.transcribe(req.audio)
            if not user_text:
                return AgentResponse(reply="抱歉，我没听清你说的内容，能再说一次吗?")

        # 2. 情感识别
        emo = self.emotion.detect_text(user_text) if user_text else EmotionResult("neutral", 1.0, "low", "")

        # 3. 图像理解
        vlm_desc = None
        if req.image:
            try:
                vlm_desc = self.vlm.understand(req.image, prompt=user_text or "请详细描述这张图片")
            except Exception as e:
                logger.error(f"VLM 出错: {e}")
                vlm_desc = "（图像理解失败）"

        # 4. 长期记忆检索
        recall = self.memory.recall(user_text or vlm_desc or "")

        # 5. 构造 prompt
        messages = self._build_messages(user_text, vlm_desc, emo, recall)
        messages.insert(0, {"role": "system", "content": self.SYSTEM_PROMPT})

        # 6. LLM 推理
        reply = self._call_llm(messages)

        # 7. 更新记忆
        self.memory.add_message("user", user_text, emotion=emo.label)
        self.memory.add_message("assistant", reply)

        # 8. TTS
        audio_path = None
        if self.tts and reply:
            try:
                audio_path = str(self.tts.synthesize(reply))
            except Exception as e:
                logger.warning(f"TTS 失败: {e}")

        return AgentResponse(
            reply=reply,
            emotion=emo.to_dict(),
            vlm_description=vlm_desc,
            memory_hits=recall,
            audio_path=audio_path,
        )

    # ---------- Prompt 构建 ----------
    def _build_messages(self, user_text, vlm_desc, emo, recall) -> list:
        msgs = []
        # 历史对话
        for m in self.memory.get_history(last_n=6):
            msgs.append(m)

        # 当前用户输入（综合多模态）
        parts = []
        if user_text:
            parts.append(f"【学习者说】{user_text}")
        if vlm_desc:
            parts.append(f"【图片内容】{vlm_desc}")
        if emo.label != "neutral":
            parts.append(f"【情感感知】当前情绪: {emo.label} ({emo.intensity})，建议: {emo.strategy}")
        if recall:
            facts = "；".join(r["text"][:50] for r in recall[:3])
            parts.append(f"【相关记忆】{facts}")
        if not parts:
            parts.append("（无有效输入）")

        msgs.append({"role": "user", "content": "\n".join(parts)})
        return msgs

    def _call_llm(self, messages) -> str:
        if not self.llm:
            return "[未配置 LLM，请在 .env 中设置 API Key]"
        try:
            resp = self.llm.chat.completions.create(
                model=settings.LLM_MODEL,
                messages=messages,
                temperature=0.7,
                max_tokens=1024,
            )
            return resp.choices[0].message.content.strip()
        except Exception as e:
            logger.error(f"LLM 调用失败: {e}")
            return f"抱歉，思考时出错了：{e}"

    # ---------- 工具方法 ----------
    def reset(self):
        self.memory.clear()
        logger.info("对话已重置")


# ---------- 自测 ----------
if __name__ == "__main__":
    agent = MultimodalAgent(user_id="debug")
    req = AgentRequest(text="你好，你能做什么?", user_id="debug")
    resp = agent.chat(req)
    print("回复:", resp.reply)
    print("情感:", resp.emotion)