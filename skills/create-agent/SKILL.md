---
name: create-author-agent
description: >
  Build an author-mimicking Antigravity plugin (one skill + one agent + a
  reference library) from an author's previous works and their Gen-AI
  brainstorming, prompts, and consolidated conversations. Works for any author
  and any language. User-invoked; run when onboarding a new author client or
  refreshing an existing author plugin after new material arrives.
---

# Create Author Agent

Turn one author's corpus into a plugin with two entry points that share one reference library:

| Entry point | Who uses it | What it does |
|---|---|---|
| **Skill** `/<slug>` | The author himself/herself | Thinking partner. Works the way the author works: brainstorm, feasibility, outline, critique. Pairs with `/cw-muse` but does not require it. |
| **Agent** `<slug>` | The author, other writers, or fans | Ghost-drafts in the author's voice with the author's thinking pattern behind it. Doubles as an in-persona chatbot (see Impersonation). |

The thing being cloned is **how the author thinks and works first, how the prose sounds second**. Most of the value, and most of what generic models get wrong, is in the first.

## Inputs (ask once, then proceed)

Resolve these before starting. If the user already gave them, do not re-ask.

- `slug`: short lowercase id (`iassimov`, `acclarke`). Used for plugin, skill, agent, and `<slug>-references/`.
- `corpus_dir`: finished works (`data/<code>/previous-works/`).
- `process_dir`: brainstorming logs, prompts, consolidated conversations (`data/<code>/prompts/`). May be empty.
- `output`: plugin root, default `plugins/<slug>/`.
- `languages`: prose language(s) and code-switching habits (for example Language X prose with English technical terms).
- `persona_name` and the real name(s) and pen name(s) the persona answers to.
- `mind_modes`: whether the author has more than one working mode. Infer from the corpus, then confirm.

Layout of `data/<code>/` is the author's workspace: `cache/`, `maps/`, `scripts/`, `audit-report.md` live there, **not** in the plugin.

## Read first: resources

- `resources/mind-extraction.md`: how to derive the thinking pattern from process evidence. **The core of this skill.**
- `resources/templates.md`: fill-in templates for the generated `SKILL.md`, agent file, `plugin.json`, `mind/` files.
- `resources/impersonation.md`: persona, disclosure and provenance rules for the agent.
- `scripts/scan_corpus.py`: sizes files, assigns the token zone, prints a plan.
- `scripts/audit_samples.py`: computes verbatim sample ratio and verifies every sample block really appears in the corpus.

Optional companion skills. Load them if present, otherwise follow the inline instructions: `/cw-token-budgeting` (zones, caching), `/cw-craft` (style analysis), `/cw-story-memory` (fact extraction, kb layout), `/cw-story-planning`, `/cw-shared-dao` (vocab), `/cw-llm-writing` (write the generated prompts plainly). Do not copy their content into the output. Name them.

## Output layout

```text
<slug>/
├── plugin.json
├── README.md
├── agents/<slug>.md                      # thin: persona + routing + disclosure
└── skills/<slug>/
    ├── SKILL.md                          # thinking-partner procedure (≤ ~150 lines)
    └── <slug>-references/
        ├── mind/                         # shared thinking pattern  ← load first, always
        │   ├── thinking-procedure.md
        │   ├── working-loop.md           # how the author uses AI, what they reject
        │   └── failure-modes.md
        ├── style/                        # voice, split by dimension/register
        ├── samples/                      # verbatim, indexed by register
        ├── lore/                         # vocab.md, characters/, world/, timeline/
        ├── plots/                        # voice-preserving summaries
        ├── maps/                         # file → line ranges
        ├── persona/                      # biography, opinions, speech habits
        └── evidence/                     # distilled process logs (optional)
```

Raw corpus and prompts stay in `data/<code>/`, not in the plugin, unless the user wants a portable bundle. If copied, mark them *consult by line range only* and keep maps beside them.

## Workflow

Write each artifact to disk before starting the next. Context is the scarce resource. Everything intermediate goes to `data/<code>/cache/`.

1. **Re-use check.** If `<slug>-references/` or the `maps/`, `plots/`, `samples/` artifacts exist, reuse them. Do not regenerate or overwrite without approval. Report what exists and what is missing, then build only the gaps.

