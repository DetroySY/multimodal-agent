<div align="center">

# 🤖 Multimodal Learning Agent

### 基于 LangGraph + Qwen2.5-VL 的多模态智能学习伴侣

[![Python](https://img.shields.io/badge/Python-3.11+-blue.svg?style=flat-square)](https://www.python.org)
[![LangGraph](https://img.shields.io/badge/LangGraph-Multi--Agent-green.svg?style=flat-square)](https://langchain-ai.github.io/langgraph/)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg?style=flat-square)](LICENSE)
[![Status](https://img.shields.io/badge/Status-Active-success.svg?style=flat-square)]()
[![PRs Welcome](https://img.shields.io/badge/PRs-Welcome-brightgreen.svg?style=flat-square)]()

[English](README_EN.md) · [简体中文](README.md) · [架构文档](docs/ARCHITECTURE.md) · [更新日志](CHANGELOG.md)

**一个能"看见图像、听懂语音、感知情绪、记住历史"的 AI 学习伴侣**

[🚀 快速开始](#-快速开始) · [✨ 核心特性](#-核心特性) · [🏗️ 架构](#️-架构) · [📖 文档](#-文档) · [🤝 贡献](#-贡献)

</div>

---

## 📖 项目简介

**Multimodal Learning Agent** 是一个面向教育场景的多模态智能体，覆盖 **视觉理解 - 语音交互 - 情感感知 - 长期记忆 - 错题闭环** 全链路。

针对传统学习辅导的三大痛点：

| 痛点 | 解决方案 |
|------|---------|
| 视觉信息难解析 | VLM (Qwen2.5-VL) 看图答题、截图答疑 |
| 互动形式单一 | 语音 + 文字 + 图像三模态融合 |
| 学习进度难追踪 | 学习者画像 + 错题本 + 薄弱点分析 |

**对标岗位要求**：AI 智能体开发（VLM 多模态架构 / 语音-视觉关联推理 / 个性化情感交互 / 长对话能力）

---

## ✨ 核心特性

### 🎯 多智能体协作（LangGraph）
基于 LangGraph 状态机设计 **Understander → Router → Teacher / Quizzer / Feedbacker** 四类专精 Agent，意图分类自动调度，业务逻辑清晰可调试。

### 👁️ VLM 多模态视觉理解
集成 Qwen2.5-VL 实现"图像 + 文本"联合推理，支持看图答题、截图答疑、图表解析等场景。API / 本地双模式适配，硬件门槛降低 80%。

### 🎤 语音-视觉关联推理
Whisper 语音识别 + Edge-TTS 语音合成 + VLM 视觉理解三模态联动，实现"用户指着屏幕语音提问 → 识别语音 → 解析图像 → 联合推理"完整链路。

### 💗 情感自适应对话
8 类学习情感识别（confused / frustrated / curious / anxious...）+「情感标签 → 应对策略」映射表，动态调整 Prompt 风格与回复节奏。

> 例：识别到 frustrated → 自动切换为"先共情鼓励再讲题"模式

### 🧠 跨会话长期记忆
ChromaDB 向量库（长期语义）+ 滑动窗口（短期对话）双层架构，支持自动降级到内存模式保障离线可用性。

### 📊 业务闭环
学习者画像（知识点掌握度 / 薄弱点自动识别）+ 错题本（自动收集 / 复习跟踪），实现"答题 - 评估 - 错题 - 薄弱点 - 出题复习"完整学习飞轮。

### 🔌 22 个 API 路由
RESTful API + SSE 流式输出 + WebSocket 双向通信，6 套测试套件（单元 + 集成 + 端到端），Docker 一键部署。

---

## 🏗️ 架构

```
                    ┌─────────────────────────────────┐
                    │          用户接口层              │
                    │   Gradio UI  ·  FastAPI          │
                    └────────────────┬────────────────┘
                                     │
                        ┌────────────▼─────────────┐
                        │  MultimodalGraph         │
                        │  (LangGraph 工作流)        │
                        └────────────┬─────────────┘
                                     │
            ┌────────────┬───────────┼───────────┬────────────┐
            ▼            ▼           ▼           ▼            ▼
        ┌──────┐    ┌────────┐  ┌────────┐  ┌────────┐  ┌──────────┐
        │ 输入 │    │  多模态 │  │  情感  │  │  记忆  │  │  业务    │
        │ 路由 │ →  │  理解   │ → │  识别  │ → │  检索  │ → │  Agent   │
        └──────┘    └────────┘  └────────┘  └────────┘  └────┬─────┘
                                                            │
                              ┌──────────────┬──────────────┼──────────────┐
                              ▼              ▼              ▼              ▼
                          Teacher          Quizzer       Feedbacker     (Fallback)
                          讲题 Agent       出题 Agent     评估 Agent
                              └──────────────┬──────────────┘
                                             ▼
                                    组装回复 → TTS → 输出
```

**核心模块**：

```
core/
├── agent.py              # 单 Agent 编排（向后兼容）
├── langgraph_agent.py    # ⭐ LangGraph 多智能体协作
├── vlm_engine.py         # Qwen-VL 视觉理解
├── asr_engine.py         # Whisper 语音识别
├── tts_engine.py         # Edge-TTS 语音合成
├── emotion.py            # 8 类情感识别
├── memory.py             # 长短期记忆（自动降级）
├── profile.py            # 学习者画像
├── wrongbook.py          # 错题本
└── user_manager.py       # 多用户管理
```

详见 [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)

---

## 🚀 快速开始

### 📋 环境要求

- Python 3.11+
- ffmpeg（Whisper 需要）
- 4GB+ RAM（API 模式）

### 🔧 安装

```bash
# 1. 克隆仓库
git clone https://github.com/DetroySY/multimodal-agent.git
cd multimodal-agent

# 2. 安装依赖
pip install -r requirements.txt
```

### ⚙️ 配置

```bash
# 复制环境变量模板
cp .env.example .env

# 编辑 .env，至少配置一个 LLM API Key
# 推荐: 通义千问 (国内访问稳定)
DASHSCOPE_API_KEY=sk-your-key-here
VLM_MODEL=qwen-vl-max
LLM_MODEL=qwen-plus
```

> 💡 没有 API Key？也可以跑：情感识别、记忆、画像、错题本等离线模块独立工作

### ▶️ 启动

#### 方式 A：Gradio 可视化界面（推荐新手）

```bash
python main.py web --port 7860
```

打开 http://localhost:7860 体验完整功能。

#### 方式 B：FastAPI 后端服务

```bash
python main.py api
```

API 文档: http://localhost:8000/docs

#### 方式 C：Docker 一键启动

```bash
docker-compose up -d
# API → http://localhost:8000
# Web → http://localhost:7860
```

### 🧪 运行测试

```bash
# 单元测试（无需 API Key）
python tests/run_all.py

# 集成测试（需要 API Key）
python tests/test_integration.py
```

**测试覆盖**：
```
✅ 基础测试       配置 / 数据结构 / 情感 / 记忆
✅ 情感识别       8 类情感 × 多场景
✅ 记忆模块       短期窗口 + 长期降级 + 多用户隔离
✅ 学习者画像     薄弱点识别 + 持久化
✅ 错题本         排序 / 复习 / 统计
✅ VLM模块        编码 / 字节 / 异常处理
```

---

## 📖 文档

| 文档 | 说明 |
|------|------|
| [架构设计](docs/ARCHITECTURE.md) | 完整架构图、模块说明、扩展方向 |
| [API 文档](http://localhost:8000/docs) | FastAPI 自动生成的 Swagger 文档 |
| [更新日志](CHANGELOG.md) | 版本变更记录 |
| [贡献指南](CONTRIBUTING.md) | 如何参与项目开发 |

---

## 🎬 使用示例

### Python 调用

```python
from core.langgraph_agent import MultimodalGraph

# 初始化多智能体
graph = MultimodalGraph()

# 纯文本对话
result = graph.run(user_input="你好，能帮我讲讲Python装饰器吗?")
print(result["final_reply"])
print("情感:", result["emotion"]["label"])

# 看图答题
result = graph.run(
    user_input="这道题怎么解?",
    image_path="data/sample_images/math.png",
)
print(result["final_reply"])

# 语音 + 图像
result = graph.run(
    user_input="",
    image_path="data/sample_images/code.png",
    audio_path="question.wav",
)
```

### HTTP 调用

```bash
# 普通对话
curl -X POST http://localhost:8000/chat \
  -H "Content-Type: application/json" \
  -d '{"text": "你好", "user_id": "alice"}'

# 多模态上传
curl -X POST http://localhost:8000/chat_multimodal \
  -F "text=请帮我看看这道题" \
  -F "image=@test.png" \
  -F "audio=@question.wav"

# 流式对话（SSE）
curl -N -X POST http://localhost:8000/stream \
  -H "Content-Type: application/json" \
  -d '{"text": "讲解微积分", "user_id": "alice"}'
```

### WebSocket 流式

```javascript
const ws = new WebSocket("ws://localhost:8000/ws");
ws.onopen = () => ws.send(JSON.stringify({text: "你好", user_id: "alice"}));
ws.onmessage = (e) => {
  const msg = JSON.parse(e.data);
  if (msg.event === "token") process.stdout.write(msg.content);
  if (msg.event === "done") console.log("\n[完成]");
};
```

---

## 🛠️ 技术栈

| 层级 | 技术 |
|------|------|
| **多智能体** | LangGraph |
| **VLM** | Qwen2.5-VL (`qwen-vl-max`) |
| **LLM** | 通义千问 / OpenAI 兼容协议 |
| **ASR** | OpenAI Whisper |
| **TTS** | Edge-TTS（微软云，免费） |
| **向量库** | ChromaDB（自动降级到内存）|
| **后端** | FastAPI + Uvicorn |
| **前端** | Gradio |
| **部署** | Docker + docker-compose |
| **测试** | pytest 风格 + 自研 runner |

---

## 📊 项目数据

| 指标 | 数值 |
|------|------|
| 核心模块 | 9 个 |
| API 路由 | 22 个 |
| 测试套件 | 6 套 |
| 情感类别 | 8 类 |
| 部署方式 | 3 种（Web/API/Docker） |
| 文档语言 | 中英双语 |

---

## 🗺️ Roadmap

- [x] V0.1 - 核心架构（2026.06）
  - [x] LangGraph 多智能体协作
  - [x] Qwen-VL 视觉理解
  - [x] 8 类情感识别
  - [x] 学习者画像 + 错题本
  - [x] 22 个 API + Docker

- [ ] V0.2 - 工程增强（计划中）
  - [ ] Redis 缓存层
  - [ ] 多用户并发支持
  - [ ] WebSocket 流式增强
  - [ ] 监控埋点 + 成本统计

- [ ] V0.3 - 智能升级
  - [ ] 多模态生成（图像生成）
  - [ ] 数字人接入（参考 mvp_interview 项目）
  - [ ] 个性化推荐（基于画像出题）
  - [ ] 班级管理（教师视角）

- [ ] V1.0 - 生产化
  - [ ] Kubernetes 部署
  - [ ] 完整用户系统 + 鉴权
  - [ ] 性能优化（延迟 < 3s）
  - [ ] 多语言支持

---

## 🤝 贡献

欢迎贡献代码、报告 Bug、提出新功能建议！

- 🐛 [报告 Bug](https://github.com/DetroySY/multimodal-agent/issues/new?template=bug_report.md)
- 💡 [提出新功能](https://github.com/DetroySY/multimodal-agent/issues/new?template=feature_request.md)
- 🔧 [提交 PR](https://github.com/DetroySY/multimodal-agent/compare)

详见 [CONTRIBUTING.md](CONTRIBUTING.md)

---

## 📜 License

本项目基于 [MIT License](LICENSE) 开源。

---

## 🙏 致谢

- [LangGraph](https://github.com/langchain-ai/langgraph) - 多智能体编排框架
- [Qwen-VL](https://github.com/QwenLM/Qwen2.5-VL) - 视觉语言模型
- [OpenAI Whisper](https://github.com/openai/whisper) - 语音识别
- [Edge-TTS](https://github.com/rany2/edge-tts) - 语音合成
- [ChromaDB](https://github.com/chroma-core/chroma) - 向量数据库

---

## 📮 联系方式

- GitHub: [@DetroySY](https://github.com/DetroySY)
- Email: 1628960433@qq.com
- Issues: [GitHub Issues](https://github.com/DetroySY/multimodal-agent/issues)

---

<div align="center">

**⭐ 如果这个项目对你有帮助，请给个 Star！**

[![Star History Chart](https://api.star-history.com/svg?repos=DetroySY/multimodal-agent&type=Date)](https://star-history.com/#DetroySY/multimodal-agent)

Made with ❤️ by [DetroySY](https://github.com/DetroySY)

</div>