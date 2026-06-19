# 贡献指南

感谢你愿意为 **Multimodal Learning Agent** 贡献代码 / 文档 / Issue！

## 📋 行为准则

- 友善、尊重、有建设性
- 聚焦问题本身，避免人身攻击
- 接受不同意见，理性讨论

## 🐛 报告 Bug

1. 搜索 [已有 Issues](https://github.com/DetroySY/multimodal-agent/issues) 避免重复
2. 使用 [Bug Report 模板](.github/ISSUE_TEMPLATE/bug_report.md)
3. 提供完整的复现步骤、环境信息、相关日志
4. **请勿在 Issue 中粘贴 API Key**

## 💡 提出新功能

1. 先开 Issue 讨论，确认方向后再写代码
2. 使用 [Feature Request 模板](.github/ISSUE_TEMPLATE/feature_request.md)
3. 说明动机、提案方案、对现有模块的影响

## 🔧 提交 PR

### 工作流

```bash
# 1. Fork 并克隆
git clone https://github.com/<your-name>/multimodal-agent.git
cd multimodal-agent

# 2. 创建特性分支
git checkout -b feat/your-feature

# 3. 开发 + 测试
pip install -r requirements.txt
python tests/run_all.py

# 4. 提交
git add .
git commit -m "feat: 描述你的改动"
git push origin feat/your-feature

# 5. 在 GitHub 上创建 PR
```

### 提交信息规范

参考 [Conventional Commits](https://www.conventionalcommits.org/)：

| 前缀 | 用途 | 示例 |
|------|------|------|
| `feat` | 新功能 | `feat: 添加 Redis 缓存层` |
| `fix` | Bug 修复 | `fix: 修复 VLM bytes 编码 bug` |
| `docs` | 文档 | `docs: 完善 README 部署章节` |
| `test` | 测试 | `test: 补充 memory 模块测试` |
| `refactor` | 重构 | `refactor: 拆分 emotion.py 策略表` |
| `chore` | 杂项 | `chore: 升级 langgraph 到 0.2` |
| `perf` | 性能 | `perf: 缓存 Embedding 计算` |

### 代码规范

- **Python**: 遵循 PEP 8，使用类型注解
- **格式化**: 推荐 `black` + `isort`
- **类型检查**: 关键路径添加 type hint
- **文档**: 公开函数必须写 docstring
- **测试**: 新功能必须有对应测试

### PR 检查清单

- [ ] 代码已通过 `python tests/run_all.py`
- [ ] 新功能 / Bug 修复有对应测试
- [ ] 文档（README / 架构 / CHANGELOG）已更新
- [ ] 没有引入新的 linter 警告
- [ ] PR 描述清楚说明了变更动机和实现方式

## 🏗️ 项目结构

```
multimodal-agent/
├── api/                # FastAPI 后端
│   └── server.py
├── core/               # 核心模块
│   ├── agent.py
│   ├── langgraph_agent.py  # ⭐ 多智能体编排
│   ├── vlm_engine.py
│   ├── asr_engine.py
│   ├── tts_engine.py
│   ├── emotion.py
│   ├── memory.py
│   ├── profile.py
│   ├── wrongbook.py
│   └── user_manager.py
├── tests/              # 测试套件
│   └── run_all.py
├── docs/               # 架构文档
├── data/               # 数据 & 上传
├── main.py             # 入口
├── app.py              # Gradio UI
├── config.py           # 配置
└── requirements.txt
```

修改对应模块时建议先阅读 [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md)。

## 💬 讨论

- 大改动：先开 Issue 讨论设计
- 紧急 Bug：直接 PR + 标注 `[HOTFIX]`
- 想法 / 提问：用 [Question 模板](.github/ISSUE_TEMPLATE/question.md)

## 📜 许可证

提交代码即表示你同意以 [MIT License](LICENSE) 发布你的贡献。
