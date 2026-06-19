"""
集成测试（需要 API Key 才跑得通完整流程）
跑法: py -3 tests/test_integration.py
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from config import settings


def check_api_configured():
    if not settings.api_key:
        print("[SKIP] 未配置 API Key，跳过集成测试")
        print("       在 .env 中设置 DASHSCOPE_API_KEY 或 OPENAI_API_KEY 后可启用")
        return False
    return True


def test_full_chat():
    """端到端对话"""
    if not check_api_configured():
        return

    from core.langgraph_agent import MultimodalGraph

    print("\n=== 端到端对话测试 ===")
    graph = MultimodalGraph()

    # 测试1：纯文本
    out = graph.run(user_input="你好，请介绍一下你自己")
    assert "final_reply" in out
    print(f"  [OK] 文本对话: {out['final_reply'][:80]}...")
    print(f"       意图: {out.get('intent')}, 情感: {out.get('emotion', {}).get('label')}")

    # 测试2：图片
    sample_img = settings.IMAGE_DIR / "math.png"
    if sample_img.exists():
        out = graph.run(user_input="这道题怎么解?", image_path=str(sample_img))
        print(f"  [OK] 多模态对话: {out['final_reply'][:80]}...")
        print(f"       意图: {out.get('intent')}")
    else:
        print("  [SKIP] 示例图片不存在，跳过图片测试")


def test_profile_integration():
    """画像与 Agent 集成"""
    if not check_api_configured():
        return

    from core.profile import get_manager
    import tempfile

    print("\n=== 画像集成测试 ===")
    pm = get_manager()
    p = pm.get("integration_user")

    for _ in range(3):
        p.update({"knowledge": "高数", "correct": False})
        p.update({"knowledge": "Python", "correct": True})

    summary = pm.summary("integration_user")
    print(f"  画像: {summary}")
    assert summary, "画像摘要应非空"
    print("  [OK] 画像生成")


def test_wrongbook_integration():
    """错题本与 Agent 集成"""
    if not check_api_configured():
        return

    from core.wrongbook import get_book

    print("\n=== 错题本集成测试 ===")
    wb = get_book()
    wb.clear("integration_user")
    wb.add("integration_user", "测试题", "测试答案", 30, knowledge="测试")
    stats = wb.stats("integration_user")
    print(f"  错题统计: {stats}")
    assert stats["total"] == 1
    print("  [OK] 错题本写入与统计")


def run_all():
    print("=" * 60)
    print("集成测试 (需要 API Key)")
    print("=" * 60)
    test_full_chat()
    test_profile_integration()
    test_wrongbook_integration()
    print("\n[PASS] 集成测试完成")


if __name__ == "__main__":
    run_all()