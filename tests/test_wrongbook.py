"""
错题本单元测试
"""
import sys
import tempfile
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))


def test_add_and_list():
    from core.wrongbook import WrongBook

    with tempfile.TemporaryDirectory() as tmpdir:
        wb = WrongBook(storage_dir=tmpdir)
        wb.add("alice", "求极限", "1", 30, knowledge="微积分")
        wb.add("alice", "装饰器", "是函数", 20, knowledge="Python")
        wb.add("alice", "积分", "x²/2", 100, knowledge="微积分")  # 满分不算错题

        items = wb.list_all("alice")
        assert len(items) == 3  # 所有都记录
        print("  [OK] 错题添加与列表")


def test_weak_points():
    from core.wrongbook import WrongBook

    with tempfile.TemporaryDirectory() as tmpdir:
        wb = WrongBook(storage_dir=tmpdir)
        for _ in range(3):
            wb.add("u", "极限题1", "答错", 30, knowledge="极限")
        for _ in range(2):
            wb.add("u", "积分题", "答错", 40, knowledge="积分")
        wb.add("u", "Python", "答对", 100, knowledge="Python")

        weak = wb.get_weak_points("u")
        assert weak[0] == "极限", f"极限错题最多，应排第一: {weak}"
        print(f"  [OK] 薄弱点排序: {weak[:3]}")


def test_mark_reviewed():
    from core.wrongbook import WrongBook

    with tempfile.TemporaryDirectory() as tmpdir:
        wb = WrongBook(storage_dir=tmpdir)
        q = wb.add("u", "题", "答", 30)
        assert not q.reviewed

        wb.mark_reviewed("u", q.id)
        items = wb.list_all("u")
        assert items[0].reviewed
        assert items[0].review_count == 1
        print("  [OK] 标记已复习")


def test_only_unreviewed():
    from core.wrongbook import WrongBook

    with tempfile.TemporaryDirectory() as tmpdir:
        wb = WrongBook(storage_dir=tmpdir)
        q1 = wb.add("u", "题1", "答1", 30)
        wb.add("u", "题2", "答2", 40)
        wb.mark_reviewed("u", q1.id)

        un = wb.list_all("u", only_unreviewed=True)
        assert len(un) == 1
        assert un[0].question == "题2"
        print("  [OK] 仅查询未复习")


def test_stats():
    from core.wrongbook import WrongBook

    with tempfile.TemporaryDirectory() as tmpdir:
        wb = WrongBook(storage_dir=tmpdir)
        wb.add("u", "q1", "a1", 30)
        wb.add("u", "q2", "a2", 50)
        wb.add("u", "q3", "a3", 70)

        stats = wb.stats("u")
        assert stats["total"] == 3
        assert 0 < stats["avg_score"] < 100
        print(f"  [OK] 统计: {stats}")


def run_all():
    print("\n=== 错题本测试 ===")
    test_add_and_list()
    test_weak_points()
    test_mark_reviewed()
    test_only_unreviewed()
    test_stats()
    print("[PASS] 全部错题本测试通过")


if __name__ == "__main__":
    run_all()