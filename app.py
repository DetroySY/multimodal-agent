"""
Gradio 演示界面
启动: python app.py
"""
from __future__ import annotations

import gradio as gr

from core.agent import MultimodalAgent, AgentRequest


# ---------- 全局 Agent ----------
agent = MultimodalAgent(user_id="gradio_user")


# ---------- 处理函数 ----------
def respond(
    message: str,
    history: list,
    image_path: str | None,
    audio_path: str | None,
):
    """处理一次对话"""
    req = AgentRequest(
        text=message or "",
        audio=audio_path,  # Gradio 录音输出文件路径
        image=image_path,
    )
    try:
        resp = agent.chat(req)
    except Exception as e:
        return f"❌ 出错了: {e}", None

    # 在文本回复里附加情感标签（让用户看到感知过程）
    emo = resp.emotion or {}
    emo_label = emo.get("label", "neutral")
    emo_emoji = {
        "confused": "🤔", "frustrated": "😣", "bored": "😴",
        "curious": "🧐", "happy": "😄", "neutral": "🙂",
        "anxious": "😰", "excited": "🤩",
    }.get(emo_label, "🙂")

    full_reply = f"{emo_emoji} **情感感知: {emo_label}**\n\n{resp.reply}"
    if resp.vlm_description:
        full_reply += f"\n\n<details><summary>📷 图像理解结果</summary>\n\n{resp.vlm_description}\n</details>"

    audio_out = resp.audio_path
    return full_reply, audio_out


# ---------- 自定义 UI ----------
with gr.Blocks(title="多模态智能体学习伴侣", theme=gr.themes.Soft()) as demo:
    gr.Markdown(
        """
        # 🤖 多模态智能学习伴侣
        > 基于 **VLM + 语音 + 情感感知 + 长对话记忆** 的 AI Agent

        💡 **支持能力**:
        - 📷 上传题目/截图 → 自动识别并讲解
        - 🎤 语音提问 → Whisper 转写 → 智能回复
        - 💗 实时感知学习情绪 → 调整讲解风格
        - 🧠 跨会话记忆 → 越用越懂你
        """
    )

    with gr.Row():
        with gr.Column(scale=1):
            img_in = gr.Image(type="filepath", label="📷 上传图片（题目/截图）")
            audio_in = gr.Audio(type="filepath", label="🎤 语音输入（可选）")
            with gr.Row():
                clear_btn = gr.Button("🗑️ 清空对话", variant="stop")
                reset_mem_btn = gr.Button("🧹 清除长期记忆", variant="stop")

        with gr.Column(scale=2):
            chatbot = gr.ChatInterface(
                fn=respond,
                additional_inputs=[img_in, audio_in],
                chatbot=gr.Chatbot(height=480, label="对话"),
                textbox=gr.Textbox(placeholder="输入你的问题（也可以配合图片/语音）...", label="消息"),
            )
            audio_out = gr.Audio(label="🔊 语音回复", autoplay=True)

    # 清空逻辑
    def clear_chat():
        agent.memory.clear()
        return None

    clear_btn.click(clear_chat, outputs=chatbot)
    reset_mem_btn.click(lambda: agent.memory.long_term.clear())

    gr.Markdown(
        """
        ---
        **🔧 技术栈**: Qwen-VL · Whisper · Edge-TTS · ChromaDB · OpenAI-Compatible API
        **📦 项目结构**: 见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)
        """
    )


if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=7860, share=False)