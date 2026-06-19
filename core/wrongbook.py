"""
错题本模块
- 自动收集错题
- 按知识点分组
- 薄弱点统计
- 复习提醒
"""
from __future__ import annotations

import json
import time
import uuid
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, List

from loguru import logger

from config import settings


@dataclass
class WrongQuestion:
    """单条错题"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    user_id: str = "default"
    question: str = ""
    answer: str = ""
    score: int = 0              # 0-100
    knowledge: str = ""         # 所属知识点
    feedback: str = ""
    image_path: str = ""
    created_at: float = field(default_factory=time.time)
    reviewed: bool = False
    review_count: int = 0       # 复习次数

    def to_dict(self):
        return self.__dict__.copy()


class WrongBook:
    """错题本管理器"""

    def __init__(self, storage_dir: Optional[str] = None):
        self.storage_dir = Path(storage_dir or settings.MEMORY_DIR)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self._cache = {}
        self._load_all()

    def _path(self, user_id: str) -> Path:
        return self.storage_dir / f"wrongbook_{user_id}.json"

    def _load_all(self):
        for f in self.storage_dir.glob("wrongbook_*.json"):
            try:
                user_id = f.stem.replace("wrongbook_", "")
                with open(f, "r", encoding="utf-8") as fp:
                    items = json.load(fp)
                self._cache[user_id] = [WrongQuestion(**item) for item in items]
            except Exception as e:
                logger.warning(f"加载错题本失败 {f}: {e}")

    def _get_list(self, user_id: str) -> List[WrongQuestion]:
        if user_id not in self._cache:
            self._cache[user_id] = []
        return self._cache[user_id]

    def add(
        self,
        user_id: str,
        question: str,
        answer: str,
        score: int,
        feedback: str = "",
        knowledge: str = "",
        image_path: str = "",
    ) -> WrongQuestion:
        """添加错题"""
        q = WrongQuestion(
            user_id=user_id,
            question=question,
            answer=answer,
            score=score,
            feedback=feedback,
            knowledge=knowledge,
            image_path=image_path,
        )
        items = self._get_list(user_id)
        items.append(q)
        self._save(user_id)
        logger.info(f"错题已加入 [{user_id}]: {question[:30]}...")
        return q

    def list_all(self, user_id: str, only_unreviewed: bool = False) -> List[WrongQuestion]:
        """列出所有错题"""
        items = self._get_list(user_id)
        if only_unreviewed:
            items = [q for q in items if not q.reviewed]
        return sorted(items, key=lambda x: x.created_at, reverse=True)

    def mark_reviewed(self, user_id: str, question_id: str):
        """标记为已复习"""
        for q in self._get_list(user_id):
            if q.id == question_id:
                q.reviewed = True
                q.review_count += 1
                break
        self._save(user_id)

    def get_weak_points(self, user_id: str, top_k: int = 5) -> List[str]:
        """获取薄弱知识点（按错题数排序）"""
        items = self._get_list(user_id)
        kp_count = defaultdict(int)
        for q in items:
            if q.knowledge:
                kp_count[q.knowledge] += 1
        if not kp_count:
            # 无知识点字段，按问题主题分组
            for q in items:
                kp_count[q.question[:20]] += 1
        sorted_kps = sorted(kp_count.items(), key=lambda x: -x[1])
        return [k for k, _ in sorted_kps[:top_k]]

    def stats(self, user_id: str) -> dict:
        """错题统计"""
        items = self._get_list(user_id)
        return {
            "total": len(items),
            "reviewed": sum(1 for q in items if q.reviewed),
            "unreviewed": sum(1 for q in items if not q.reviewed),
            "avg_score": sum(q.score for q in items) / len(items) if items else 0,
            "weak_points": self.get_weak_points(user_id),
        }

    def _save(self, user_id: str):
        items = self._get_list(user_id)
        path = self._path(user_id)
        try:
            with open(path, "w", encoding="utf-8") as fp:
                json.dump([q.to_dict() for q in items], fp, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.warning(f"保存错题本失败: {e}")

    def clear(self, user_id: str):
        self._cache[user_id] = []
        self._save(user_id)


# 单例
_book = None


def get_book() -> WrongBook:
    global _book
    if _book is None:
        _book = WrongBook()
    return _book


# ---------- 自测 ----------
if __name__ == "__main__":
    wb = WrongBook()
    wb.add("test", "求 lim sinx/x", "等于1", 30, knowledge="极限")
    wb.add("test", "Python 装饰器", "是函数", 20, knowledge="Python")
    wb.add("test", "积分公式", "∫x dx = x²/2", 100, knowledge="积分")  # 答对不算错题
    print("薄弱点:", wb.get_weak_points("test"))
    print("统计:", wb.stats("test"))
    print("所有错题:", len(wb.list_all("test")))