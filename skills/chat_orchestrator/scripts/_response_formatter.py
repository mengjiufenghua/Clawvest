"""Response formatter: adapt internal result to channel-specific format."""

def format_response(
    response_type: str,
    data: dict,
    channel: str = "web",
) -> dict:
    if channel == "feishu":
        return _format_feishu(response_type, data)
    else:
        return _format_web(response_type, data)


def _format_web(response_type: str, data: dict) -> dict:
    return {
        "response_type": response_type,
        **data,
    }


def _format_feishu(response_type: str, data: dict) -> dict:
    text = data.get("text", "")
    return {
        "response_type": "text",
        "text": text,
    }
