---
provider_type: clawvest
display_name: 小投虾 (Clawvest)
version: "1.0.0"

keywords:
  - 项目
  - 融资
  - 投资
  - 创投
  - project
  - startup
  - investment
  - deal sourcing

capabilities:
  - AI-driven project filtering and search
  - BP parsing and structured field extraction
  - Conversational project submission
  - Investor-project matching via chat
  - Multi-channel support (Web + Feishu)

use_when:
  - User is an investor looking for startup projects
  - User is a founder wanting to submit their project
  - User wants to browse or search the project gallery
  - User needs AI assistance with investment deal sourcing

avoid_when:
  - User wants payment or equity transactions (V2)
  - User needs video conferencing (V2)
  - User is asking about WeChat integration (V2)
---

# 小投虾 (Clawvest) Provider

小投虾 is an AI-driven investor-project matching platform. It provides:
- Project gallery with structured filters and full-text search
- BP parsing via LLM to auto-extract project fields
- Conversational AI assistant (小龙虾助手) for natural language project discovery
- Multi-channel support (Web app + Feishu Bot)

## Connection Parameters

| Parameter | Type | Required | Description |
|-----------|------|----------|-------------|
| `database_path` | string | Yes | SQLite database file path |
| `llm_base_url` | url | Yes | OpenAI-compatible API base URL |
| `llm_api_key` | password | Yes | API key for LLM service |
| `llm_model` | string | Yes | Model name (e.g. gpt-4o-mini) |
| `jwt_secret` | password | Yes | Secret key for JWT signing |
| `upload_dir` | string | Yes | Directory for BP file uploads |

## Authentication Modes

| Mode | Description |
|------|-------------|
| Username/Password | Standard username/password registration and login with bcrypt password hashing |
| JWT Bearer | JWT token (HS256, 7-day expiry) returned on login, required for authenticated endpoints |

## Configuration Example

```json
{
  "service_providers": {
    "clawvest": {
      "default": {
        "database_path": "./data/clawvest.db",
        "llm_base_url": "https://api.openai.com/v1",
        "llm_api_key": "${LLM_API_KEY}",
        "llm_model": "gpt-4o-mini",
        "jwt_secret": "${JWT_SECRET}",
        "upload_dir": "./uploads"
      }
    }
  }
}
```

## Provided Skills

| Skill | Description | Key Operations |
|-------|-------------|----------------|
| `project-search` | Search and filter approved projects | search_projects |
| `project-detail` | Retrieve full project details | get_project |
| `project-submit` | Create, update, submit projects | create_project, update_project, get_status |
| `bp-parse` | Parse BP PDF with LLM extraction | parse_bp |
| `chat-orchestrator` | Core AI chat pipeline with intent routing | orchestrate_chat |
| `favorite` | Manage project favorites | add_favorite, remove_favorite, list_favorites |
| `notification` | Create and dispatch notifications | send_notification |
