"""
快速演示脚本（无需配置 API Key 也能跑通流程）
演示 Agent 的多模态编排能力
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from core.agent import MultimodalAgent, AgentRequest
from core.memory import SessionMemory
from core.emotion import EmotionDetector


def demo_without_api():
    """无 API Key 演示（仅测试编排逻辑）"""
    print("=" * 60)
    print("演示 1: 短期对话记忆")
    print("=" * 60)
    mem = SessionMemory("demo_user", max_history=5)
    mem.add_message("user", "我想学Python")
    mem.add_message("assistant", "好的，我们先学基础语法")
    mem.add_message("user", "什么是列表推导式?")
    print(f"  历史记录: {len(mem.get_history())} 条")
    for m in mem.get_history():
        print(f"    [{m['role']}] {m['content']}")

    print("\n" + "=" * 60)
    print("演示 2: 情感识别")
    print("=" * 60)
    detector = EmotionDetector()
    samples = [
        "我懂了！原来是这样！",
        "烦死了，这个公式太难了",
        "为什么这个算法这么复杂啊？",
        "我好紧张，怕考试考不过",
        "今天天气不错",
    ]
    for s in samples:
        result = detector.detect_text(s)
        print(f"  '{s}' -> {result.label} ({result.intensity})")
        print(f"    策略: {result.strategy}")

    print("\n" + "=" * 60)
    print("演示 3: 完整 Agent（需要 API Key）")
    print("=" * 60)
    try:
        agent = MultimodalAgent(user_id="demo_user")
        resp = agent.chat(AgentRequest(text="你好，请介绍一下你自己"))
        print(f"  回复: {resp.reply[:200]}")
        print(f"  情感: {resp.emotion}")
    except ValueError as e:
        print(f"  [跳过] {e}")
        print("  提示: 在 .env 中配置 DASHSCOPE_API_KEY 后可启用 LLM 能力")

    print("\n[OK] 演示完成!")


if __name__ == "__main__":
    demo_without_api()