#!/usr/bin/env python3
"""Build the Antigravity plugin tree at `plugin/antigravity/` from `plugin/claude/`.

Why `plugin/claude/` as the source:
`meridian mars build plugin` has already resolved and bundled external
dependencies (`meridian-base` and `writing-sync`) into `plugin/claude/`.
This script converts that self-contained tree into an Antigravity-native
plugin without modifying upstream `agents/`, `skills/`, or `plugin/claude/`.

Naming convention:
- `creative-writing-muse` -> `cw-muse`
- `creative-writing-craft` -> `cw-craft`
- All other skills `<name>` -> `cw-<name>`
- All agents `<name>` -> `cw-<name>`

Usage:
    python scripts/build_antigravity_plugin.py
"""

from __future__ import annotations

import json
import re
import shutil
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
SRC = REPO / "plugin" / "claude"
UPSTREAM_AGENTS = REPO / "agents"
EXTRA_SKILLS_SRC = REPO / "skills"
DEST = REPO / "plugin" / "antigravity"

SKILL_ALIASES = {
    "creative-writing-muse": "cw-muse",
    "creative-writing-craft": "cw-craft",
}

# Agents from external dependencies (meridian-base) with no local `agents/<name>.md`
# whose tool needs are narrower than Claude's `disallowedTools` alone expresses.
PURE_READ_AGENTS = {"cold-reader"}
EXTERNAL_ORCHESTRATORS = {"kb-lead"}

ANTIGRAVITY_WALKTHROUGH = """# Antigravity (VS Code / Antigravity IDE)

The plugin installs every skill and subagent under the `cw-` prefix so it
never collides with coding workflows.

## Setup

Copy or symlink `plugin/antigravity/` to one of:

- **Global (all projects):** `~/.gemini/config/plugins/creative-writing-skills/`
- **Workspace (single book):** `<book-repo>/.agents/plugins/creative-writing-skills/`

## First Session

1. Open your book folder in VS Code / Antigravity and ask the agent to run
   `/cw-project-setup` (user-invoked only; agents do not start it on their
   own). It interviews you and creates `AGENTS.md`, the `kb/` layout, and
   initial style files.
2. Start writing by activating `/cw-muse` in chat and describing what you want
   to work on. Antigravity automatically loads your root `AGENTS.md` in every
   session, and `/cw-muse` delegates review, research, and KB capture lanes to
   the `cw-*` subagents (`cw-critic`, `cw-writer`, `cw-kb-lead`,
   `cw-reader-sim`, etc.).
"""


MUSE_EXTRA_SKILLS = ("training-wheel", "transcribe-manga", "token-budgeting")

MUSE_SPECIALIZED_MODES = """
## Specialized Modes

Load these additional skills when the session calls for them:

- `/cw-training-wheel` — when the author (including ESL writers) wants to draft
  full prose themselves from a granular 5-pillar beat blueprint instead of
  having you draft the prose.
- `/cw-transcribe-manga` — when transadapting Japanese manga or storyboards
  into an intermediate literary transcript before outlining or drafting prose.
- `/cw-token-budgeting` — when working with large manuscripts, outlines, or
  multi-chapter archives that need context-window zoning or caching.
"""


def map_skill(name: str) -> str:
    return SKILL_ALIASES.get(name, f"cw-{name}")


def map_agent(name: str) -> str:
    return f"cw-{name}"


def split_frontmatter(text: str) -> tuple[str, str]:
    """Return (frontmatter_yaml, body) from a markdown file."""
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != "---":
        return "", text
    for i in range(1, len(lines)):
        if lines[i].strip() == "---":
            return "".join(lines[1:i]), "".join(lines[i + 1 :])
    return "", text


