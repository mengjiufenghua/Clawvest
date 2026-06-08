"""Official LLM API registry — each model is an independent selectable entry."""
from config.settings import settings

# Each model is a separate entry with unique id.
# Format: id = "provider:model_shortname"
REGISTRY = [
    # ---- DeepSeek ----
    {
        "id": "deepseek:flash", "name": "DeepSeek V4 Flash", "provider": "DeepSeek", "icon": "🔮",
        "base_url": "https://api.deepseek.com/v1", "model": "deepseek-v4-flash",
        "api_key": "sk-e863af9437974992be6380c079c63477", "tag": "快速",
    },
    {
        "id": "deepseek:pro", "name": "DeepSeek V4 Pro", "provider": "DeepSeek", "icon": "🔮",
        "base_url": "https://api.deepseek.com/v1", "model": "deepseek-v4-pro",
        "api_key": "sk-e863af9437974992be6380c079c63477", "tag": "强力推理",
    },
    # ---- 智谱 GLM ----
    {
        "id": "zhipu:flash", "name": "GLM-4 Flash", "provider": "智谱", "icon": "🌐",
        "base_url": "https://open.bigmodel.cn/api/paas/v4", "model": "glm-4-flash",
        "api_key": "1038c49e2d34412cb99c708ba14fd846.9FeC2zXb576wOWir", "tag": "免费快速",
    },
    {
        "id": "zhipu:air", "name": "GLM-4 Air", "provider": "智谱", "icon": "🌐",
        "base_url": "https://open.bigmodel.cn/api/paas/v4", "model": "glm-4-air",
        "api_key": "1038c49e2d34412cb99c708ba14fd846.9FeC2zXb576wOWir", "tag": "均衡",
    },
    {
        "id": "zhipu:plus", "name": "GLM-4 Plus", "provider": "智谱", "icon": "🌐",
        "base_url": "https://open.bigmodel.cn/api/paas/v4", "model": "glm-4-plus",
        "api_key": "1038c49e2d34412cb99c708ba14fd846.9FeC2zXb576wOWir", "tag": "旗舰",
    },
    # ---- Kimi ----
    {
        "id": "kimi:k26", "name": "Kimi K2.6", "provider": "月之暗面", "icon": "🌙",
        "base_url": "https://api.moonshot.cn/v1", "model": "kimi-k2.6",
        "api_key": "sk-dJur3wv77e8SlYJWvheieLmzYwOf2oYKQZI9TM05fodhAnz2", "tag": "旗舰",
    },
    {
        "id": "kimi:k26t", "name": "Kimi K2.6 Thinking", "provider": "月之暗面", "icon": "🌙",
        "base_url": "https://api.moonshot.cn/v1", "model": "kimi-k2.6-thinking",
        "api_key": "sk-dJur3wv77e8SlYJWvheieLmzYwOf2oYKQZI9TM05fodhAnz2", "tag": "深度推理",
    },
    {
        "id": "kimi:v18k", "name": "Moonshot V1 8K", "provider": "月之暗面", "icon": "🌙",
        "base_url": "https://api.moonshot.cn/v1", "model": "moonshot-v1-8k",
        "api_key": "sk-dJur3wv77e8SlYJWvheieLmzYwOf2oYKQZI9TM05fodhAnz2", "tag": "轻量",
    },
    # ---- 通义千问 ----
    {
        "id": "qwen:plus", "name": "Qwen Plus", "provider": "阿里", "icon": "☁️",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1", "model": "qwen-plus",
        "api_key": "sk-98362c8cc6964ca8b8d0d9c61f1a5d33", "tag": "均衡",
    },
    {
        "id": "qwen:max", "name": "Qwen Max", "provider": "阿里", "icon": "☁️",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1", "model": "qwen-max",
        "api_key": "sk-98362c8cc6964ca8b8d0d9c61f1a5d33", "tag": "旗舰",
    },
    {
        "id": "qwen:turbo", "name": "Qwen Turbo", "provider": "阿里", "icon": "☁️",
        "base_url": "https://dashscope.aliyuncs.com/compatible-mode/v1", "model": "qwen-turbo",
        "api_key": "sk-98362c8cc6964ca8b8d0d9c61f1a5d33", "tag": "快速",
    },
    # ---- 小米 MiMo ----
    {
        "id": "mimo:pro", "name": "MiMo V2 Pro", "provider": "小米", "icon": "🤖",
        "base_url": "https://api.xiaomimimo.com/v1", "model": "mimo-v2-pro",
        "api_key": "sk-ct1w0nsktkmap7t8rgmcnwm7cx5gy0mfnoc06a6363l69sx7", "tag": "旗舰",
    },
    {
        "id": "mimo:flash", "name": "MiMo V2 Flash", "provider": "小米", "icon": "🤖",
        "base_url": "https://api.xiaomimimo.com/v1", "model": "mimo-v2-flash",
        "api_key": "sk-ct1w0nsktkmap7t8rgmcnwm7cx5gy0mfnoc06a6363l69sx7", "tag": "快速",
    },
]


def get_registry() -> list[dict]:
    items = []
    for r in REGISTRY:
        item = dict(r)
        if not item.get("api_key"):
            item["api_key"] = settings.llm_api_key
        items.append(item)
    return items


def get_llm_config(llm_id: str = "") -> dict:
    for r in REGISTRY:
        if r["id"] == llm_id:
            api_key = r.get("api_key") or settings.llm_api_key
            return {
                "base_url": r["base_url"],
                "api_key": api_key,
                "model": r["model"],
            }
    return {
        "base_url": settings.llm_base_url,
        "api_key": settings.llm_api_key,
        "model": settings.llm_model,
    }
