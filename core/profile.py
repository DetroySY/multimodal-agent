"""
学习者画像模块
- 记录用户学习行为：知识点掌握、情感趋势、学习时长、错题统计
- 生成画像摘要，注入到 LLM prompt 实现个性化
"""
from __future__ import annotations

import json
import time
from collections import defaultdict, deque
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from loguru import logger

from config import settings


@dataclass
class LearnerProfile:
    """单个学习者画像"""
    user_id: str = "default"
    knowledge_points: dict = field(default_factory=lambda: defaultdict(lambda: {"correct": 0, "wrong": 0}))
    emotion_history: deque = field(default_factory=lambda: deque(maxlen=50))
    interaction_count: int = 0
    last_active: float = 0
    weak_points: list = field(default_factory=list)
    strong_points: list = field(default_factory=list)
    total_study_time: float = 0.0  # 秒

    def update(self, data: dict):
        """更新画像（增量）"""
        self.interaction_count += 1
        self.last_active = time.time()

        if "last_emotion" in data:
            self.emotion_history.append({
                "ts": time.time(),
                "label": data["last_emotion"],
            })

        if "knowledge" in data and "correct" in data:
            kp = self.knowledge_points[data["knowledge"]]
            kp["correct" if data["correct"] else "wrong"] += 1

        # 重新计算薄弱点
        self._recompute_weak_strong()

    def _recompute_weak_strong(self):
        weak, strong = [], []
        for kp, stat in self.knowledge_points.items():
            total = stat["correct"] + stat["wrong"]
            if total < 3:  # 样本太少忽略
                continue
            accuracy = stat["correct"] / total
            if accuracy < 0.5:
                weak.append(kp)
            elif accuracy > 0.85:
                strong.append(kp)
        self.weak_points = weak[:5]
        self.strong_points = strong[:5]

    def summary(self, user_id: str = None) -> str:
        """生成画像摘要（注入 LLM prompt）"""
        if user_id and user_id != self.user_id:
            return ""

        parts = []
        parts.append(f"对话{self.interaction_count}次")
        if self.weak_points:
            parts.append(f"薄弱: {', '.join(self.weak_points)}")
        if self.strong_points:
            parts.append(f"擅长: {', '.join(self.strong_points)}")

        # 情感趋势
        if self.emotion_history:
            recent = list(self.emotion_history)[-10:]
            emo_dist = defaultdict(int)
            for e in recent:
                emo_dist[e["label"]] += 1
            dominant = max(emo_dist, key=emo_dist.get)
            parts.append(f"近期情绪以 {dominant} 为主")

        return "；".join(parts)

    def to_dict(self) -> dict:
        return {
            "user_id": self.user_id,
            "knowledge_points": dict(self.knowledge_points),
            "emotion_history": list(self.emotion_history),
            "interaction_count": self.interaction_count,
            "last_active": self.last_active,
            "weak_points": self.weak_points,
            "strong_points": self.strong_points,
            "total_study_time": self.total_study_time,
        }


class ProfileManager:
    """多用户画像管理（持久化到 JSON）"""

    def __init__(self, storage_dir: Optional[str] = None):
        self.storage_dir = Path(storage_dir or settings.MEMORY_DIR)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self._cache = {}
        self._load_all()

    def _profile_path(self, user_id: str) -> Path:
        return self.storage_dir / f"profile_{user_id}.json"

    def _load_all(self):
        """加载所有用户画像"""
        for f in self.storage_dir.glob("profile_*.json"):
            try:
                user_id = f.stem.replace("profile_", "")
                with open(f, "r", encoding="utf-8") as fp:
                    data = json.load(fp)
                profile = LearnerProfile(user_id=user_id)
                profile.interaction_count = data.get("interaction_count", 0)
                profile.knowledge_points = defaultdict(lambda: {"correct": 0, "wrong": 0}, data.get("knowledge_points", {}))
                profile.emotion_history = deque(data.get("emotion_history", []), maxlen=50)
                profile.last_active = data.get("last_active", 0)
                profile.weak_points = data.get("weak_points", [])
                profile.strong_points = data.get("strong_points", [])
                profile.total_study_time = data.get("total_study_time", 0)
                self._cache[user_id] = profile
            except Exception as e:
                logger.warning(f"加载画像失败 {f}: {e}")

    def get(self, user_id: str) -> LearnerProfile:
        if user_id not in self._cache:
            self._cache[user_id] = LearnerProfile(user_id=user_id)
        return self._cache[user_id]

    def save(self, user_id: str):
        profile = self.get(user_id)
        path = self._profile_path(user_id)
        try:
            with open(path, "w", encoding="utf-8") as fp:
                json.dump(profile.to_dict(), fp, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.warning(f"保存画像失败: {e}")

    def summary(self, user_id: str) -> str:
        return self.get(user_id).summary(user_id)

    def update(self, user_id: str, data: dict):
        profile = self.get(user_id)
        profile.update(data)
        self.save(user_id)


# 单例
_manager = None


def get_manager() -> ProfileManager:
    global _manager
    if _manager is None:
        _manager = ProfileManager()
    return _manager


# ---------- 自测 ----------
if __name__ == "__main__":
    pm = ProfileManager()
    p = pm.get("test_user")
    p.update({"knowledge": "微积分", "correct": True})
    p.update({"knowledge": "微积分", "correct": False})
    p.update({"knowledge": "微积分", "correct": False})
    p.update({"knowledge": "Python", "correct": True})
    p.update({"knowledge": "Python", "correct": True})
    print("画像:", p.summary())
    print("薄弱:", p.weak_points)
    print("擅长:", p.strong_points)