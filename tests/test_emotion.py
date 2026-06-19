"""
情感识别模块单元测试
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from core.emotion import EmotionDetector, EmotionResult, EMOTION_STRATEGY


def test_dataclass():
    emo = EmotionResult("happy", 0.85, "high", "策略")
    d = emo.to_dict()
    assert d["label"] == "happy"
    assert d["confidence"] == 0.85
    assert d["intensity"] == "high"
    print("  [OK] EmotionResult 数据结构")


def test_neutral_default():
    detector = EmotionDetector()
    r = detector.detect_text("")
    assert r.label == "neutral"

    r = detector.detect_text("今天天气不错")
    assert r.label == "neutral"
    print("  [OK] 中性情感检测")


def test_happy_detection():
    detector = EmotionDetector()
    samples = ["我懂了！原来是这样！", "明白了，谢谢", "太棒了！"]
    for s in samples:
        r = detector.detect_text(s)
        assert r.label == "happy", f"'{s}' 应该识别为 happy，实际 {r.label}"
    print(f"  [OK] happy 情感 ({len(samples)} 例)")


def test_frustrated_detection():
    detector = EmotionDetector()
    # 注意：避免用"搞不懂"等会冲突的关键词
    samples = ["烦死了", "崩溃", "气死", "难死了"]
    for s in samples:
        r = detector.detect_text(s)
        assert r.label == "frustrated", f"'{s}' 应为 frustrated，实际 {r.label}"
    print(f"  [OK] frustrated 情感 ({len(samples)} 例)")


def test_confused_detection():
    detector = EmotionDetector()
    samples = ["什么是装饰器?", "不懂啊", "没明白", "咋回事?"]
    for s in samples:
        r = detector.detect_text(s)
        assert r.label == "confused", f"'{s}' 应为 confused，实际 {r.label}"
    print(f"  [OK] confused 情感 ({len(samples)} 例)")


def test_anxious_detection():
    detector = EmotionDetector()
    samples = ["怎么办", "考试挂科了", "紧张", "担心考不过"]
    for s in samples:
        r = detector.detect_text(s)
        assert r.label == "anxious", f"'{s}' 应为 anxious，实际 {r.label}"
    print(f"  [OK] anxious 情感 ({len(samples)} 例)")


def test_strategy_mapping():
    """所有情感都应有应对策略"""
    for label in ["confused", "frustrated", "bored", "curious", "happy", "neutral", "anxious", "excited"]:
        assert label in EMOTION_STRATEGY, f"缺少 {label} 的策略"
        assert EMOTION_STRATEGY[label], f"{label} 策略为空"
    print("  [OK] 所有情感标签都有应对策略")


def test_intensity_levels():
    """强度判断正确"""
    detector = EmotionDetector()
    # 单个关键词 = medium
    r = detector.detect_text("烦")
    assert r.intensity in ("medium", "high")
    # 多个关键词 = high
    r = detector.detect_text("烦死了 崩溃 搞不懂 难死了")
    assert r.intensity == "high"
    print("  [OK] 强度分级")


def run_all():
    print("\n=== 情感识别测试 ===")
    test_dataclass()
    test_neutral_default()
    test_happy_detection()
    test_frustrated_detection()
    test_confused_detection()
    test_anxious_detection()
    test_strategy_mapping()
    test_intensity_levels()
    print("[PASS] 全部情感测试通过")


if __name__ == "__main__":
    run_all()