def parse_simple_yaml(fm: str) -> dict[str, object]:
    """Parse the simple YAML frontmatter subset used in Claude agents/skills."""
    data: dict[str, object] = {}
    lines = fm.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip() or line.lstrip().startswith("#"):
            i += 1
            continue
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not match:
            i += 1
            continue
        key, val = match.group(1), match.group(2).strip()
        if val in {"|", ">", "|-", ">-"}:
            block: list[str] = []
            i += 1
            while i < len(lines) and (lines[i].startswith("  ") or not lines[i].strip()):
                block.append(lines[i][2:] if lines[i].startswith("  ") else "")
                i += 1
            data[key] = "\n".join(block).strip()
            continue
        if val == "":
            items: list[str] = []
            i += 1
            while i < len(lines) and re.match(r"^\s*-\s+", lines[i]):
                items.append(re.sub(r"^\s*-\s+", "", lines[i]).strip())
                i += 1
            data[key] = items
            continue
        if (val.startswith("'") and val.endswith("'")) or (
            val.startswith('"') and val.endswith('"')
        ):
            val = val[1:-1].replace("''", "'")
        data[key] = val
        i += 1
    return data


def yaml_quote(value: str) -> str:
    escaped = value.replace('"', '\\"')
    return f'"{escaped}"'


def rewrite_references(
    text: str,
    skills: set[str],
    agents: set[str],
    package_name: str,
) -> str:
    """Rewrite Claude-namespaced skill refs and backticked agent refs to cw-*."""

    def replace_namespaced(match: re.Match[str]) -> str:
        slash = match.group(1) or ""
        target = match.group(2)
        if target in skills:
            return f"{slash}{map_skill(target)}"
        if target in agents:
            return map_agent(target)
        return match.group(0)

    text = re.sub(
        rf"(/){re.escape(package_name)}:([a-z0-9][a-z0-9-]*)|(?<![A-Za-z0-9_-]){re.escape(package_name)}:([a-z0-9][a-z0-9-]*)(?![A-Za-z0-9_-])",
        lambda m: (
            f"/{map_skill(m.group(2))}"
            if m.group(2) and m.group(2) in skills
            else (
                map_agent(m.group(2))
                if m.group(2) and m.group(2) in agents
                else (
                    map_skill(m.group(3))
                    if m.group(3) and m.group(3) in skills
                    else (
                        map_agent(m.group(3))
                        if m.group(3) and m.group(3) in agents
                        else m.group(0)
                    )
                )
            )
        ),
        text,
    )

    # Rewrite backticked bare skill references (`/skill`)
    def replace_bare_skill(match: re.Match[str]) -> str:
        name = match.group(1)
        if name in skills:
            return f"`/{map_skill(name)}`"
        return match.group(0)

    text = re.sub(r"`/([a-z][a-z0-9-]*)`", replace_bare_skill, text)

    # Rewrite backticked agent names (`writer`, `critic`, `kb-lead`, etc.)
    def replace_backticked_agent(match: re.Match[str]) -> str:
        name = match.group(1)
        if name in agents:
            return f"`{map_agent(name)}`"
        return match.group(0)

    text = re.sub(r"`([a-z][a-z0-9-]*)`", replace_backticked_agent, text)
    return text


def parse_upstream_tools_and_subagents(fm: str) -> tuple[dict[str, str], list[str]]:
    """Parse `tools:` mapping and `subagents:` list from an upstream `agents/<name>.md`."""
    tools_map: dict[str, str] = {}
    subagents: list[str] = []
    lines = fm.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if re.match(r"^tools:\s*$", line):
            i += 1
            while i < len(lines) and (lines[i].startswith("  ") or not lines[i].strip()):
                m = re.match(r"^\s+([^:]+):\s*(.+?)\s*$", lines[i])
                if m:
                    k = m.group(1).strip().strip("'\"")
                    v = m.group(2).strip().strip("'\"")
                    tools_map[k] = v
                i += 1
            continue
        m_sub = re.match(r"^subagents:\s*(.*)$", line)
        if m_sub:
            val = m_sub.group(1).strip()
            if val.startswith("[") and val.endswith("]"):
                inner = val[1:-1].strip()
                if inner:
                    subagents = [x.strip().strip("'\"") for x in inner.split(",") if x.strip()]
            elif val == "":
                i += 1
                while i < len(lines) and re.match(r"^\s*-\s+", lines[i]):
                    subagents.append(re.sub(r"^\s*-\s+", "", lines[i]).strip().strip("'\""))
                    i += 1
                continue
        i += 1
    return tools_map, subagents


