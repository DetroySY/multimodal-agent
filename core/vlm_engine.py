"""
VLM 视觉理解引擎
支持两种模式:
- api:   调用通义千问VL/OpenAI (推荐，零门槛)
- local: 本地加载Qwen2.5-VL (需要GPU)
"""
from __future__ import annotations

import base64
from pathlib import Path
from typing import Optional, Union

from loguru import logger

from config import settings


class VLMEngine:
    """视觉语言模型统一接口"""

    def __init__(self, mode: Optional[str] = None, model: Optional[str] = None):
        self.mode = mode or settings.VLM_MODE
        self.model = model or settings.VLM_MODEL

        if self.mode == "api":
            self._init_api()
        elif self.mode == "local":
            self._init_local()
        else:
            raise ValueError(f"Unknown VLM mode: {self.mode}")

    # ---------- 初始化 ----------
    def _init_api(self):
        from openai import OpenAI

        if not settings.api_key:
            raise ValueError(
                "未配置 API Key，请在 .env 中设置 DASHSCOPE_API_KEY 或 OPENAI_API_KEY"
            )
        self.client = OpenAI(api_key=settings.api_key, base_url=settings.api_base)
        logger.info(f"VLM API 初始化完成 | model={self.model} | base={settings.api_base}")

    def _init_local(self):
        try:
            import torch
            from transformers import Qwen2_5_VLForConditionalGeneration, AutoProcessor
        except ImportError:
            raise ImportError("本地模式需要安装 torch 和 transformers: pip install torch transformers accelerate")

        logger.info(f"正在加载本地 VLM: {self.model}")
        self.model_obj = Qwen2_5_VLForConditionalGeneration.from_pretrained(
            self.model, torch_dtype=torch.float16, device_map="auto"
        )
        self.processor = AutoProcessor.from_pretrained(self.model)
        logger.info("本地 VLM 加载完成")

    # ---------- 核心接口 ----------
    def understand(
        self,
        image: Union[str, Path, bytes],
        prompt: str = "请详细描述这张图片的内容",
        system: Optional[str] = None,
    ) -> str:
        """
        理解图片内容
        :param image: 图片路径 / bytes / data URL
        :param prompt: 用户问题
        :param system: 系统提示词
        """
        if self.mode == "api":
            return self._understand_api(image, prompt, system)
        return self._understand_local(image, prompt, system)

    # ---------- API 模式 ----------
    def _encode_image(self, image: Union[str, Path, bytes]) -> str:
        if isinstance(image, (str, Path)):
            path = Path(image)
            if not path.exists():
                raise FileNotFoundError(f"图片不存在: {path}")
            with open(path, "rb") as f:
                data = f.read()
            ext = path.suffix.lower().lstrip(".") or "png"
        else:
            data = image
            ext = "png"  # bytes 默认按 png 处理
        b64 = base64.b64encode(data).decode("utf-8")
        return f"data:image/{ext};base64,{b64}"

    def _understand_api(self, image, prompt, system):
        image_url = self._encode_image(image)
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({
            "role": "user",
            "content": [
                {"type": "image_url", "image_url": {"url": image_url}},
                {"type": "text", "text": prompt},
            ],
        })
        resp = self.client.chat.completions.create(
            model=self.model,
            messages=messages,
            max_tokens=1024,
        )
        return resp.choices[0].message.content.strip()

    # ---------- 本地模式 ----------
    def _understand_local(self, image, prompt, system):
        from PIL import Image
        from qwen_vl_utils import process_vision_info

        img = Image.open(image).convert("RGB") if not isinstance(image, bytes) else Image.open(image).convert("RGB")
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({
            "role": "user",
            "content": [
                {"type": "image", "image": img},
                {"type": "text", "text": prompt},
            ],
        })

        text = self.processor.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        image_inputs, video_inputs = process_vision_info(messages)
        inputs = self.processor(
            text=[text], images=image_inputs, videos=video_inputs,
            padding=True, return_tensors="pt"
        ).to(self.model_obj.device)

        generated = self.model_obj.generate(**inputs, max_new_tokens=512)
        trimmed = [o[len(i):] for i, o in zip(inputs.input_ids, generated)]
        return self.processor.batch_decode(trimmed, skip_special_tokens=True)[0]


# ---------- 便捷测试 ----------
if __name__ == "__main__":
    from config import IMAGE_DIR
    # 简单自测：列出示例图片
    samples = list(IMAGE_DIR.glob("*"))
    if samples:
        vlm = VLMEngine()
        result = vlm.understand(samples[0], "这张图片里有什么?")
        print("VLM 输出:", result)
    else:
        print(f"在 {IMAGE_DIR} 放一张测试图片后再运行")