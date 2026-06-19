# 更新日志

本项目所有重要变更都会记录在此文件。格式基于 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)，
版本号遵循 [语义化版本](https://semver.org/lang/zh-CN/) 规范。

## [Unreleased]

### 计划中
- Redis 缓存层
- 多用户并发支持
- WebSocket 流式增强
- 监控埋点 + 成本统计

## [0.1.0] - 2026-06-19

### ✨ 新增
- **LangGraph 多智能体协作**：`Understander → Router → Teacher/Quizzer/Feedbacker` 四类专精 Agent
- **VLM 视觉理解**：Qwen2.5-VL 集成，API / 本地双模式
- **多模态融合**：Whisper 语音识别 + Edge-TTS 语音合成 + VLM 视觉理解三模态联动
- **8 类情感识别**：confused / frustrated / bored / curious / happy / neutral / anxious / excited
  - LLM 识别 + 关键词兜底双通道
  - 情感-策略映射表，自动调整 Prompt 风格
- **长短期记忆**：ChromaDB 长期语义 + 滑动窗口短期对话
  - 自动降级到内存模式（无需下载 Embedding 模型）
- **学习者画像**：知识点掌握度 / 薄弱点自动识别
- **错题本**：自动收集 / 复习跟踪 / 弱知识点分析
- **多用户管理**：注册 / 登录 / 角色权限
- **22 个 API 路由**：REST + SSE + WebSocket
- **Gradio 可视化界面**
- **Docker 一键部署**（`docker-compose up -d`）
- **6 套测试套件**：基础 / 情感 / 记忆 / 画像 / 错题本 / VLM
- **完整文档**：中英 README、架构文档、贡献指南

### 🐛 修复
- VLM `bytes` 输入时扩展名推断错误（返回 `image/.png`）
- ChromaDB 首次运行需下载 80MB Embedding 模型导致启动慢
- API 服务在缺少 API Key 时启动失败
- 情感识别「没明白」误判为 neutral

### 📦 依赖
- `langgraph` ≥ 0.0.30
- `openai` ≥ 1.0
- `chromadb` ≥ 0.4（可选，自动降级）
- `openai-whisper`（可选）
- `edge-tts` ≥ 6.1
- `fastapi` + `uvicorn`
- `gradio` ≥ 4.0

## [0.0.1] - 2026-05-15

### ✨ 新增
- 项目初始化
- 基础 Agent 框架
- Qwen-VL API 接入
- 简单对话接口

---

## 版本对照

| 版本 | 发布时间 | 主要特性 |
|------|---------|----------|
| 0.1.0 | 2026-06-19 | 多智能体 + 多模态 + 情感 + 记忆 + 业务闭环 |
| 0.0.1 | 2026-05-15 | 初始版本 |
