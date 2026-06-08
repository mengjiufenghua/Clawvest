# Clawvest (小投虾) 🦞

AI驱动的投资人项目对接平台 — 多 Agent 协作、多引擎支持、跨环境记忆。

---

## 一键启动（PyCharm）

在 PyCharm 中打开此文件，点击代码块左侧 **▶** 启动：

```powershell
python scripts/init_db.py; python scripts/run_dev.py
```

首次使用需安装依赖：
```bash
pip install -r requirements.txt
cd frontend && npm install && cd ..
```

| 服务 | 地址 |
|------|------|
| 前端 | http://localhost:5173 |
| API 文档 | http://localhost:8000/docs |

---

## 演示账号

全部密码 `123456`：`admin` / `investor1~30` / `founder1~30`

---

## 核心功能

- **项目广场** — 搜索/筛选/分页，BP 上传 AI 解析
- **多 Agent 体系** — 个人 Agent + 群 Agent + Agent 群
- **4 种引擎** — OpenClaw / Hermes / OpenAI 兼容 / 自定义端点
- **LLM 注册表** — 5 家国产 API（DeepSeek/智谱/Kimi/千问/MiMo），16 个模型
- **OTA 模式** — Agent 自主选择最优 LLM
- **Skill 功能库** — 26 个 Skill + 自定义上传
- **跨环境记忆** — 私聊/群聊/Agent 群统一记忆
- **空间文件夹** — 3 级授权（只读/可引用/深度分析）
- **好友系统** — WebSocket 私聊
- **群聊** — WebSocket 实时 + @Agent 触发

---

## 技术栈

| 层 | 技术 |
|---|------|
| 前端 | React 18 + TypeScript + Vite + Tailwind CSS |
| 后端 | FastAPI + Python 3.12 + WebSocket |
| 数据库 | SQLite (aiosqlite) |
| Agent 引擎 | OpenClaw + Hermes |

## 文档

| 文档 | 内容 |
|------|------|
| [PROJECT_STATUS.md](./PROJECT_STATUS.md) | 完整项目状态 |
| [docs/TECHNICAL_PROPOSAL.md](./docs/TECHNICAL_PROPOSAL.md) | 技术方案 |
| [logs/v0.1.0.md](./logs/v0.1.0.md) | 版本日志 |
