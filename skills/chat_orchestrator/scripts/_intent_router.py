"""Keyword-based intent classification for chat messages."""

SEARCH_KEYWORDS = [
    "找", "搜索", "筛选", "看项目", "有什么", "推荐", "项目广场",
    "find", "search", "looking for", "browse",
]
ENTITY_KEYWORDS = [
    "科技", "硬科技", "ai", "人工智能", "医疗", "消费", "教育",
    "fintech", "深圳", "北京", "上海", "杭州", "天使轮", "a轮", "b轮", "pre-a",
]
FOUNDER_KEYWORDS = [
    "提交", "发布", "上传", "融资", "bp", "商业计划",
    "submit", "publish", "upload", "fundraising",
]
STATUS_KEYWORDS = ["审核", "状态", "通过", "status", "approved", "review"]
GREETING_KEYWORDS = ["你好", "hi", "hello", "嗨", "帮助", "help"]


FILE_KEYWORDS = ["文件夹", "空间", "文件", "我的bp", "我的文档"]


def classify_intent(
    message: str,
    has_attachment: bool,
    session_role: str,
) -> str:
    msg_lower = message.lower().strip()

    if has_attachment:
        return "founder_submit"

    # File/folder queries should go to general LLM, not search
    if any(kw in msg_lower for kw in FILE_KEYWORDS):
        return "general"

    if any(kw in msg_lower for kw in GREETING_KEYWORDS) and len(msg_lower) < 10:
        return "greeting"

    if any(kw in msg_lower for kw in STATUS_KEYWORDS):
        if session_role == "founder":
            return "check_status"

    has_search = any(kw in msg_lower for kw in SEARCH_KEYWORDS)
    has_entity = any(kw in msg_lower for kw in ENTITY_KEYWORDS)
    if has_search or has_entity:
        if session_role in ("investor", ""):
            return "investor_search"

    if any(kw in msg_lower for kw in FOUNDER_KEYWORDS):
        return "founder_submit"

    return "general"
