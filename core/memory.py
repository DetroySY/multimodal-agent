"""
长对话记忆模块
- 短期：当前 session 对话历史（deque）
- 长期：基于 ChromaDB 的向量记忆（可跨 session 检索）
"""
from __future__ import annotations

import uuid
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

from loguru import logger

from config import settings


@dataclass
class Message:
    role: str           # user / assistant / system
    content: str
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    metadata: dict = field(default_factory=dict)


class LongTermMemory:
    """向量长期记忆（基于 ChromaDB，离线时自动降级）"""

    # 类级别开关：通过环境变量 MEMORY_BACKEND=memory 强制走降级
    #              MEMORY_BACKEND=chroma 强制启用 chromadb
    #              MEMORY_BACKEND=auto 默认自动选择（默认降级，避免首次下载模型）
    import os as _os
    _backend_env = _os.getenv("MEMORY_BACKEND", "auto").lower()
    if _backend_env == "memory":
        FORCE_MEMORY = True
    elif _backend_env == "chroma":
        FORCE_MEMORY = False
    else:
        # auto 模式：默认走内存（避免下载模型），用户可手动启用 chromadb
        FORCE_MEMORY = True

    def __init__(self, user_id: str = "default"):
        self.user_id = user_id
        self._collection = None
        self._fallback = [] if self.FORCE_MEMORY else None  # None=未初始化, []=走降级

    def _ensure(self):
        if self.FORCE_MEMORY:
            return False
        if self._collection is not None:
            return True
        if self._fallback is not None:
            return False
        try:
            import chromadb
            client = chromadb.PersistentClient(path=settings.MEMORY_DIR)
            self._collection = client.get_or_create_collection(
                name=f"memory_{self.user_id}",
                metadata={"hnsw:space": "cosine"},
            )
            return True
        except Exception as e:
            logger.warning(f"ChromaDB 初始化失败，使用内存降级模式: {e}")
            self._fallback = []
            return False

    @classmethod
    def enable_chromadb(cls):
        """显式启用 ChromaDB（会触发 embedding 模型下载）"""
        cls.FORCE_MEMORY = False

    def add(self, text: str, metadata: Optional[dict] = None) -> str:
        ok = self._ensure()
        meta = {"user_id": self.user_id, "ts": datetime.now().isoformat(), **(metadata or {})}
        if not ok:
            # 降级模式：直接存内存
            self._fallback.append({"text": text, "metadata": meta})
            return f"fallback-{len(self._fallback)}"
        doc_id = str(uuid.uuid4())
        try:
            self._collection.add(documents=[text], metadatas=[meta], ids=[doc_id])
        except Exception as e:
            logger.warning(f"写入失败，降级: {e}")
            self._fallback.append({"text": text, "metadata": meta})
        return doc_id

    def search(self, query: str, top_k: int = None) -> List[dict]:
        top_k = top_k or settings.MEMORY_TOP_K
        ok = self._ensure()
        if not ok:
            # 降级：返回最近的 top_k 条
            return self._fallback[-top_k:][::-1]
        try:
            res = self._collection.query(query_texts=[query], n_results=top_k)
        except Exception as e:
            logger.warning(f"检索失败: {e}")
            return []
        results = []
        for doc, meta in zip(res.get("documents", [[]])[0], res.get("metadatas", [[]])[0]):
            results.append({"text": doc, "metadata": meta})
        return results

    def clear(self):
        if self._fallback:
            self._fallback.clear()
            return
        if self._collection:
            try:
                self._collection.delete(where={"user_id": self.user_id})
            except Exception as e:
                logger.warning(f"清空失败: {e}")


class SessionMemory:
    """
    会话级记忆
    - 短期：当前对话历史（滑动窗口）
    - 长期：跨 session 的关键事实
    """

    def __init__(self, user_id: str = "default", max_history: int = 10):
        self.user_id = user_id
        self.max_history = max_history
        self.short_term: deque = deque(maxlen=max_history)
        self.long_term = LongTermMemory(user_id)
        self.summary: str = ""  # 长期对话的摘要

    # ---------- 短期 ----------
    def add_message(self, role: str, content: str, **metadata):
        msg = Message(role=role, content=content, metadata=metadata)
        self.short_term.append(msg)
        # 关键事实写入长期记忆
        if role == "user" and len(content) > 10:
            self.long_term.add(content, metadata={"role": role})

    def get_history(self, last_n: int = None) -> List[dict]:
        items = list(self.short_term)
        if last_n:
            items = items[-last_n:]
        return [{"role": m.role, "content": m.content} for m in items]

    # ---------- 长期 ----------
    def recall(self, query: str, top_k: int = None) -> List[dict]:
        return self.long_term.search(query, top_k)

    def summarize(self, llm_client=None):
        """生成长期摘要（可选）"""
        if not llm_client or not self.short_term:
            return self.summary
        history_text = "\n".join(f"{m.role}: {m.content}" for m in self.short_term)
        try:
            resp = llm_client.chat.completions.create(
                model=settings.LLM_MODEL,
                messages=[{
                    "role": "user",
                    "content": f"用 50 字以内总结以下对话要点：\n{history_text}"
                }],
                max_tokens=200,
            )
            self.summary = resp.choices[0].message.content.strip()
        except Exception as e:
            logger.warning(f"摘要失败: {e}")
        return self.summary

    def clear(self):
        self.short_term.clear()
        self.summary = ""
        self.long_term.clear()


# ---------- 自测 ----------
if __name__ == "__main__":
    mem = SessionMemory("test_user")
    mem.add_message("user", "我想学Python")
    mem.add_message("assistant", "好的，我们从基础开始")
    mem.add_message("user", "什么是装饰器?")
    print("短期历史:", mem.get_history())
    print("长期检索:", mem.recall("装饰器"))