"""
学习者画像单元测试
"""
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))


def test_profile_basic():
    from core.profile import LearnerProfile, ProfileManager

    # 用临时目录隔离
    with tempfile.TemporaryDirectory() as tmpdir:
        pm = ProfileManager(storage_dir=tmpdir)
        p = pm.get("alice")

        # 模拟答题数据
        for _ in range(3):
            p.update({"knowledge": "微积分", "correct": False})
        for _ in range(5):
            p.update({"knowledge": "Python", "correct": True})

        assert "微积分" in p.weak_points
        assert "Python" in p.strong_points
        assert p.interaction_count == 8

        s = p.summary()
        assert "薄弱" in s or "擅长" in s
        print("  [OK] 画像自动识别薄弱/擅长点")


def test_profile_persistence():
    from core.profile import ProfileManager

    with tempfile.TemporaryDirectory() as tmpdir:
        pm1 = ProfileManager(storage_dir=tmpdir)
        p = pm1.get("bob")
        for _ in range(3):
            p.update({"knowledge": "线代", "correct": False})
        pm1.save("bob")

        # 重新加载
        pm2 = ProfileManager(storage_dir=tmpdir)
        p2 = pm2.get("bob")
        assert p2.interaction_count == 3
        assert "线代" in p2.weak_points
        print("  [OK] 画像持久化")


def test_emotion_trend():
    from core.profile import LearnerProfile

    p = LearnerProfile(user_id="emotion_test")
    for e in ["frustrated", "frustrated", "anxious", "frustrated"]:
        p.update({"last_emotion": e})
    s = p.summary()
    assert "frustrated" in s or "挫败" in s or "情绪" in s
    print("  [OK] 情感趋势分析")


def run_all():
    print("\n=== 学习者画像测试 ===")
    test_profile_basic()
    test_profile_persistence()
    test_emotion_trend()
    print("[PASS] 全部画像测试通过")


if __name__ == "__main__":
    run_all()