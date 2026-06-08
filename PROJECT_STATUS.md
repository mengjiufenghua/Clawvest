# Clawvest (小投虾) — 项目状态

> 生成时间：2026-06-02 | 版本：v0.1.0

---

## 一、项目定位

AI驱动的投资人项目对接平台。核心特征：**多 Agent 体系、多引擎支持、跨环境记忆、LLM 注册表**。

---

## 二、技术架构

```
前端 React/Vite/Tailwind (:5173)
  ↓ REST + WebSocket (直连 :8000)
后端 FastAPI/Python 3.12 (:8000)
  ├── api/          — REST + WebSocket 路由
  ├── models/       — SQLite 数据模型（26 张表）
  ├── services/     — 业务逻辑 + Agent 调度
  ├── openclaw/     — OpenClaw Gateway + Hermes Adapter
  ├── skills/       — 26 个 Skill（11 内置 + 15 注册表）
  └── adapters/     — 文件存储、飞书等适配器
  ↓
数据库 SQLite (./data/clawvest.db)
LLM 引擎 5 家国产 API（DeepSeek/智谱/Kimi/千问/MiMo）
```

### 关键文件

| 文件 | 职责 |
|------|------|
| `api/ws_routes.py` | 群聊 WebSocket + Agent @触发 + 多引擎路由 |
| `api/group_routes.py` | 群组/Agent CRUD + LLM 配置 |
| `api/agent_routes.py` | 个人 Agent CRUD + LLM 注册表 |
| `api/skill_routes.py` | Skill 商店 + 上传 |
| `services/chat_service.py` | 私聊 + 文件上下文 + Agent 调度 |
| `services/agent_provider.py` | 通用 Agent 引擎调度 + OTA |
| `openclaw/gateway.py` | LLM function calling + inline tool call 解析 |
| `openclaw/hermes_adapter.py` | Hermes Agent 引擎适配 |
| `models/llm_registry.py` | LLM API 注册表（5 家 16 模型） |
| `models/group_agent.py` | 群 Agent CRUD + 记忆管理 |
| `models/personal_agent.py` | 个人 Agent CRUD |
| `skills/registry/` | 15 个可安装 Skill |

---

## 三、Agent 体系

### 个人 Agent
- ID 格式 `{uid}-agent-{seq}`，每个用户可创建多个
- 4 种引擎可选：OpenClaw / Hermes / OpenAI 兼容 / 自定义端点
- LLM 可选官方注册表任意模型 + 自定义 API
- 跨环境统一记忆（私聊/群聊/Agent 群共享）
- 可被邀请到群聊，以成员身份显示

### 群 Agent
- ID 格式 `{group_id}-agent-{seq}`
- 引擎仅可选 OpenClaw / Hermes
- LLM 仅可选官方注册表
- 权限：分析/搜索/踢人/邀请
- 公开/私有可见性 + 群主或创建者可删除

### Agent 触发流程
1. WebSocket 接收消息 → 正则提取 @mentions
2. 匹配群 Agent → 检查 visibility + 权限
3. 加载文件夹授权 → 构建文件上下文（含 PDF 提取）
4. 加载跨环境记忆（agent_memories 表）
5. agent_provider 调度到对应引擎（OpenClaw/Hermes/外部）
6. 引擎调用 LLM（可能触发 function calling）
7. 保存新记忆 → 广播消息

### 跨环境记忆
`agent_memories` 表统一存储，`personal_agent_id` 为 key。
追加模式，2000 字符窗口，只记关键交互不记完整聊天记录。
私聊 ↔ 群聊 ↔ Agent 群互通。

### Agent 标签（观看者视角）
- 🟢 我的Agent：当前用户创建的
- 🟠 个人Agent：他人创建的个人 Agent
- 🔵 群Agent：群内创建的公共 Agent

---

## 四、Agent 引擎

| 引擎 | 类型 | function calling |
|------|------|:---:|
| 🦞 OpenClaw | 内置网关 | ✅ 26 工具 |
| 🧠 Hermes | 本地引擎 (Nous Research) | ✅ 17 工具 |
| 🔗 OpenAI 兼容 | 外部 HTTP API | 取决于端点 |
| 🏠 自定义端点 | 本地 HTTP 端点 | 取决于端点 |

引擎调度：`services/agent_provider.py` 统一分发。
OTA 模式：Agent 可调用 `switch_llm` 工具自主切换 LLM。

---

## 五、Skill 系统

### 内置技能（11 个）
project-search, project-detail, project-submit (3), bp-parse,
chat-orchestrator, group-analyze, group-invite, group-kick, group-search

### 注册表技能（15 个）
| 类型 | 技能 |
|------|------|
| LLM 驱动 | 智能摘要、代码审查、邮件生成、翻译、会议纪要、情感分析 |
| 文件处理 | Excel、Word、PPT、PDF、CSV 分析、Markdown |
| 工具 | 数据可视化、网页搜索、Webhook 通知 |

- 用户可上传自定义 `.py` Skill
- Scope 隔离：`personal` / `group` / `all`
- 个人 Agent 需安装后启用；群 Agent 直接读全局仓库

---

## 六、LLM API 注册表

5 家厂商，16 个独立模型：

| 厂商 | 模型 | 默认 |
|------|------|------|
| 🔮 DeepSeek | V4 Flash, V4 Pro | Flash |
| 🌐 智谱 GLM | GLM-4 Flash, Air, Plus | Flash |
| 🌙 Kimi | K2.6, K2.6 Thinking, V1 8K | K2.6 |
| ☁️ 通义千问 | Qwen Plus, Max, Turbo | Plus |
| 🤖 小米 MiMo | V2 Pro, V2 Flash | Pro |

---

## 七、数据模型核心表

- users, projects — 用户/项目
- chat_sessions, chat_messages — 私聊
- friendships, friend_requests, direct_messages — 好友/私信
- chat_groups, group_members, group_messages — 群聊
- group_agents, agent_permissions, agent_memories — 群 Agent
- personal_agents, personal_agent_folders — 个人 Agent
- installed_skills — Skill 安装记录（按用户分区）
- space_folders, user_files — 空间文件夹

---

## 八、已实现功能

- [x] 用户注册/登录 (JWT) + 管理后台 + 60 演示账号
- [x] 项目广场 + 项目提交 + BP 上传 AI 解析
- [x] 好友系统 + 私聊 WebSocket
- [x] 群聊 WebSocket + @Agent 触发
- [x] 个人 Agent + 群 Agent + Agent 群
- [x] 4 种 Agent 引擎 + OTA 自主选模型
- [x] LLM API 注册表（5 家 16 模型）
- [x] Skill 功能库（26 个）+ 自定义上传
- [x] 空间文件夹 + 3 级授权
- [x] 跨环境统一记忆
- [x] Agent 标签（观看者视角）
- [x] Hermes Agent 本地引擎接入
- [x] 消息前缀 [O]/[H] 引擎标识（无 emoji 编码问题）
- [x] 群 Agent 级联删除

---

## 九、配置

- `.env`: DeepSeek `sk-e863...`, Model `deepseek-v4-flash`
- LLM 注册表含各厂商独立 Key
- DB: `./data/clawvest.db`
- 后端 :8000 | 前端 :5173

---

## 十、启动

```powershell
python scripts/init_db.py; python scripts/run_dev.py
```

演示账号全部密码 `123456`，详见 `USERS.md`。

---

## 十一、待办

见 `logs/v0.1.0.md` 末尾。
