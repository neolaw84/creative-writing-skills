# Plugin Dev Comm: Architecture & Optimization Findings for `cw-create-author-agent`

- **From:** Live build, multi-agent orchestration design, and token-budget audit of a generated author plugin (`plugins/<slug>/`)
- **Target Skill:** `cw-create-author-agent` (`resources/templates.md`, `resources/mind-extraction.md`, `scripts/build_samples.py`, `SKILL.md`)
- **Date:** 2026-12-12

---

## Summary

Building and stress-testing a generated author plugin for multi-agent orchestration alongside the `creative-writing` (`cw-`) agent + skill suite surfaced **six concrete, generalizable upgrades** for `cw-create-author-agent`'s templates, scripts, and generated plugin architecture—cutting multi-agent per-chapter token burn by **~30–38%** and the always-on orchestrator hot path by **−26%** without losing voice fidelity or calibration anchors.

---

## 1. Two-Path Runtime Contract & Zero Hard `cw-` Frontmatter Dependencies

- **Finding:** Generated author plugins should assume the `cw-` suite (both `cw-` agents and `cw-` skills) is installed in most sessions, while degrading cleanly when `cw-` is absent.
- **Template updates for `cw-create-author-agent`:**
  - Keep `agents/<slug>.md` frontmatter strictly self-contained (`skills: [skills/<slug>]`, zero `cw-*` dependencies) so the plugin never fails to load standalone.
  - Add a **Step 0 Runtime Capability Check** in `mind/working-loop.md`: detect once up front whether `cw-` agents/skills are present, then run either **Primary (`cw-` suite)** or **Standalone fallback** over the exact same repo layout (`AGENTS.md`, `kb/` or `work/`, `work/briefs/`, `work/brainstorm-sessions/`, `work/critique-reports/`, `master-timeline.md`, `v1/chapter-N.md`).
  - Wire **`cw-setup`** explicitly into Stage 1 for uninitialized book repos (no `AGENTS.md`/`kb/`), passing recommended mode, genre, naming rules, drafting policy, and the author's `style/` paths (native scaffold when standalone).

---

## 2. Opinionated HITL Posture & Primary Drafter Selection

