"""Skill loader: parse SKILL.md frontmatter, extract tool definitions.

Reads skills/ directories, parses YAML frontmatter from SKILL.md files,
and returns ToolDef objects ready for OpenAI function-calling registration.
"""

import json
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml


@dataclass
class ToolDef:
    name: str
    description: str
    entrypoint: str  # "scripts/foo.py:handler"
    parameters: dict = field(default_factory=dict)
    skill_name: str = ""
    provider_type: str = ""


@dataclass
class SkillDef:
    name: str
    description: str
    category: str = ""
    provider_type: str = ""
    triggers: list[str] = field(default_factory=list)
    use_when: list[str] = field(default_factory=list)
    avoid_when: list[str] = field(default_factory=list)
    tools: list[ToolDef] = field(default_factory=list)


def _parse_frontmatter(text: str) -> dict:
    """Extract YAML frontmatter between --- markers."""
    match = re.match(r"^---\s*\n(.*?)\n---", text, re.DOTALL)
    if not match:
        return {}
    try:
        return yaml.safe_load(match.group(1)) or {}
    except yaml.YAMLError:
        return {}


def _extract_tool_defs(frontmatter: dict, skill_name: str, provider_type: str) -> list[ToolDef]:
    """Extract tool_*_name / tool_*_description / etc. from frontmatter."""
    tools = []
    tool_actions = set()
    for key in frontmatter:
        # Match tool_{action}_name pattern
        m = re.match(r"^tool_(\w+)_name$", key)
        if m:
            tool_actions.add(m.group(1))

    for action in tool_actions:
        name = frontmatter.get(f"tool_{action}_name", "")
        description = frontmatter.get(f"tool_{action}_description", "")
        entrypoint = frontmatter.get(f"tool_{action}_entrypoint", "")
        params_str = frontmatter.get(f"tool_{action}_parameters", "{}")
        try:
            parameters = json.loads(params_str) if isinstance(params_str, str) else params_str
        except (json.JSONDecodeError, TypeError):
            parameters = {}

        if name:
            tools.append(ToolDef(
                name=name,
                description=description,
                entrypoint=entrypoint,
                parameters=parameters,
                skill_name=skill_name,
                provider_type=provider_type,
            ))
    return tools


def load_skills(skills_root: Path) -> list[SkillDef]:
    """Load all skills from the skills/ directory."""
    skills = []
    if not skills_root.exists():
        return skills

    # Scan top-level and registry/ subdirectory
    dirs_to_scan = []
    for d in skills_root.iterdir():
        if d.is_dir() and not d.name.startswith("_") and d.name != "shared":
            dirs_to_scan.append(d)
    registry_dir = skills_root / "registry"
    if registry_dir.exists():
        for d in registry_dir.iterdir():
            if d.is_dir() and not d.name.startswith("_"):
                dirs_to_scan.append(d)

    for skill_dir in sorted(dirs_to_scan, key=lambda d: d.name):
        if not skill_dir.is_dir() or skill_dir.name.startswith("_"):
            continue

        skill_md = skill_dir / "SKILL.md"
        if not skill_md.exists():
            continue

        text = skill_md.read_text(encoding="utf-8")
        fm = _parse_frontmatter(text)

        skill = SkillDef(
            name=fm.get("name", skill_dir.name),
            description=fm.get("description", ""),
            category=fm.get("category", ""),
            provider_type=fm.get("provider_type", ""),
            triggers=fm.get("triggers", []),
            use_when=fm.get("use_when", []),
            avoid_when=fm.get("avoid_when", []),
        )
        skill.tools = _extract_tool_defs(fm, skill.name, skill.provider_type)
        skills.append(skill)
    return skills


def load_provider(provider_path: Path) -> dict:
    """Load PROVIDER.md metadata."""
    provider_md = provider_path / "PROVIDER.md"
    if not provider_md.exists():
        return {}
    text = provider_md.read_text(encoding="utf-8")
    return _parse_frontmatter(text)


def tools_to_openai(tools: list[ToolDef]) -> list[dict]:
    """Convert ToolDef list to OpenAI function-calling format."""
    result = []
    for tool in tools:
        params = tool.parameters.copy() if tool.parameters else {"type": "object", "properties": {}}
        result.append({
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description,
                "parameters": params,
            },
        })
    return result