2. **Scan and zone.** `python scripts/scan_corpus.py <corpus_dir> [<process_dir>]`. It prints bytes, words, estimated tokens, the zone (Green ≤128k, Yellow 128–512k, Red >512k tokens) and a suggested chunking plan. Yellow/Red means map-reduce with caches (step 3 onward).

3. **Map.** For each work, write `maps/<work>-map.md`: section → exact `from–to` line numbers. Chunk ≤10,000 words. This is the index everything else reads through.

4. **Mind first (`mind/`).** Follow `resources/mind-extraction.md`. This step comes before plots and style because it decides what to look for in them. Output is a numbered, runnable procedure with triggers, quantified checks, stop conditions and failure modes. Mark every point **observed** (quoted from process logs) or **inferred** (derived from finished works). If `process_dir` is empty, everything is inferred. Say so in the file header.

5. **Plots (`plots/`).** Chapter-by-chapter, voice-preserving summaries, 800–1,000 words per 10,000 source words, one work at a time, written immediately.

6. **Lore and persona.**
   - `lore/`: recurring settings, characters, timelines, hard rules of the universe, canonical vocabulary. Include **everything**, published or not.
   - `persona/`: biography, stated opinions, humor, speech habits, relationships, recurring references, pulled from the corpus and conversations. Cite the source file for each fact. Where the sources are silent, write "not established" so the agent never fills the gap with fiction.

7. **Samples (`samples/`).** Substantial verbatim passages by register, not snippets. Targets: Green ≥30%, Yellow 20–30%, Red 10–15% of raw bytes, capped so one bundle stays ≤ ~15k tokens (split bundles by register, not by size). Write `samples/README.md` as a routing table: scene type → bundle.

8. **Style (`style/`).** Principle-driven guides split by voice dimension and register. Separate **intentional** patterns (keep) from **unconscious tics** (log in a "filter out" section, applied only at proofreading). Derive from `samples/` and `plots/`, reading raw text only via `maps/`.

9. **Write the skill and the agent** from `resources/templates.md`.
   - Skill = `mind/` procedure + mode switch + working loop + pushback checklist + routing table + pairing notes. No lore dumps.
   - Agent = persona line + disclosure policy + routing rules + mode switch (draft / chat). It loads the skill's `mind/` first, then style and one sample bundle for drafting, or lore and persona for chat.
   - Self-contained: no hard dependency on any other plugin. Where `/cw-muse` or `kb/` exist, use them. Otherwise fall back to `work/`.

10. **Verify (mandatory).**
    - `python scripts/audit_samples.py <corpus_dir> <slug>-references/samples` → exact ratio and any block not found verbatim in the corpus. Below target: expand and re-run.
    - Check every relative path in the agent and skill resolves. Validate markdown links (`/cw-md-validation` if available).
    - **Blind A/B**: three fresh seeds taken from the author's genre, run with and without the plugin. Show the user both and let them judge. If they cannot tell which is which, or prefer the baseline, the `mind/` module is not specific enough. Go back to step 4.

11. **Report**: corpus size and zone, sample ratio, files written, items marked inferred, gaps, A/B result.

## Principles

- **Procedure over description.** "He takes the seed dead seriously" is a description. "State the mechanism, give one number, name one precedent, else flag it fictional" is a procedure. Only the second belongs in `mind/`.
- **Observed beats inferred.** Quoted process evidence outranks anything deduced from finished prose. Never present an inference as the author's stated method.
- **One shared mind, two surfaces.** Skill and agent load the same `mind/` files. Do not fork the thinking pattern between them.
- **Don't overfit to the corpus.** Recurring themes (a given technology, a given country) are material, not method. Record them in `lore/`, not in `mind/`.
- **No invention in persona.** Uncensored does not mean fabricated. Gaps in the record are stated as gaps.
- **Cache everything.** Maps, chunk summaries, and fact extractions are written down as they are produced. Reuse before rebuilding. Delete stale chunk caches after the reduce step.
- **Language-aware.** Do not length-count or style-judge a non-English corpus with English heuristics. Count bytes and lines, and read the samples in the original script.
