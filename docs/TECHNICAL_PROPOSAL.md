# Clawvest (小投虾) 技术方案

> v0.1.0 | 2026-06-02 | 供团队讨论

---

## 一、概述

AI 驱动的投资人项目对接平台。核心思路：**每个用户拥有多个 AI Agent，Agent 之间可以在群聊中协作，Agent 可以接入不同的 LLM 引擎**。

---

## 二、架构总览

```
┌─ 前端 ─────────────────────────────────────────┐
│  React 18 + TypeScript + Vite + Tailwind        │
│  :5173                                          │
│  状态管理: Zustand  路由: React Router v6        │
│  WebSocket 直连 :8000（绕过 Vite ws 代理）       │
└──────────┬── REST ──┬── WebSocket ─────────────┘
           │          │
┌──────────▼──────────▼──────────────────────────┐
│  后端 FastAPI + Python 3.12 (:8000)             │
│                                                 │
│  ┌──────────┐ ┌──────────┐ ┌───────────────┐  │
│  │ api/     │ │services/ │ │ openclaw/      │  │
│  │ REST+WS  │ │ 业务逻辑  │ │ Gateway+Hermes │  │
│  └──────────┘ └──────────┘ └───────────────┘  │
│  ┌──────────┐ ┌──────────┐ ┌───────────────┐  │
│  │ models/  │ │ skills/  │ │ adapters/      │  │
│  │ SQLite   │ │ 26 Skill │ │ 文件/飞书等     │  │
│  └──────────┘ └──────────┘ └───────────────┘  │
└──────────────────┬──────────────────────────────┘
                   │
┌──────────────────▼──────────────────────────────┐
│  SQLite (aiosqlite)  ./data/clawvest.db         │
│  26 张表，WAL 模式，外键约束                     │
└─────────────────────────────────────────────────┘
```

---

## 三、Agent 体系（核心设计）

### 3.1 三层模型

```
┌─────────────────────────────────────┐
│           Agent 引擎层              │
│  OpenClaw │ Hermes │ OpenAI兼容    │  ← 可扩展
└──────────────┬──────────────────────┘
               │
┌──────────────▼──────────────────────┐
│          Agent 实例层               │
│  个人Agent │ 群Agent │ Agent群      │  ← 不同作用域
└──────────────┬──────────────────────┘
               │
┌──────────────▼──────────────────────┐
│          LLM 后端层                 │
│  DeepSeek │ 智谱 │ Kimi │ 千问 │ MiMo│  ← 可替换
└─────────────────────────────────────┘
```

### 3.2 Agent 类型

| 类型 | ID 格式 | 引擎选择 | LLM 选择 |
|------|---------|---------|---------|
| 个人 Agent | `{uid}-agent-{seq}` | OpenClaw/Hermes/外部/自定义 | 官方 + 自定义 |
| 群 Agent | `{gid}-agent-{seq}` | OpenClaw/Hermes | 仅官方 |
| Agent 群 | 群组 + 个人 Agent 集合 | 跟随各 Agent | 跟随各 Agent |

### 3.3 触发流程

```
用户发送 "@小投虾3号 搜AI项目"
  → 正则提取 mention
  → 匹配群 Agent 列表
  → 检查 visibility + 权限
  → 加载文件夹授权 + 文件上下文
  → 加载跨环境记忆（agent_memories 表）
  → agent_provider 调度到对应引擎
  → 引擎调用 LLM（可能触发 function calling）
  → 保存新记忆 → 广播消息
```

### 3.4 跨环境记忆

同一 Agent 在私聊/群聊/Agent 群中共用 `agent_memories` 表同一行。
追加模式，2000 字符滚动窗口，只记关键交互不记完整聊天记录。

---

## 四、引擎调度

```
agent_provider.py（调度层）
  ├── openclaw     → Gateway + function calling
  ├── hermes       → 线程池运行 Hermes AIAgent
  ├── openai_compatible → 直接 HTTP POST
  └── custom       → 自定义 HTTP 端点
```

OTA 模式：Agent 可调用 `switch_llm` 工具自主切换 LLM。

---

## 五、Skill 系统

### 5.1 三层结构

```
skills/
  ├── {skill}/SKILL.md     ← YAML 元数据 + 工具定义
  └── {skill}/scripts/     ← Python handler
```

SKILL.md 格式（OpenClaw/agentskills.io 兼容）：
```yaml
tool_search_name: "clawvest_search_projects"
tool_search_entrypoint: "scripts/search.py:handler"
tool_search_parameters: |
  {"type":"object","properties":{...}}
```

### 5.2 工具注册

- 内置 skills（11 个）：项目 CRUD、BP 解析、群管理
- 注册表 skills（15 个）：LLM 驱动的通用工具（摘要/翻译/代码审查等）
- 用户自定义：上传 `.py` 文件，自动生成 SKILL.md + 注册
- Scope 隔离：`personal`/`group`/`all`

---

## 六、LLM 注册表

每个模型独立注册，统一接口：

```python
{
  "id": "deepseek:flash",
  "name": "DeepSeek V4 Flash", 
  "base_url": "https://api.deepseek.com/v1",
  "model": "deepseek-v4-flash",
  "api_key": "..."
}
```

切换模型对 Agent 透明，无需修改 prompt。

---

## 七、数据库核心表

| 表 | 用途 |
|----|------|
| users, projects | 用户/项目 |
| chat_sessions, chat_messages | 私聊 |
| friendships, friend_requests, direct_messages | 好友/私信 |
| chat_groups, group_members, group_messages | 群聊 |
| group_agents, agent_permissions, agent_memories | 群 Agent |
| personal_agents, personal_agent_folders | 个人 Agent |
| installed_skills, skill_registry | Skill 功能库 |
| space_folders, user_files | 空间文件夹 |

---

## 八、通信协议

| 通道 | 协议 | 说明 |
|------|------|------|
| 前端 ↔ 后端 | REST (JSON) | CRUD 操作 |
| 群聊 | WebSocket | 实时消息 + Agent 响应 |
| 私聊 | WebSocket | 好友 DM |
| Agent ↔ LLM | HTTP POST | OpenAI 兼容 `/chat/completions` |

---

## 九、安全设计

- JWT 认证（HS256，7 天过期）
- Agent 隐私隔离：个人 Agent 只能访问 owner 的文件夹
- 文件夹 3 级授权：只读/可引用/深度分析
- 群 Agent 限制：不能接入自定义/本地端点
- LLM API Key 服务端存储，前端不暴露

---

## 十、扩展点

| 扩展点 | 方式 |
|--------|------|
| 新增 LLM API | `models/llm_registry.py` 加一行 |
| 新增 Agent 引擎 | 实现 `agent_provider.py` 接口 |
| 新增 Skill | `skills/registry/` 加 SKILL.md + handler |
| 新增消息渠道 | `adapters/` 加适配器 |
| 新增存储后端 | `adapters/file_storage/` 加实现 |

---

## 十一、待讨论

1. **生产数据库**：SQLite → PostgreSQL 迁移方案
2. **多租户**：是否需要租户隔离？当前单实例
3. **Agent 商店**：公开发布/安装 Skill 的审核机制
4. **微信/钉钉/飞书接入**：消息渠道适配层设计
5. **投资数据源**：行情/回测数据的供应商选型
6. **安全审计**：Agent 输出脱敏、授权有效期
