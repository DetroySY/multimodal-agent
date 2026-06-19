"""
用户管理（简化版）
- 基于用户名的注册/查找
- 不做密码加密（演示用，生产环境应替换为 OAuth / JWT）
- 自动关联画像、错题本、记忆
"""
from __future__ import annotations

import json
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional, List

from loguru import logger

from config import settings


@dataclass
class User:
    """用户"""
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    username: str = ""
    nickname: str = ""
    avatar: str = ""
    role: str = "student"     # student / teacher / admin
    grade: str = ""           # 年级/班级
    created_at: float = field(default_factory=time.time)
    last_login: float = 0
    total_sessions: int = 0
    preferences: dict = field(default_factory=dict)

    def to_dict(self):
        return self.__dict__.copy()


class UserManager:
    """用户管理（JSON 持久化）"""

    def __init__(self, storage_dir: Optional[str] = None):
        self.storage_dir = Path(storage_dir or settings.MEMORY_DIR)
        self.storage_dir.mkdir(parents=True, exist_ok=True)
        self.db_path = self.storage_dir / "users.json"
        self._users: dict = {}  # username -> User
        self._load()

    def _load(self):
        if not self.db_path.exists():
            return
        try:
            with open(self.db_path, "r", encoding="utf-8") as f:
                data = json.load(f)
            for username, info in data.items():
                self._users[username] = User(**info)
            logger.info(f"已加载 {len(self._users)} 个用户")
        except Exception as e:
            logger.warning(f"加载用户数据失败: {e}")

    def _save(self):
        try:
            data = {u: user.to_dict() for u, user in self._users.items()}
            with open(self.db_path, "w", encoding="utf-8") as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            logger.warning(f"保存用户数据失败: {e}")

    def register(
        self,
        username: str,
        nickname: str = "",
        role: str = "student",
        grade: str = "",
    ) -> User:
        """注册用户（用户名重复会抛错）"""
        if username in self._users:
            raise ValueError(f"用户名已存在: {username}")
        user = User(
            username=username,
            nickname=nickname or username,
            role=role,
            grade=grade,
        )
        self._users[username] = user
        self._save()
        logger.info(f"新用户注册: {username}")
        return user

    def login(self, username: str) -> Optional[User]:
        """登录（演示用，不校验密码）"""
        user = self._users.get(username)
        if user:
            user.last_login = time.time()
            user.total_sessions += 1
            self._save()
            logger.info(f"用户登录: {username}")
        else:
            logger.warning(f"用户不存在: {username}")
        return user

    def get(self, username: str) -> Optional[User]:
        return self._users.get(username)

    def get_or_create(self, username: str) -> User:
        """获取或自动注册"""
        if username not in self._users:
            return self.register(username)
        return self._users[username]

    def update_preferences(self, username: str, prefs: dict):
        if username in self._users:
            self._users[username].preferences.update(prefs)
            self._save()

    def list_users(self, role: str = None) -> List[User]:
        users = list(self._users.values())
        if role:
            users = [u for u in users if u.role == role]
        return sorted(users, key=lambda u: -u.last_login)

    def delete(self, username: str) -> bool:
        if username in self._users:
            del self._users[username]
            self._save()
            return True
        return False


# 单例
_manager = None


def get_user_manager() -> UserManager:
    global _manager
    if _manager is None:
        _manager = UserManager()
    return _manager


# ---------- 自测 ----------
if __name__ == "__main__":
    import tempfile
    with tempfile.TemporaryDirectory() as tmp:
        um = UserManager(storage_dir=tmp)
        alice = um.register("alice", "小爱", grade="高一")
        bob = um.register("bob", "阿波", role="teacher")
        print("注册:", alice.username, bob.username)

        user = um.login("alice")
        print("登录:", user.nickname, "sessions:", user.total_sessions)

        um.update_preferences("alice", {"theme": "dark", "voice": "male"})
        print("Alice 偏好:", alice.preferences)

        users = um.list_users()
        print("所有用户:", [u.username for u in users])