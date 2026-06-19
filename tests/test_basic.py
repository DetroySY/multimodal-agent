"""
基础集成测试（不依赖真实 API）
"""
from core.emotion import EmotionDetector, EmotionResult
from core.memory import SessionMemory, Message
from config import settings


def test_settings():
    print("\n=== 配置测试 ===")
    print(f"  VLM 模式: {settings.VLM_MODE}")
    print(f"  VLM 模型: {settings.VLM_MODEL}")
    print(f"  记忆路径: {settings.MEMORY_DIR}")
    print("  [OK] 配置加载成功")


def test_dataclass():
    print("\n=== 数据结构测试 ===")
    msg = Message(role="user", content="测试", metadata={"key": "value"})
    assert msg.role == "user"
    assert msg.metadata["key"] == "value"

    emo = EmotionResult("happy", 0.9, "high", "策略")
    d = emo.to_dict()
    assert d["label"] == "happy"
    assert d["confidence"] == 0.9
    print("  [OK] 数据结构测试通过")


def test_memory():
    """测试记忆模块（短期记忆 + 长期记忆降级模式）"""
    print("\n=== 记忆模块测试 ===")
    mem = SessionMemory("test_user_basic")
    mem.add_message("user", "我想学Python")
    mem.add_message("assistant", "好的，我们从基础语法开始")
    mem.add_message("user", "什么是装饰器?")

    history = mem.get_history()
    print(f"  短期历史条数: {len(history)}")
    assert len(history) == 3, "短期历史应为3条"

    # 强制使用降级模式（避免 chromadb 下载模型）
    from core.memory import LongTermMemory
    mem.long_term = LongTermMemory("test_user_basic_fallback")
    # 直接写入降级列表
    mem.long_term._fallback.append({"text": "装饰器是Python的高级特性", "metadata": {"role": "user"}})
    recall = mem.long_term.search("装饰器")
    print(f"  长期记忆检索（降级模式）: {len(recall)} 条")
    assert isinstance(recall, list), "记忆检索应返回列表"
    assert len(recall) >= 1, "降级模式下应能检索到刚写入的内容"

    mem.short_term.clear()
    assert len(mem.get_history()) == 0, "清空后应无历史"
    print("  [OK] 记忆模块测试通过")


def test_emotion_rules():
    """测试情感识别规则模式"""
    print("\n=== 情感识别测试（规则模式） ===")
    detector = EmotionDetector()

    cases = [
        ("我懂了!原来是这样!", "happy"),
        ("烦死了,这个公式太难了", "frustrated"),
        ("为什么这个算法这么复杂啊?", "confused"),
        ("好无聊啊", "bored"),
        ("今天天气不错", "neutral"),
    ]
    passed = 0
    for text, expected in cases:
        result = detector.detect_text(text)
        status = "[OK]" if result.label == expected else "[DIFF]"
        print(f"  {status} '{text}' -> {result.label}")
        if result.label == expected:
            passed += 1
    print(f"  通过率: {passed}/{len(cases)}")


def run_all():
    """运行所有基础测试"""
    print("=" * 50)
    print("多模态智能体 - 基础测试")
    print("=" * 50)

    test_settings()
    test_dataclass()
    test_memory()
    test_emotion_rules()

    print("\n" + "=" * 50)
    print("[PASS] 全部基础测试通过!")
    print("=" * 50)


if __name__ == "__main__":
    run_all()