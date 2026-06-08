"""BP upload and parsing orchestration."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from adapters.file_storage.local import get_file_storage
from skills.bp_parse.scripts._pdf_reader import extract_text, has_text_content
from skills.shared.scripts._llm import get_llm_client

BP_PARSE_SYSTEM_PROMPT = """You are a BP (Business Plan) parsing assistant for a Chinese investment platform. Extract structured fields from the business plan text below.

Return a JSON object with ONLY the fields you can confidently extract. Leave fields empty string or 0 if not found.

Fields:
- name: Project/company name (项目名称)
- tagline: One-line description (一句话介绍, max 30 chars)
- industry: One of: ai, hard_tech, healthcare, consumer, enterprise, education, fintech, other
- region: One of: shenzhen, beijing, shanghai, hangzhou, guangzhou, chengdu, other
- stage: One of: angel, pre_a, a, b, c_plus
- amount: Funding target in 万 RMB (integer, 万元人民币)
- description: 2-3 sentence project summary
- team_info: Team background and experience
- product_info: What the product/service does
- market_info: Market analysis and opportunity
- funding_purpose: How the funds will be used

Rules:
1. Only include fields you can confidently extract from the text
2. amount must be an integer in 万 RMB (not 亿, not 美元)
3. If the text mentions "亿元人民币", convert: 1亿 = 10000万
4. industry must match exactly one of the enum values
5. region must match exactly one of the enum values
6. stage must match exactly one of the enum values"""

REQUIRED_FIELDS = ["name", "tagline", "industry", "region", "stage", "amount"]


async def process_bp_upload(file_bytes: bytes, filename: str) -> dict:
    storage = get_file_storage()
    file_id = await storage.save(file_bytes, filename)
    file_path = storage.get_path(file_id)

    try:
        text = extract_text(file_path)
    except Exception as e:
        return {"file_id": file_id, "error": str(e), "fields": {}}

    if not has_text_content(text):
        return {
            "file_id": file_id,
            "error": "未识别到文字内容，请上传文字版PDF",
            "fields": {},
        }

    text = text[:8000]
    llm = get_llm_client()
    try:
        fields = await llm.extract_json(
            system_prompt=BP_PARSE_SYSTEM_PROMPT,
            user_message=text,
            temperature=0.1,
        )
    except Exception as e:
        return {"file_id": file_id, "error": f"LLM解析失败: {str(e)}", "fields": {}}

    missing = [f for f in REQUIRED_FIELDS if not fields.get(f)]

    return {
        "file_id": file_id,
        "fields": fields,
        "missing_fields": missing,
        "required_fields": REQUIRED_FIELDS,
    }
