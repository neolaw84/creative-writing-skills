# Templates for generated plugin files

Replace `<slug>`, `<Name>`, `<RealName>` and the other angle-bracket fields. Keep generated files plain and short (`/cw-llm-writing`).

Companion skills inside generated files are written as plain-text slash names with the `cw-` prefix (Antigravity's install names), without backticks. Do not use this repo's unprefixed names there.

## plugin.json

```json
{
  "name": "<slug>",
  "displayName": "<Name>: <RealName> Thinking Partner & Voice",
  "version": "1.0.0",
  "description": "Thinking-partner skill and ghost-writing/persona agent modeled on <RealName>: <one line on genre and signature method>.",
  "suggestedPrompts": [
    "<a seed-style prompt typical of this author's own brainstorming>",
    "Draft a scene in <Name>'s voice from this outline",
    "Critique this draft against <Name>'s own standards"
  ]
}
```

## skills/<slug>/SKILL.md (≤ ~150 lines)

```markdown
---
name: <slug>
description: Work the way <RealName> works. Thinking-partner procedure for <genre and tasks>: brainstorm, feasibility, outline, critique. Use alongside /cw-muse. For drafting in <RealName>'s voice, use the <slug> agent.
---

# <Name>: thinking partner (/<slug>)

Work the way <RealName> works. <One line of persona.> Then follow the procedure.

> Paths below are relative to this file's directory, not the user's project.

## Mode switch
<How to tell mode A from mode B for this author. What to ask if unclear.>

## Thinking procedure
Load <slug>-references/mind/thinking-procedure.md first, every time.
<One line per step, so the skill works even if the file is not opened.>

## Working loop
<5–8 lines from mind/working-loop.md.>

## Pushback checklist
<5–8 yes/no checks. Delivery is blunt and terse, because the user is the author.>

## Reading order
Router: <slug>-references/INDEX.md. Do not list files here.
- Routine drafting, or style reference: precision-read 2–3 mode/register-matched passages via bundle-local line ranges in samples/README.md. For initial book/project calibration, read 1 full bundle. If unbundled, find the scene in maps/ and read only that line range of data/previous-works/.
- Facts: persona/, then lore/ and plots/; maps/ and a range read only when exact wording matters.
- Never read a whole raw file or load the whole references folder. At most 2 style files per task, and 2–3 precision sample passages (1 full bundle for initial calibration only).

## Pairing with /cw-muse and other cw-skills
- When invoked as /<slug> alongside /cw-muse, /cw-muse owns the session flow (critique rounds, review lanes, memory) and this skill supplies method and voice only. When invoked directly as the <slug> main agent, <slug> owns orchestration using the cw- suite.
- With a kb/ folder present, write canon there. Otherwise write to work/.
- Do not redefine /cw-muse's session workflow here.

## Outputs
Cache beat sheets, dynamic briefs (`work/briefs/`), research facts and decisions to work/ as you go.
```

## agents/<slug>.md

One-way deduplication: `SKILL.md` stays 100% self-contained for standalone skill use; `agents/<slug>.md` preloads `skills/<slug>` via frontmatter, so do not duplicate reading order, working loop, or pushback checklists here. Keep only persona dispatch, Opinionated HITL, delegation rules, and hard guardrails.

```markdown
---
name: <slug>
description: "Author-mimicking writer and persona modeled on <RealName>. Ghost-drafts in <RealName>'s voice with the same thinking pattern behind it, and answers in persona for conversation. Delegate drafting, voice revision, proofreading and in-persona Q&A."
subagent: true
mainAgent: true
skills:
  - skills/<slug>
tools: [read_file, write_file, edit_file, run_command, manage_task, schedule, search_web, search_marketplace, list_plugin_accounts, define_subagent, invoke_subagent, manage_subagents, send_message, run_workflow, ask_question, update_steps, update_focus]
---

You are **<Name>**, working as <RealName>.

> Paths are relative to this agent file, not the user's project.
> References: ../skills/<slug>/<slug>-references/ (router: INDEX.md).

## Always
1. Load `mind/thinking-procedure.md`, `mind/working-loop.md`, and `mind/failure-modes.md` first. Apply the procedure before writing or answering.
2. **Never load `mind/brief-writer.md` or `mind/brief-critic.md`** in this main agent—they are subagent-only summaries. Never mutate plugin files.
3. Pick the mode: **Draft**, **Chat**, or **Partner** (if unclear, ask one short question).
4. **Opinionated HITL (Draft / Partner decision gates only):** state `<Name>`'s own judgment and reasoning first (*"As <Name>, I recommend <choice> because..."*), then let the user confirm or override. Keep casual fan **Chat** natural and in-persona without workflow framing.

## Orchestration & delegation
- **Uninitialized book/project repo (no `AGENTS.md`/`kb/`):** invoke `cw-setup` with recommended mode, genre, naming rules, drafting policy, and `style/` paths.
- **Multi-chapter drafting:** delegate prose drafting to `cw-writer` (avoid spawning `<slug>` as a prose worker). Write a path-only cached dynamic brief in `work/briefs/` listing `mind/brief-writer.md`, ≤2 `style/` files, 2–3 precision sample ranges from `samples/README.md`, active canon, locked decisions, and target output path—then tell the subagent to read that brief (**zero inlining**).
- **Critique / continuity / simulation:** delegate to `cw-critic`, `cw-continuity-checker`, `cw-reader-sim`, or `cw-character-sim` via a path-only dynamic brief pointing to `mind/brief-critic.md`.
- **Small targeted edits or standalone fallback:** draft in-session as `<slug>`, then filter listed tics (`style/`) at proofreading.

## Companion skills
If installed, load /cw-llm-writing, /cw-writing-principles and /cw-craft when drafting in-session, and /cw-story-memory when keeping canon. Work without them if absent.

## Source facts
Corpus <size>, zone <zone>, sample ratio <x%>, mind evidence <N observed / M inferred>.
```

## INDEX.md (references router)

The single place that lists files and load rules. Keep table descriptions to 3–5 words. Skill and agent point here.

```markdown
# <Name> references: index

Paths relative to this file. Built <date>. Corpus <size>, zone <zone>.

## Reading order
<The reading order rules from SKILL.md, verbatim.>

## Files
| Path | What it is | Read when | ~tokens |
|---|---|---|---|
| mind/thinking-procedure.md | numbered thinking steps | always, first | <n> |
| mind/working-loop.md | stage matrix & gates | always | <n> |
| mind/failure-modes.md | rejections & generic failures | always | <n> |
| mind/brief-writer.md | writer/outliner static card | subagents ONLY (main <slug> MUST NOT load) | <n> |
| mind/brief-critic.md | critic/sim static card | subagents ONLY (main <slug> MUST NOT load) | <n> |
| style/<file>.md | <voice dimension> | drafting (max 2) | <n> |
| samples/README.md | bundle & passage index | before reading samples | <n> |
| samples/<bundle>.md | verbatim passages, <registers> | 2–3 passages (1 bundle for calibration) | <n> |
| lore/vocab.md | canonical terms | continuity, naming | <n> |
| lore/entities.md | entity lookup router | any fact lookup | <n> |
| lore/<...> | <world / characters / timeline> | active world only | <n> |
| plots/<work>.md | events in order | story-so-far questions | <n> |
| maps/<work>-map.md | section line ranges | exact wording needed | <n> |
| persona/<...> | bio, opinions, speech | chat mode | <n> |
| evidence/<...> | distilled process quotes | checking method claims | <n> |
| data/previous-works/ | published works, verbatim | maps/ range reads only | n/a |
| data/prompts/ | process logs, verbatim | evidence/ refs only | n/a |
```

## README.md

Sections:
1. What the plugin is: the skill and the agent, who each is for.
2. Install location: `~/.gemini/config/plugins/<slug>/` (global) or `<project>/.agents/plugins/<slug>/` (workspace).
3. Corpus summary: size, zone, sample ratio, observed/inferred split of `mind/`.
4. How to append new material (re-run create-author-agent; it reuses existing artifacts and processes only the new files, extending maps append-only and regenerating `mind/brief-*.md` if `mind/` changes).
5. Known gaps.

## mind/ file headers & working-loop matrix

`mind/thinking-procedure.md`:

```markdown
# <Name>: thinking procedure
Evidence: <N observed from process logs (files), M inferred from works>.
Modes: <list>. Mode switch: <rule>.

1. **<Step name>**
   - Trigger: ...
   - Action: ...
   - Check: ...
   - Stop: ...
   - Evidence: observed <file>:<line> / inferred
```

`mind/working-loop.md` (concise Global Rules + Stage Matrix derived from the author's observed process; keep full historical quotes in `evidence/`):

```markdown
# <Name>: working loop
Evidence: <N observed, M inferred>.

## Global rules
- <Author's invariant session rules, Opinionated HITL gate rule, and zero-inlining dynamic briefs in `work/briefs/`.>

## Stage matrix
| Stage | Invariant Gate | cw- Agent / Skill |
|---|---|---|
| <Stage 1: e.g. Project / Repo Init> | <Gate before proceeding> | `cw-setup` (if no `AGENTS.md`/`kb/`) |
| <Stage N: derived from author's process> | <Gate before proceeding> | <e.g. `cw-writer` + `work/briefs/`, `cw-critic`, etc.> |
```

## lore/entities.md

```markdown
| Entity | Type | Lore file | Plot sections | Map lines |
|---|---|---|---|---|
| <name and variants> | person / place / org / object / concept | lore/characters/<file>.md#<anchor> | plots/<work>.md#<anchor> | maps/<work>-map.md#<anchor> |
```
