"""
统一测试入口
跑所有单元测试 + 集成测试
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

import io
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')


def main():
    print("=" * 60)
    print("多模态智能体 - 完整测试套件")
    print("=" * 60)

    results = []

    # 单元测试
    test_files = [
        ("tests.test_basic", "基础测试"),
        ("tests.test_emotion", "情感识别"),
        ("tests.test_memory", "记忆模块"),
        ("tests.test_profile", "学习者画像"),
        ("tests.test_wrongbook", "错题本"),
        ("tests.test_vlm", "VLM模块"),
    ]

    for module_name, display_name in test_files:
        print(f"\n>>> {display_name}")
        try:
            module = __import__(module_name, fromlist=["run_all"])
            module.run_all()
            results.append((display_name, "PASS"))
        except Exception as e:
            print(f"[FAIL] {display_name}: {e}")
            results.append((display_name, "FAIL"))

    # 集成测试
    print(f"\n>>> 集成测试")
    try:
        from tests.test_integration import run_all as integration_run
        integration_run()
        results.append(("集成测试", "PASS"))
    except Exception as e:
        print(f"[FAIL] 集成测试: {e}")
        results.append(("集成测试", "FAIL"))

    # 汇总
    print("\n" + "=" * 60)
    print("测试汇总")
    print("=" * 60)
    passed = sum(1 for _, s in results if s == "PASS")
    total = len(results)
    for name, status in results:
        icon = "[OK]" if status == "PASS" else "[FAIL]"
        print(f"  {icon} {name}")
    print(f"\n通过率: {passed}/{total}")
    print("=" * 60)

    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())