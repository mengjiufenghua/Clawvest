# AGENTS.md - Clawvest Guidelines

## Project Overview

小投虾 (Clawvest) — AI-driven investor-project matching platform.
Multi-agent system with OpenClaw + Hermes engines, skill registry, LLM API registry.

## Architecture

```
frontend (React/Vite/Tailwind :5173) → backend (FastAPI :8000) → SQLite
```

### Key directories
- `api/` — REST + WebSocket routes
- `models/` — SQLite data layer (26 tables)
- `services/` — business logic + agent dispatch (`agent_provider.py`)
- `openclaw/` — OpenClaw Gateway + Hermes Adapter
- `skills/registry/` — 15 installable skills
- `models/llm_registry.py` — 5 providers, 16 models

## Code Style

### Python
- 4 spaces, double quotes, type hints on public functions
- snake_case for functions/variables, PascalCase for classes
- Skill handlers: `async def handler(**kwargs) -> dict`

### TypeScript
- 2 spaces, single quotes, PascalCase components, camelCase functions
- Zustand for global state, React hooks for local state

## Rules
- Agent dispatch always goes through `services/agent_provider.py`
- New LLM APIs → add to `models/llm_registry.py`
- New Skills → `skills/registry/{id}/SKILL.md` + handler script
- Group agents restricted to official providers (openclaw/hermes)
- Skill scope: `personal` | `group` | `all`
- Agent memory: append mode, 2000-char window, keyed by `personal_agent_id`
