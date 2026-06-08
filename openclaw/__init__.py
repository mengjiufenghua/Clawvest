"""OpenClaw Gateway - Local LLM + Tool orchestration runtime for clawvest.

Loads provider skills from SKILL.md definitions, registers tools as OpenAI
function-calling definitions, and uses the LLM to autonomously decide which
skills to invoke in response to user messages.
"""

from openclaw.gateway import OpenClawGateway
from openclaw.loader import load_skills, load_provider
from openclaw.runtime import RunContext, SkillDeps

__all__ = ["OpenClawGateway", "load_skills", "load_provider", "RunContext", "SkillDeps"]
