"""Intent router tests."""

import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))


def test_classify_search():
    from skills.chat_orchestrator.scripts._intent_router import classify_intent
    assert classify_intent("找深圳项目", False, "investor") == "investor_search"
    assert classify_intent("帮我搜索AI项目", False, "") == "investor_search"


def test_classify_founder():
    from skills.chat_orchestrator.scripts._intent_router import classify_intent
    assert classify_intent("我要提交项目", False, "founder") == "founder_submit"
    assert classify_intent("上传BP", False, "") == "founder_submit"


def test_classify_greeting():
    from skills.chat_orchestrator.scripts._intent_router import classify_intent
    assert classify_intent("你好", False, "investor") == "greeting"


def test_classify_status():
    from skills.chat_orchestrator.scripts._intent_router import classify_intent
    assert classify_intent("查看审核状态", False, "founder") == "check_status"


def test_classify_general():
    from skills.chat_orchestrator.scripts._intent_router import classify_intent
    assert classify_intent("今天天气怎么样", False, "investor") == "general"