- **Finding:** The goal is neither a fully autonomous agent nor a thin wrapper over the skill. Purely autonomous agents bypass the human user; purely passive assistants (*"What do you think?"*) waste the cloned `mind/`. The strongest default for `agents/<slug>.md` is **Opinionated HITL**:
  - At every author gate, the agent forms its own judgment first and states an explicit recommendation (*"As `<Name>`, I think `<choice>` should be selected because..."* etc., letting the user confirm or override.
- **Drafting delegation (`cw-writer` vs. `<slug>`):**
  - **Primary (multi-chapter orchestration):** Use **`cw-writer`** (purpose-built `mainAgent: false`, tiny ~282-token prompt, loads `/cw-craft` 5 prose modes + `/cw-writing-principles` + `/cw-story-memory`, clean context isolation, structured judgment-call handoff).
  - **Fallback (standalone or tiny targeted edits):** Draft in-session as `<slug>`.
  - **Avoid:** Spawning `<slug>` itself as a prose-worker subagent (it pays full `mind/` + `SKILL.md` cold-start overhead and carries orchestrator/HITL baggage).

---

## 3. Static Brief Cards + Cached Dynamic Briefs (Zero Inlining)

- **Problem:** In a multi-agent pipeline, loading all full `mind/` files (~7k–8k tokens) inside every spawned `cw-` subagent multiplies token cost 3–4×. Conversely, over-compressing a brief card to ~600 abstract bullets loses voice/method adherence, and inlining file contents into subagent prompts bloats and confuses the orchestrator.
- **Recommended architecture:**
  1. **Immutable static brief cards in `mind/` (~1,200–1,800 tokens each, subagents ONLY):**
     - `mind/brief-writer.md` (for `cw-writer`, `cw-outliner`, `cw-brainstormer`)
     - `mind/brief-critic.md` (for `cw-critic`, `cw-continuity-checker`, `cw-reader-sim`, `cw-character-sim`)
     - **Critical rules:** Main `<slug>` agent **MUST NOT** load these cards (it already holds full `mind/`); never mutate plugin files; keep concrete **`Stop:` gates** and **Generic-LLM vs. Author contrast pairs** (~1.2k–1.8k tokens) to avoid over-compression false economy.
  2. **Cached dynamic briefs in the project repo (`work/briefs/ch-XX-writer-brief.md` / `ch-XX-critic-brief.md`):**
     - Orchestrator writes a tiny dynamic brief listing exact file paths to read (static card, ≤2 `style/` files, sample ranges, active canon, locked `Final Decisions`, `Author-Only Meta` guards, active rulings, target output path), then tells the subagent simply to read that brief path and its listed files (**zero inlining**, full cross-session audit trail).

---

## 4. Auto-Generate a Per-Passage Precision Index in `scripts/build_samples.py`

- **Finding:** Loading a full `samples/` bundle (~4k–5.3k tokens in Latin scripts; ~10k–13k in multi-byte scripts) for routine chapter drafting burns tokens and can mix conflicting registers/modes, whereas reading only 1 passage risks single-tone overfitting.
- **Concrete upgrade to `scripts/build_samples.py`:**
  - Extend `build_samples.py` so `samples/README.md` automatically includes:
    1. A two-tier **Reading Strategy** (precision-read **2–3 mode/register-matched passages** via bundle-local `StartLine`/`EndLine` for routine chapters; **1 full bundle** for initial book-level calibration; `../maps/` for exact unbundled scenes).
    2. A **Bundle Summary** table with `~Tokens`.
    3. A **Per-Passage Precision Index** table (`ID | Bundle | Lines (bundle-local L<from>-L<to>) | Bytes | ~Tok | Mode & POV | Tags | Scene Focus`).
  - This plugs directly into cached dynamic briefs (`work/briefs/ch-XX-writer-brief.md`), allowing `cw-writer` to read 2–3 exact passages in one shot while leaving `audit_samples.py` untouched.

---

## 5. Always-On Hot-Path Compression (What to Compress vs. Preserve)

Measured on a Yellow-zone generated plugin (excluding corpus-dependent `data/`, `samples/*.md`, `plots/`, `maps/`, `lore/`, `evidence/`, `persona/`):

| File | Before | After | Change |
| :--- | :---: | :---: | :---: |
| `agents/<slug>.md` | 1,002 w (~1,987 tok) | **380 w (~758 tok)** | **−62%** |
| `skills/<slug>/SKILL.md` *(kept 100% self-contained)* | 802 w (~1,592 tok) | **553 w (~1,108 tok)** | **−31%** |
| `mind/working-loop.md` *(8-stage Markdown matrix)* | 1,582 w (~3,140 tok) | **919 w (~1,777 tok)** | **−43%** |
| **Always-On Hot Path** *(incl. untouched `thinking-procedure.md` + `failure-modes.md`)* | **5,969 w (~11,723 tok)** | **4,435 w (~8,648 tok)** | **−26%** |
| `INDEX.md` | 919 w (~1,884 tok) | **697 w (~1,477 tok)** | **−24%** |

Note: The Before, After and Change columns are for illustration from our works. These are not for blindly followed in your skill. 

### Template Guidance for `resources/templates.md`
- **Compress (lossless):**
  1. Deduplicate `agents/<slug>.md` against `SKILL.md` (one-way: `SKILL.md` stays 100% self-contained for standalone use; `agents/<slug>.md` relies on `SKILL.md` via `skills:` frontmatter and keeps only persona dispatch + high-priority guardrails).
  2. Format `mind/working-loop.md` as a concise Global Rules block + an **8-row Stage Matrix** (`Stage | Invariant Gate | Primary cw- | Standalone Fallback`), keeping full historical citations in `evidence/`.
  3. Keep `INDEX.md` table descriptions to 3–5 words.

### Measured Multi-Agent Per-Chapter Token Impact (~2,500-word chapter, 1 draft + critique pass)
- **Before:** ~260k–415k gross input / ~12k–19k output
- **After:** **~183k–257k gross input** (~104k–142k uncached) / **~10k–13k output** (**~30–38% reduction**, plus ~6k–10k more saved per chapter once precision sample ranges are used in routine drafting).
