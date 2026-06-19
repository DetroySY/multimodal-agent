"""
记忆模块单元测试
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.memory import SessionMemory, LongTermMemory, Message


def test_message_dataclass():
    m = Message(role="user", content="test", metadata={"k": "v"})
    assert m.role == "user"
    assert m.metadata["k"] == "v"
    print("  [OK] Message 数据结构")


def test_short_term_memory():
    mem = SessionMemory("test_short", max_history=5)
    for i in range(7):
        mem.add_message("user", f"msg-{i}")
    history = mem.get_history()
    assert len(history) == 5, f"应保留最近5条，实际 {len(history)}"
    assert history[-1]["content"] == "msg-6"
    assert history[0]["content"] == "msg-2"
    print("  [OK] 短期记忆滑动窗口")


def test_get_history_last_n():
    mem = SessionMemory("test_last_n", max_history=10)
    for i in range(5):
        mem.add_message("user", f"msg-{i}")
    last2 = mem.get_history(last_n=2)
    assert len(last2) == 2
    assert last2[-1]["content"] == "msg-4"
    print("  [OK] get_history(last_n) 参数")


def test_long_term_fallback():
    """长期记忆降级模式（无网络/无 chromadb 时）"""
    mem = LongTermMemory("test_fallback_user")
    mem._fallback = []  # 强制降级模式
    mem.add("Python 装饰器是高级特性")
    mem.add("列表推导式可以简化代码")
    results = mem.search("装饰器")
    assert len(results) >= 1
    assert any("装饰器" in r["text"] for r in results)
    print("  [OK] 长期记忆降级模式")


def test_clear_memory():
    mem = SessionMemory("test_clear", max_history=5)
    mem.add_message("user", "测试1")
    mem.add_message("user", "测试2")
    mem.clear()
    assert len(mem.get_history()) == 0
    print("  [OK] 清空记忆")


def test_user_isolation():
    """不同用户的记忆隔离"""
    mem1 = SessionMemory("user_a")
    mem2 = SessionMemory("user_b")
    mem1.add_message("user", "用户A的消息")
    mem2.add_message("user", "用户B的消息")
    assert len(mem1.get_history()) == 1
    assert len(mem2.get_history()) == 1
    assert mem1.get_history()[0]["content"] != mem2.get_history()[0]["content"]
    print("  [OK] 多用户隔离")


def run_all():
    print("\n=== 记忆模块测试 ===")
    test_message_dataclass()
    test_short_term_memory()
    test_get_history_last_n()
    test_long_term_fallback()
    test_clear_memory()
    test_user_isolation()
    print("[PASS] 全部记忆测试通过")


if __name__ == "__main__":
    run_all()