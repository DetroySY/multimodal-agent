"""
VLM 模块单元测试（无需真实 API）
"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))


def test_image_encoding():
    """图片编码逻辑"""
    from core.vlm_engine import VLMEngine
    import tempfile, base64
    from PIL import Image

    # 创建测试图片
    img = Image.new("RGB", (100, 100), color="red")
    tmp = tempfile.NamedTemporaryFile(suffix=".png", delete=False)
    img.save(tmp.name)

    vlm = VLMEngine.__new__(VLMEngine)  # 不调 __init__
    encoded = vlm._encode_image(tmp.name)
    assert encoded.startswith("data:image/")
    assert "base64," in encoded
    # 验证 base64 可解码
    payload = encoded.split(",", 1)[1]
    decoded = base64.b64decode(payload)
    assert len(decoded) > 0
    print("  [OK] 图片 base64 编码")


def test_bytes_encoding():
    """bytes 输入编码"""
    from core.vlm_engine import VLMEngine
    import base64

    fake_bytes = b"\x89PNG\r\n\x1a\n" + b"\x00" * 100

    vlm = VLMEngine.__new__(VLMEngine)
    encoded = vlm._encode_image(fake_bytes)
    assert "base64," in encoded
    # bytes 默认按 png 编码
    assert "image/png" in encoded
    print("  [OK] bytes 类型编码")


def test_file_not_found():
    """文件不存在报错"""
    from core.vlm_engine import VLMEngine

    vlm = VLMEngine.__new__(VLMEngine)
    try:
        vlm._encode_image("/nonexistent/path.png")
        assert False, "应抛出异常"
    except FileNotFoundError:
        print("  [OK] 文件不存在时正确报错")


def run_all():
    print("\n=== VLM 模块测试 ===")
    test_image_encoding()
    test_bytes_encoding()
    test_file_not_found()
    print("[PASS] 全部 VLM 测试通过")


if __name__ == "__main__":
    run_all()