def agent_tools(
    name: str,
    disallowed: list[str],
    upstream_tools: dict[str, str] | None,
    upstream_subagents: list[str],
) -> list[str]:
    """Derive Antigravity SDK BuiltinTools wire names per agent.

    Ref: https://antigravity.google/docs/sdk/tools/
    """
    tools: list[str] = ["view_file"]
    dis = set(disallowed)

    if upstream_tools:
        if upstream_tools.get("write") == "allow" and "Write" not in dis:
            tools.append("create_file")
        if upstream_tools.get("edit") == "allow" and "Edit" not in dis:
            tools.append("edit_file")
        if upstream_tools.get("bash") == "allow" and "Bash" not in dis:
            tools.append("run_command")
        if upstream_tools.get("web") == "allow":
            tools.extend(["search_web", "read_url_content"])
        if upstream_subagents and "Agent" not in dis:
            tools.extend(["invoke_subagent", "run_workflow"])
        if upstream_tools.get("ask_user") != "deny" and "AskUserQuestion" not in dis:
            tools.append("ask_question")
        return tools

    # External agents (e.g. meridian-base) without a local `agents/<name>.md`
    if "Write" not in dis:
        tools.append("create_file")
    if "Edit" not in dis:
        tools.append("edit_file")
    if name not in PURE_READ_AGENTS and "Bash" not in dis:
        tools.append("run_command")
    if name in EXTERNAL_ORCHESTRATORS and "Agent" not in dis:
        tools.append("invoke_subagent")
    if "AskUserQuestion" not in dis:
        tools.append("ask_question")
    return tools


def convert_agent(
    src_path: Path,
    dest_path: Path,
    skills: set[str],
    agents: set[str],
    package_name: str,
) -> None:
    raw = src_path.read_text(encoding="utf-8")
    fm_text, body = split_frontmatter(raw)
    meta = parse_simple_yaml(fm_text)

    orig_name = str(meta.get("name") or src_path.stem)
    new_name = map_agent(orig_name)
    desc = str(meta.get("description") or "").strip()
    disallowed = [str(x) for x in meta.get("disallowedTools", [])]  # type: ignore[union-attr]

    upstream_tools: dict[str, str] | None = None
    upstream_subagents: list[str] = []
    upstream_path = UPSTREAM_AGENTS / f"{orig_name}.md"
    if upstream_path.is_file():
        up_fm_text, _ = split_frontmatter(upstream_path.read_text(encoding="utf-8"))
        upstream_tools, upstream_subagents = parse_upstream_tools_and_subagents(up_fm_text)

    tools = agent_tools(orig_name, disallowed, upstream_tools, upstream_subagents)

    new_fm = "\n".join(
        [
            "---",
            f"name: {new_name}",
            f"description: {yaml_quote(desc)}",
            "subagent: true",
            "mainAgent: true",
            f"tools: [{', '.join(tools)}]",
            "---",
        ]
    )
    new_body = rewrite_references(body, skills, agents, package_name)
    if orig_name == "muse":
        extras = [f"/{map_skill(s)}" for s in MUSE_EXTRA_SKILLS if s in skills]
        if extras and "Load these skills when the task fits:" in new_body:
            new_body = re.sub(
                r"(Load these skills when the task fits:[^\n.]+)\.",
                lambda m: f"{m.group(1)}, {', '.join(extras)}.",
                new_body,
                count=1,
            )
    dest_path.write_text(new_fm + new_body, encoding="utf-8")


