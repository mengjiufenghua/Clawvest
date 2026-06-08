"""FastAPI application factory."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.docs import get_swagger_ui_html, get_swagger_ui_oauth2_redirect_html
from fastapi.responses import RedirectResponse

from api.admin_routes import router as admin_router
from api.agent_routes import router as agent_router
from api.auth_routes import router as auth_router
from api.chat_routes import router as chat_router
from api.comment_routes import router as comment_router
from api.dm_routes import router as dm_router
from api.favorite_routes import router as favorite_router
from api.file_routes import router as file_router
from api.friend_routes import router as friend_router
from api.group_routes import router as group_router
from api.notification_routes import router as notification_router
from api.project_routes import router as project_router
from api.skill_routes import router as skill_router
from api.space_routes import router as space_router
from api.user_routes import router as user_router
from api.ws_routes import router as ws_router
from db.connection import init_db

DESCRIPTION = """
## 🦞 小投虾 API — 使用指南

AI驱动的投资人项目对接平台。投资人和项目方通过自然语言对话发现项目、提交资料、对接沟通。

### 🔑 第一步：获取 Token

打开下方 **auth** 分组 → `POST /api/auth/login` → Try it out
填入演示账号（如 `investor1` / `123456`）→ Execute
复制返回的 `token` → 点击页面右上角 **Authorize** 🔒 → 粘贴 token

### 📊 分组说明

| 分组 | 用途 |
|------|------|
| **auth** | 登录、注册、角色选择 |
| **projects** | 项目广场、详情、创建、提交 |
| **admin** | 🔧 审核管理：查看待审项目、通过/驳回 |
| **chat** | 💬 小投虾助手对话 |
| **favorites** | ❤️ 收藏管理 |
| **comments** | ✍️ 评论与评分 |
| **notifications** | 🔔 消息通知 |
| **space** | 📁 用户文件空间 |
| **files** | 📤 文件上传下载 |

### 🚀 典型流程

**投资人**：login → 获取项目列表 → 筛选/搜索 → 查看详情 → 收藏/评论
**项目方**：login → 上传BP到空间 → 一键发布 → 查看审核状态
**审核**：login → admin→ 查看待审列表 → approve / reject

### 🎮 演示账号

| 用户名 | 密码 | 角色 |
|--------|------|------|
| investor1 | 123456 | 投资人 |
| founder1 | 123456 | 项目方 |
"""


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield


app = FastAPI(
    title="🦞 小投虾 Clawvest API",
    description=DESCRIPTION,
    version="1.0.0",
    lifespan=lifespan,
    docs_url=None,
    redoc_url="/redoc",
    swagger_ui_parameters={
        "defaultModelsExpandDepth": -1,
        "displayRequestDuration": True,
        "persistAuthorization": True,
        "syntaxHighlight.activate": True,
        "tryItOutEnabled": True,
        "tagsSorter": "alpha",
        "filter": True,
    },
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/docs", include_in_schema=False)
async def custom_swagger_ui():
    return get_swagger_ui_html(
        openapi_url=app.openapi_url,
        title="🦞 小投虾 API",
        swagger_js_url="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js",
        swagger_css_url="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css",
        swagger_favicon_url="https://fastapi.tiangolo.com/img/favicon.png",
    )


@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/docs")


app.include_router(auth_router)
app.include_router(admin_router)
app.include_router(agent_router)
app.include_router(project_router)
app.include_router(file_router)
app.include_router(chat_router)
app.include_router(dm_router)
app.include_router(favorite_router)
app.include_router(comment_router)
app.include_router(notification_router)
app.include_router(space_router)
app.include_router(skill_router)
app.include_router(friend_router)
app.include_router(user_router)
app.include_router(group_router)
app.include_router(ws_router)
