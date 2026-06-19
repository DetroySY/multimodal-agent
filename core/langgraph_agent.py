"""
基于 LangGraph 的多模态多智能体
- 输入路由 → 多模态理解 → 情感感知 → 记忆检索 → 意图分类
- 教学 Agent / 测验 Agent / 反馈 Agent 分工协作
"""
from __future__ import annotations

from typing import TypedDict, Optional, List, Annotated
from operator import add

from loguru import logger

from config import settings


# ---------- 共享状态 ----------
class AgentState(TypedDict, total=False):
    """工作流共享状态"""
    # 输入
    user_input: str
    image_path: Optional[str]
    audio_path: Optional[str]
    user_id: str

    # 中间结果
    audio_text: str
    vlm_desc: str
    emotion: dict
    intent: str              # ask / quiz / answer / chat
    memory_hits: List[dict]
    profile_summary: str     # 学习者画像摘要

    # 输出
    final_reply: str
    audio_reply_path: str    # TTS 输出
    wrong_question: dict     # 若是错题则记录

    # 控制
    route: str               # 决定走哪个Agent
    messages: Annotated[List[dict], add]


# ---------- 多智能体节点 ----------
class MultimodalGraph:
    """LangGraph 多智能体编排器"""

    def __init__(self):
        from langgraph.graph import StateGraph, END
        self.END = END

        # 各组件实例（延迟加载）
        from core.vlm_engine import VLMEngine
        from core.asr_engine import ASREngine
        from core.tts_engine import TTSEngine
        from core.emotion import EmotionDetector
        from core.memory import SessionMemory
        from core.profile import LearnerProfile
        from core.wrongbook import WrongBook

        self.vlm = VLMEngine()
        self.asr = ASREngine()
        self.tts = TTSEngine()
        self.emotion = EmotionDetector()
        self.memory = SessionMemory(user_id="default")
        self.profile = LearnerProfile()
        self.wrongbook = WrongBook()

        # LLM
        if settings.api_key:
            from openai import OpenAI
            self.llm = OpenAI(api_key=settings.api_key, base_url=settings.api_base)
        else:
            self.llm = None

        # 编译图
        self.graph = self._build_graph()

    # ---------- 图构建 ----------
    def _build_graph(self):
        from langgraph.graph import StateGraph, END

        workflow = StateGraph(AgentState)

        # 节点
        workflow.add_node("input_router", self.input_router)
        workflow.add_node("multimodal_understand", self.multimodal_understand)
        workflow.add_node("emotion_detect", self.emotion_detect)
        workflow.add_node("memory_recall", self.memory_recall)
        workflow.add_node("intent_classify", self.intent_classify)
        workflow.add_node("teach_agent", self.teach_agent)
        workflow.add_node("quiz_agent", self.quiz_agent)
        workflow.add_node("feedback_agent", self.feedback_agent)
        workflow.add_node("compose_reply", self.compose_reply)
        workflow.add_node("tts_synthesize", self.tts_synthesize)

        # 入口
        workflow.set_entry_point("input_router")

        # 边
        workflow.add_edge("input_router", "multimodal_understand")
        workflow.add_edge("multimodal_understand", "emotion_detect")
        workflow.add_edge("emotion_detect", "memory_recall")
        workflow.add_edge("memory_recall", "intent_classify")

        # 条件路由：根据 intent 分发到不同 Agent
        workflow.add_conditional_edges(
            "intent_classify",
            self._route_decision,
            {
                "teach": "teach_agent",
                "quiz": "quiz_agent",
                "feedback": "feedback_agent",
                "chat": "compose_reply",
            },
        )

        workflow.add_edge("teach_agent", "compose_reply")
        workflow.add_edge("quiz_agent", "compose_reply")
        workflow.add_edge("feedback_agent", "compose_reply")
        workflow.add_edge("compose_reply", "tts_synthesize")
        workflow.add_edge("tts_synthesize", END)

        return workflow.compile()

    def _route_decision(self, state: AgentState) -> str:
        intent = state.get("intent", "chat")
        if intent in ("ask", "solve"):  # 求解题、讲题
            return "teach"
        if intent in ("quiz", "practice"):  # 想做题
            return "quiz"
        if intent in ("answer", "feedback"):  # 回答评估
            return "feedback"
        return "chat"

    # ---------- 节点实现 ----------
    def input_router(self, state: AgentState) -> dict:
        """输入预处理：判断走哪种理解路径"""
        logger.info("[node] input_router")
        return {}

    def multimodal_understand(self, state: AgentState) -> dict:
        """多模态理解：音频→文本，图片→描述"""
        logger.info("[node] multimodal_understand")

        updates = {}

        # 1. 语音转写
        if state.get("audio_path") and not state.get("user_input"):
            try:
                text = self.asr.transcribe(state["audio_path"])
                updates["audio_text"] = text
                logger.info(f"ASR: {text}")
            except Exception as e:
                logger.error(f"ASR失败: {e}")
                updates["audio_text"] = ""

        # 2. 图像理解
        if state.get("image_path"):
            try:
                prompt = state.get("user_input") or state.get("audio_text") or "请详细描述"
                desc = self.vlm.understand(state["image_path"], prompt=prompt)
                updates["vlm_desc"] = desc
                logger.info(f"VLM: {desc[:80]}...")
            except Exception as e:
                logger.error(f"VLM失败: {e}")
                updates["vlm_desc"] = ""

        return updates

    def emotion_detect(self, state: AgentState) -> dict:
        """情感识别"""
        logger.info("[node] emotion_detect")
        text = state.get("user_input") or state.get("audio_text") or ""
        emo = self.emotion.detect_text(text)
        return {"emotion": emo.to_dict()}

    def memory_recall(self, state: AgentState) -> dict:
        """长期记忆检索"""
        logger.info("[node] memory_recall")
        query = state.get("user_input") or state.get("audio_text") or ""
        try:
            hits = self.memory.recall(query, top_k=3)
        except Exception as e:
            logger.warning(f"记忆检索失败: {e}")
            hits = []

        # 加上学习者画像摘要
        try:
            profile = self.profile.summary(state.get("user_id", "default"))
        except Exception:
            profile = ""

        return {"memory_hits": hits, "profile_summary": profile}

    def intent_classify(self, state: AgentState) -> dict:
        """意图分类：讲题/出题/反馈/闲聊"""
        logger.info("[node] intent_classify")
        text = (state.get("user_input") or "") + (state.get("audio_text") or "")

        # 优先用 LLM 分类
        if self.llm and text:
            try:
                resp = self.llm.chat.completions.create(
                    model=settings.LLM_MODEL,
                    messages=[{
                        "role": "user",
                        "content": f"""判断用户意图，输出一个词: ask(求讲解) / quiz(求题目练习) / answer(提交答案求评估) / chat(闲聊)
用户输入: "{text}"
仅输出单词:"""
                    }],
                    max_tokens=10,
                    temperature=0,
                )
                intent = resp.choices[0].message.content.strip().lower()
                if intent not in ("ask", "quiz", "answer", "chat"):
                    intent = self._rule_intent(text)
            except Exception as e:
                logger.warning(f"LLM意图分类失败: {e}")
                intent = self._rule_intent(text)
        else:
            intent = self._rule_intent(text)

        logger.info(f"意图: {intent}")
        return {"intent": intent}

    def _rule_intent(self, text: str) -> str:
        """基于规则的兜底意图分类"""
        t = text.lower()
        if any(k in t for k in ["出题", "考考我", "练习", "做题", "quiz", "再来一道"]):
            return "quiz"
        if any(k in t for k in ["答案", "对吗", "算的对", "我答", "我的答案是"]):
            return "answer"
        if any(k in t for k in ["怎么", "为什么", "解释", "不懂", "讲讲", "?", "？"]):
            return "ask"
        return "chat"

    def teach_agent(self, state: AgentState) -> dict:
        """教学 Agent：负责讲题、解释概念"""
        logger.info("[agent] teach_agent")
        if not self.llm:
            return {"final_reply": "[未配置LLM，无法讲题]"}

        system = """你是经验丰富的「教学Agent」。
- 根据图片内容、用户问题、情感状态、学习者画像给出讲解
- 风格：根据情绪调整 - frustrated/anxious 时先安抚再讲
- 步骤清晰，善用类比，必要时给一个简单例子
- 输出 Markdown"""

        user_msg_parts = []
        if state.get("user_input") or state.get("audio_text"):
            user_msg_parts.append(f"用户问题: {state.get('user_input') or state.get('audio_text')}")
        if state.get("vlm_desc"):
            user_msg_parts.append(f"图片内容: {state['vlm_desc']}")
        emo = state.get("emotion", {})
        if emo.get("label") and emo["label"] != "neutral":
            user_msg_parts.append(f"情感: {emo['label']} ({emo.get('intensity')})")
        if state.get("profile_summary"):
            user_msg_parts.append(f"学习者画像: {state['profile_summary']}")
        if state.get("memory_hits"):
            facts = "；".join(r.get("text", "")[:40] for r in state["memory_hits"][:2])
            user_msg_parts.append(f"相关历史: {facts}")

        try:
            resp = self.llm.chat.completions.create(
                model=settings.LLM_MODEL,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": "\n".join(user_msg_parts)},
                ],
                temperature=0.7,
                max_tokens=1500,
            )
            reply = resp.choices[0].message.content.strip()
        except Exception as e:
            reply = f"讲解失败: {e}"

        return {"final_reply": reply}

    def quiz_agent(self, state: AgentState) -> dict:
        """测验 Agent：基于错题本和学习进度出题"""
        logger.info("[agent] quiz_agent")
        if not self.llm:
            return {"final_reply": "[未配置LLM，无法出题]"}

        # 从错题本拉未掌握知识点
        try:
            weak_points = self.wrongbook.get_weak_points(state.get("user_id", "default"), top_k=3)
        except Exception:
            weak_points = []

        system = """你是「测验Agent」，负责出练习题。
- 根据学习者薄弱点出题（若无则按当前话题）
- 难度：易 → 中 → 难 递增
- 每题给出题目、标准答案、易错点
- 输出 Markdown"""

        prompt = "请出 2 道练习题"
        if weak_points:
            prompt += f"，重点考察薄弱点: {', '.join(weak_points)}"
        if state.get("vlm_desc"):
            prompt += f"\n参考话题: {state['vlm_desc'][:100]}"

        try:
            resp = self.llm.chat.completions.create(
                model=settings.LLM_MODEL,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": prompt},
                ],
                temperature=0.8,
                max_tokens=1500,
            )
            reply = resp.choices[0].message.content.strip()
        except Exception as e:
            reply = f"出题失败: {e}"

        return {"final_reply": reply}

    def feedback_agent(self, state: AgentState) -> dict:
        """反馈 Agent：评估学生答案"""
        logger.info("[agent] feedback_agent")
        if not self.llm:
            return {"final_reply": "[未配置LLM，无法评估]"}

        # 收集上下文（前一轮的题目）
        history = state.get("messages", [])

        system = """你是「反馈Agent」，负责评估学习者的答案。
- 判断对错，给出分数(0-100)
- 指出错误原因
- 给出改进建议
- 如果答错，自动加入错题本"""

        user_msg = f"题目: {state.get('vlm_desc') or '(无图)'}\n学习者答案: {state.get('user_input')}"

        try:
            resp = self.llm.chat.completions.create(
                model=settings.LLM_MODEL,
                messages=[
                    {"role": "system", "content": system},
                    {"role": "user", "content": user_msg},
                ],
                temperature=0.3,
                max_tokens=800,
            )
            reply = resp.choices[0].message.content.strip()

            # 解析分数，判断是否加入错题本
            score = self._extract_score(reply)
            if score is not None and score < 60:
                try:
                    self.wrongbook.add(
                        user_id=state.get("user_id", "default"),
                        question=state.get("vlm_desc") or "(无图)",
                        answer=state.get("user_input", ""),
                        score=score,
                        feedback=reply,
                    )
                except Exception as e:
                    logger.warning(f"写入错题本失败: {e}")

        except Exception as e:
            reply = f"评估失败: {e}"

        return {"final_reply": reply}

    def _extract_score(self, text: str) -> Optional[int]:
        """从反馈文本提取分数"""
        import re
        m = re.search(r"(\d{1,3})\s*分", text)
        if m:
            score = int(m.group(1))
            return min(max(score, 0), 100)
        return None

    def compose_reply(self, state: AgentState) -> dict:
        """组装最终回复（情感前缀 + 主体）"""
        logger.info("[node] compose_reply")
        emo = state.get("emotion", {})
        label = emo.get("label", "neutral")
        intensity = emo.get("intensity", "low")

        # 情感前缀
        prefix_map = {
            "confused": "🤔 别急，我们一步步来看：\n\n",
            "frustrated": "😣 别灰心，这道题确实有难度，我们换个角度试试：\n\n",
            "anxious": "🤗 放轻松，我们先稳住心态再做题：\n\n",
            "happy": "😊 状态不错，继续保持！\n\n",
            "curious": "🧐 很好学！深入讲讲：\n\n",
        }
        prefix = prefix_map.get(label, "") if intensity in ("medium", "high") else ""

        # 学习者画像标记
        profile_note = ""
        if state.get("profile_summary"):
            profile_note = f"\n\n<sub>📊 画像: {state['profile_summary'][:50]}</sub>"

        reply = prefix + (state.get("final_reply") or "") + profile_note
        return {"final_reply": reply}

    def tts_synthesize(self, state: AgentState) -> dict:
        """TTS 合成（可选）"""
        logger.info("[node] tts_synthesize")
        reply = state.get("final_reply", "")
        if not reply or len(reply) > 500:  # 太长不转语音
            return {"audio_reply_path": ""}

        try:
            from config import AUDIO_DIR
            out = self.tts.synthesize(reply[:300])
            return {"audio_reply_path": str(out)}
        except Exception as e:
            logger.warning(f"TTS失败: {e}")
            return {"audio_reply_path": ""}

    # ---------- 执行入口 ----------
    def run(
        self,
        user_input: str = "",
        image_path: Optional[str] = None,
        audio_path: Optional[str] = None,
        user_id: str = "default",
    ) -> dict:
        """运行完整工作流"""
        initial_state: AgentState = {
            "user_input": user_input,
            "image_path": image_path,
            "audio_path": audio_path,
            "user_id": user_id,
            "messages": [{"role": "user", "content": user_input}] if user_input else [],
        }
        result = self.graph.invoke(initial_state)

        # 更新记忆和画像
        try:
            self.memory.add_message("user", user_input or "[图片/语音输入]")
            self.memory.add_message("assistant", result.get("final_reply", ""))
            self.profile.update(user_id, {
                "last_emotion": result.get("emotion", {}).get("label"),
                "last_intent": result.get("intent"),
            })
        except Exception as e:
            logger.warning(f"记忆/画像更新失败: {e}")

        return result


# ---------- 自测 ----------
if __name__ == "__main__":
    graph = MultimodalGraph()
    out = graph.run(user_input="你好")
    print("回复:", out.get("final_reply", "")[:200])
    print("意图:", out.get("intent"))
    print("情感:", out.get("emotion"))