def convert_skill_md(
    src_path: Path,
    dest_path: Path,
    orig_skill: str,
    skills: set[str],
    agents: set[str],
    package_name: str,
) -> None:
    raw = src_path.read_text(encoding="utf-8")
    fm_text, body = split_frontmatter(raw)
    new_skill = map_skill(orig_skill)

    # Update `name:` in frontmatter while preserving other fields cleanly
    fm_lines = fm_text.splitlines()
    updated_fm_lines: list[str] = []
    replaced_name = False
    for line in fm_lines:
        if re.match(r"^name:\s*", line):
            updated_fm_lines.append(f"name: {new_skill}")
            replaced_name = True
        else:
            updated_fm_lines.append(line)
    if not replaced_name:
        updated_fm_lines.insert(0, f"name: {new_skill}")

    new_body = rewrite_references(body, skills, agents, package_name)

    if orig_skill == "project-setup":
        new_body = new_body.replace(
            "- `resources/meridian-cli.md`",
            "- `resources/antigravity.md` — Google Antigravity (VS Code / Antigravity IDE) with this plugin.\n- `resources/meridian-cli.md`",
        )
    elif orig_skill == "creative-writing-muse":
        new_body = new_body.rstrip() + "\n" + MUSE_SPECIALIZED_MODES

    dest_path.write_text(
        "---\n" + "\n".join(updated_fm_lines) + "\n---" + new_body,
        encoding="utf-8",
    )


def build_plugin_json(src_meta: dict[str, object]) -> dict[str, object]:
    author_raw = src_meta.get("author")
    if isinstance(author_raw, dict):
        author = str(author_raw.get("name", ""))
    else:
        author = str(author_raw or "")

    return {
        "name": str(src_meta.get("name", "creative-writing-skills")),
        "displayName": "Creative Writing Skills",
        "version": str(src_meta.get("version", "0.1.0")),
        "description": (
            "Composable subagents and skills for creative writing projects. "
            "Run /cw-project-setup once per book, then activate /cw-muse as "
            "your creative partner to brainstorm, draft, critique, and maintain "
            "your story's knowledge base."
        ),
        "author": author,
        "homepage": str(src_meta.get("homepage", "")),
        "repository": str(src_meta.get("homepage", "")),
        "suggestedPrompts": [
            "Run /cw-project-setup to initialize a new book project in this workspace",
            "Activate /cw-muse to brainstorm and outline my story premise",
            "Activate /cw-muse to draft or critique the next chapter using my kb/ style and canon",
        ],
    }


def main() -> int:
    src_plugin_json = json.loads(
        (SRC / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8")
    )
    package_name = str(src_plugin_json["name"])

    skill_sources: dict[str, Path] = {
        p.parent.name: p.parent for p in (SRC / "skills").glob("*/SKILL.md")
    }
    if EXTRA_SKILLS_SRC.is_dir():
        for p in EXTRA_SKILLS_SRC.glob("*/SKILL.md"):
            skill_sources.setdefault(p.parent.name, p.parent)

    skills = set(skill_sources)
    agents = {p.stem for p in (SRC / "agents").glob("*.md")}

    if DEST.exists():
        shutil.rmtree(DEST)
    (DEST / "agents").mkdir(parents=True)
    (DEST / "skills").mkdir(parents=True)

    # 1. plugin.json
    (DEST / "plugin.json").write_text(
        json.dumps(build_plugin_json(src_plugin_json), indent=2) + "\n",
        encoding="utf-8",
    )

    # 2. Agents
    for agent_path in sorted((SRC / "agents").glob("*.md")):
        out_name = f"{map_agent(agent_path.stem)}.md"
        convert_agent(agent_path, DEST / "agents" / out_name, skills, agents, package_name)

    # 3. Skills (plugin/claude/skills + any fork-added skills in skills/)
    for orig_skill, skill_dir in sorted(skill_sources.items()):
        new_skill = map_skill(orig_skill)
        out_skill_dir = DEST / "skills" / new_skill
        shutil.copytree(skill_dir, out_skill_dir)

        for md_file in out_skill_dir.rglob("*.md"):
            if md_file.name == "SKILL.md" and md_file.parent == out_skill_dir:
                convert_skill_md(
                    skill_dir / "SKILL.md",
                    md_file,
                    orig_skill,
                    skills,
                    agents,
                    package_name,
                )
            else:
                content = md_file.read_text(encoding="utf-8")
                md_file.write_text(
                    rewrite_references(content, skills, agents, package_name),
                    encoding="utf-8",
                )

        if orig_skill == "project-setup":
            (out_skill_dir / "resources" / "antigravity.md").write_text(
                ANTIGRAVITY_WALKTHROUGH, encoding="utf-8"
            )

    print(
        f"Built {DEST.relative_to(REPO)} with {len(agents)} agents and {len(skills)} skills."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
