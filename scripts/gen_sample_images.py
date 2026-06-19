"""
生成示例图片（用于测试多模态Agent）
依赖: pip install Pillow
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


def _font(size=24):
    # Windows 自带中文字体
    candidates = [
        "C:/Windows/Fonts/msyh.ttc",
        "C:/Windows/Fonts/simhei.ttf",
        "C:/Windows/Fonts/simsun.ttc",
    ]
    for c in candidates:
        if Path(c).exists():
            try:
                return ImageFont.truetype(c, size)
            except Exception:
                pass
    return ImageFont.load_default()


def make_math_problem(path: Path):
    img = Image.new("RGB", (640, 360), "white")
    d = ImageDraw.Draw(img)
    d.rectangle([20, 20, 620, 340], outline="black", width=2)
    f = _font(28)
    d.text((50, 60), "数学题：求下列极限", fill="black", font=f)
    d.text((80, 130), "lim(x→0)  sin(x) / x  =  ?", fill="black", font=f)
    d.text((50, 220), "提示：用洛必达法则或重要极限", fill="gray", font=_font(20))
    img.save(path)
    print(f"[OK] 生成: {path}")


def make_code_snippet(path: Path):
    img = Image.new("RGB", (640, 360), "#1e1e1e")
    d = ImageDraw.Draw(img)
    f = _font(20)
    code = [
        "def fibonacci(n):",
        "    if n < 2:",
        "        return n",
        "    a, b = 0, 1",
        "    for _ in range(n - 1):",
        "        a, b = b, a + b",
        "    return b",
        "",
        "print(fibonacci(10))",
    ]
    for i, line in enumerate(code):
        d.text((40, 30 + i * 30), line, fill="#d4d4d4", font=f)
    img.save(path)
    print(f"[OK] 生成: {path}")


def make_english_text(path: Path):
    img = Image.new("RGB", (640, 360), "white")
    d = ImageDraw.Draw(img)
    f = _font(26)
    d.text((50, 100), "Please translate the following", fill="black", font=f)
    d.text((50, 150), "sentence into Chinese:", fill="black", font=f)
    d.text((50, 220), '"Knowledge is power."', fill="blue", font=f)
    img.save(path)
    print(f"[OK] 生成: {path}")


if __name__ == "__main__":
    base = Path(__file__).parent.parent / "data" / "sample_images"
    base.mkdir(parents=True, exist_ok=True)
    make_math_problem(base / "math.png")
    make_code_snippet(base / "code.png")
    make_english_text(base / "english.png")
    print(f"\n已生成示例图片到: {base}")