# 🤖 多模态智能体学习伴侣 (Multimodal Learning Agent)

> 基于 **VLM + 语音 + 情感感知 + 长对话记忆 + 多智能体协作** 的 AI Agent
> 对应岗位: **AI 智能体开发**

## ✨ 核心能力

| 能力 | 实现模块 | 对应岗位要求 |
|------|----------|--------------|
| 📷 **VLM 多模态架构** | `vlm_engine.py` Qwen-VL | VLM 多模态智能体架构 |
| 🎤 **语音-视觉关联推理** | `asr/tts/vlm_engine` | 视觉信息解析+语音指令推理 |
| 💗 **情感交互** | `emotion.py` 8类情感+策略映射 | 个性化对话策略与情感交互 |
| 🧠 **长对话记忆** | `memory.py` 滑动窗口+向量库 | 上下文理解与长对话能力 |
| 🤖 **多智能体协作** | `langgraph_agent.py` LangGraph | Agent架构设计（加分项）|
| 📊 **学习者画像** | `profile.py` 知识点掌握/情感趋势 | 业务深度（加分项）|
| 📝 **错题本** | `wrongbook.py` 自动收集/薄弱点 | 完整闭环（加分项）|
| 🔌 **22 个 API** | FastAPI REST + SSE + WebSocket | 工程能力（加分项）|

## 📁 项目结构

```
multimodal-agent/
├── config.py / main.py / app.py
├── requirements.txt / .env.example / Dockerfile
├── docker-compose.yml / .dockerignore
│
├── core/                              # 核心 9 大模块
│   ├── agent.py                       # 单 Agent 编排
│   ├── langgraph_agent.py             # ⭐ LangGraph 多智能体
│   ├── vlm_engine.py                  # VLM 视觉理解（API/Local）
│   ├── asr_engine.py                  # Whisper 语音识别
│   ├── tts_engine.py                  # Edge-TTS 语音合成
│   ├── emotion.py                     # 8类情感识别
│   ├── memory.py                      # 长短期记忆（自动降级）
│   ├── profile.py                     # ⭐ 学习者画像
│   ├── wrongbook.py                   # ⭐ 错题本
│   └── user_manager.py                # ⭐ 多用户管理
│
├── api/server.py                      # 22 个 API 路由
│                                       # REST + SSE + WebSocket
│
├── tests/                             # 6 个测试套件
│   ├── test_basic.py                  # 基础 + 配置
│   ├── test_emotion.py                # 情感识别 8 类
│   ├── test_memory.py                 # 短期/长期记忆
│   ├── test_profile.py                # 画像持久化
│   ├── test_wrongbook.py              # 错题本
│   ├── test_vlm.py                    # VLM 编码
│   └── test_integration.py            # 端到端（需 API Key）
│
├── scripts/
│   ├── run_demo.py                    # 离线演示
│   └── gen_sample_images.py           # 生成测试图
│
├── data/sample_images/                # 测试图片
└── docs/ARCHITECTURE.md
```

## 🚀 快速开始

### 1. 安装
```bash
cd multimodal-agent
pip install -r requirements.txt
```

### 2. 配置
```bash
cp .env.example .env
# 编辑 .env，填入 DASHSCOPE_API_KEY 或 OPENAI_API_KEY
```

### 3. 启动

#### 方式 A：Gradio 可视化
```bash
py -3 main.py web --port 7860
```

#### 方式 B：FastAPI 服务（22个API）
```bash
py -3 main.py api
# 文档: http://localhost:8000/docs
```

#### 方式 C：Docker 一键启动
```bash
docker-compose up -d
# API: http://localhost:8000
# Web: http://localhost:7860
```

### 4. 跑测试
```bash
py -3 tests/run_all.py
```

## 🔌 API 路由一览

### 对话
- `POST /chat` - 普通对话
- `POST /chat_multimodal` - 多模态（文本+图片+语音）
- `POST /stream` - SSE 流式
- `WS /ws` - WebSocket 双向流式

### 学习者画像
- `GET /profile/{user_id}` - 获取画像
- `POST /profile/{user_id}/update` - 更新知识点
- `GET /profile/{user_id}/summary` - 画像摘要

### 错题本
- `GET /wrongbook/{user_id}` - 错题列表
- `POST /wrongbook/{user_id}/add` - 主动添加
- `POST /wrongbook/{user_id}/review/{qid}` - 标记已复习
- `GET /wrongbook/{user_id}/weak_points` - 薄弱知识点

### 用户管理
- `POST /user/register` - 注册
- `POST /user/login` - 登录
- `GET /user/{username}` - 用户信息
- `GET /users` - 用户列表

## 🧪 测试结果

```
[OK] 基础测试      (配置/数据结构/记忆/情感)
[OK] 情感识别       8类情感 × 多场景
[OK] 记忆模块       短期窗口+长期降级+多用户隔离
[OK] 学习者画像      薄弱/擅长自动识别+持久化
[OK] 错题本         排序/复习/统计
[OK] VLM模块        编码/字节/异常
```

## 🛠️ 技术栈

| 层 | 技术 |
|----|------|
| 多智能体 | LangGraph |
| VLM | Qwen2.5-VL (qwen-vl-max) |
| LLM | 通义千问 / OpenAI 兼容协议 |
| ASR | OpenAI Whisper |
| TTS | Edge-TTS |
| 向量库 | ChromaDB（自动降级到内存）|
| 前端 | Gradio |
| 后端 | FastAPI + Uvicorn |
| 部署 | Docker + docker-compose |

## 📈 进阶用法

### 调用多智能体工作流
```python
from core.langgraph_agent import MultimodalGraph

graph = MultimodalGraph()
result = graph.run(
    user_input="讲讲微积分",
    image_path="data/sample_images/math.png",
    user_id="alice",
)
print("回复:", result["final_reply"])
print("意图:", result["intent"])  # ask / quiz / answer / chat
print("情感:", result["emotion"])
```

### 用户管理
```python
from core.user_manager import get_user_manager

um = get_user_manager()
alice = um.register("alice", "小爱", grade="高一")
um.update_preferences("alice", {"theme": "dark", "voice": "male"})
```

### HTTP 流式调用
```bash
curl -N -X POST http://localhost:8000/stream \
  -H "Content-Type: application/json" \
  -d '{"text": "讲解Python装饰器", "user_id": "alice"}'
```

## 💼 简历描述

> **多模态智能学习 Agent** | Python · LangGraph · Qwen-VL · Whisper · FastAPI
>
> - **多模态架构**：基于 LangGraph 设计"理解-教学-反馈"三 Agent 协作流程，覆盖图像/语音/文本输入
> - **VLM 视觉理解**：集成 Qwen2.5-VL 实现"看图答题"，支持本地/云端双模式
> - **情感自适应**：8 类学习情感识别 + 应对策略映射，动态调整 Prompt 风格
> - **长期记忆**：ChromaDB 向量库 + 滑动窗口，跨会话保持学习者画像
> - **错题闭环**：自动收集错题 → 知识点薄弱点 → 智能出题复习
> - **工程化**：22 个 RESTful API + SSE 流式 + WebSocket 双向通信 + Docker 部署
> - **测试完备**：6 个测试套件，覆盖单元/集成/端到端场景

## 📄 License

MIT