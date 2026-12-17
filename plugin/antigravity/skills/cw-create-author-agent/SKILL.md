---
name: cw-create-author-agent
description: >
  Derive an author-mimicking Antigravity plugin (one thinking-partner skill, one
  ghost-writing/persona agent, one shared reference library with a snapshot of
  the source works) from an author's published works plus their Gen-AI
  brainstorming, prompts, and consolidated conversations. Reads the corpus
  verbatim once, in parallel, then reduces: mind (thinking procedure), maps,
  voice-preserving plot summaries, lore, persona, verbatim samples, style
  guides. Works for any author and language. User-invoked; run when onboarding
  a new author or appending new material to an author plugin.
model-invocable: false
metadata:
  type: checkpoint
---
# Create Author Agent

Turn one author's corpus into a plugin with two entry points that share one reference library:

| Entry point | Who uses it | What it does |
|---|---|---|
| **Skill** `/<slug>` | The author | Thinking partner. Works the way the author works: brainstorm, feasibility, outline, critique. Pairs with `/cw-muse` but does not require it. |
| **Agent** `<slug>` | The author, other writers, or fans | Ghost-drafts in the author's voice with the author's thinking pattern behind it. Also answers in persona (see `resources/impersonation.md`). |

What gets cloned is **how the author thinks and works first, how the prose sounds second**. Most of the value is in the first.

The generated plugin lives in the author-plugins repo (default `plugins/<slug>/`), not in this skill's repo. It is not built or prefixed by this repo's tooling.

## Skills to Load

Load each skill when its phase needs it. If one is not installed, follow the inline instructions and say so in the report.

- `/cw-token-budgeting`: token zones, size heuristics, `cache/` naming, map-reduce ingestion.
- `/cw-craft` (`resources/style-analysis.md`): style extraction, voice dimensions, file splitting, intentional patterns vs. unconscious tics.
- `/cw-story-memory` (`resources/fact-extraction.md`, `resources/kb-layout.md`, `resources/story-reference-writing.md`): canon, character profiles, world rules, timelines, durable reference pages.
- `/cw-story-planning` (`resources/story-architecture.md`): chapter, scene and arc tracking for plot summaries.
- `/cw-writing-principles`: reader reward channels, show-don't-tell, AI prose tells.
- `/cw-shared-dao`: canonical terms and aliases for `lore/vocab.md`.
- `/cw-llm-writing`: plain, scannable prose for the generated skill, agent and README.
- `/cw-md-validation`: link and diagram check before finishing.

Subagents do the parallel read (step 2). Use a subagent type that can write files. A read-only explorer cannot write its extraction. For the reduce phase, `cw-style-creator` can take style extraction and `cw-kb-lead` lore and canon, each briefed with the extractions, the schema and the relevant skills.

## Inputs

Resolve these before starting. If the user already gave them, do not re-ask. Ask once, in one message, for whatever is missing.

- `slug`: short lowercase id (for example `iassimov`). Used for the plugin, skill, agent and `<slug>-references/`. Do **not** prefix it with `cw-`; .
- `corpus_dir`: published works. Samples come only from here.
- `process_dir`: brainstorming logs, prompts, consolidated conversations. May be empty. Feeds `mind/`, `persona/`, `evidence/`, and unpublished `lore/`. Never feeds `samples/`.
- `work_dir`: intermediate files (`cache/`, drafts, `audit-report.md`). Default `work/<slug>/`. Not shipped.
- `output`: plugin root. Default `plugins/<slug>/`. Ask for a path if the user wants another.
- `languages`: prose language(s), code-switching habits, terms kept in the source language.
- `persona`: persona name; real and pen names it answers to.
- `mind_modes`: whether the author works in more than one mode. Infer from the corpus, then confirm.

## Read First: Resources and Scripts

Paths are relative to this file.

- `resources/extraction-schema.md`: what each parallel reader writes for its chunk. **The contract between step 2 and step 3.**
- `resources/mind-extraction.md`: how to reduce process evidence into a runnable thinking procedure. **The core of this skill.**
- `resources/templates.md`: templates for the generated skill, agent, `plugin.json`, README, `INDEX.md` and `mind/` files.
- `resources/impersonation.md`: persona, disclosure, provenance and mode rules.
- `scripts/scan_corpus.py`: sizes files, assigns the token zone, prints a chunking plan.
- `scripts/build_samples.py`: cuts sample bundles from the corpus by line range, from a selection manifest.
- `scripts/audit_samples.py`: computes the verbatim ratio and checks that every sample block appears in the corpus.

If scripts cannot run (for example on claude.ai), use `wc -c`, `wc -w`, `wc -l` and `sed -n 'A,Bp'` by hand.

## Output Layout

```text
<slug>/
├── plugin.json
├── README.md
├── agents/<slug>.md                      # modes, disclosure, provenance, routing; reads mind/
└── skills/<slug>/
    ├── SKILL.md                          # thinking-partner procedure (≤ ~150 lines)
    └── <slug>-references/
        ├── INDEX.md                      # one router: path, purpose, read when, ~tokens
        ├── mind/                         # thinking pattern; load first, always
        │   ├── thinking-procedure.md
        │   ├── working-loop.md           # Global Rules + compact Stage Matrix
        │   ├── failure-modes.md
        │   ├── brief-writer.md           # subagents ONLY (~1.2k–1.8k tok; main <slug> MUST NOT load)
        │   └── brief-critic.md           # subagents ONLY (~1.2k–1.8k tok; main <slug> MUST NOT load)
        ├── style/                        # voice only: what shows at sentence/paragraph level
        ├── samples/                      # verbatim bundles + README precision index
        ├── lore/                         # vocab.md, entities.md, characters/, world/, timeline/
        ├── plots/                        # events in order, per work, voice-preserving
        ├── maps/                         # source file → line ranges
        ├── persona/                      # biography, opinions, speech habits
        ├── evidence/                     # distilled process logs with quotes + line refs
        └── data/
            ├── previous-works/           # snapshot of published works (verbatim)
            └── prompts/                  # snapshot of process material (verbatim)
```

`data/` is a snapshot, the plugin's own copy. Copy it once; do not copy `cache/` or helper scripts. Later realignment is append-only: new works get new files and new map files, and appended chapters extend the existing map. Maps are plain `file → from–to` ranges, relative to the references folder.

## Reading Order for the Generated Skill and Agent

State this in `INDEX.md` and `SKILL.md` (`agents/<slug>.md` inherits it via `skills: [skills/<slug>]`):

- **Drafting, and style reference while chatting.** Decide which prose is needed. For routine chapters/scenes, precision-read **2–3 mode/register-matched passages** via bundle-local `StartLine`/`EndLine` in `samples/README.md`. For initial book/project calibration, read **1 full bundle**. If the samples do not hold the exact reference passage, look it up in `maps/` and read only that line range of `data/previous-works/`.
- **Factual or lore questions in chat.** `persona/`, then `lore/` and `plots/`. Use `maps/` and a range read only when the exact wording matters.
- **Never** read a whole raw file. Never load the whole references folder. Main `<slug>` **never** loads `mind/brief-writer.md` or `mind/brief-critic.md`.

## Naming and Paths in the Generated Files

- Antigravity installs this repo's skills and agents under a `cw-` prefix (muse becomes cw-muse, craft becomes cw-craft). The generated plugin targets Antigravity, so inside its files write companion references as plain-text slash names with that prefix (for example "pair with /cw-muse"). Do not use this repo's unprefixed names there.
- Paths inside the generated agent are relative to the agent file (`../skills/<slug>/<slug>-references/...`). Paths inside the generated skill are relative to its `SKILL.md`. State this at the top of each file.
- The generated agent's frontmatter: `name`, quoted `description`, `subagent: true`, `mainAgent: true`, `skills: [skills/<slug>]`, `tools: [read_file, write_file, edit_file, run_command, manage_task, schedule, search_web, search_marketplace, list_plugin_accounts, define_subagent, invoke_subagent, manage_subagents, send_message, run_workflow, ask_question, update_steps, update_focus]` (explicitly list the 17 safe Antigravity default tools—omitting `tools` falls back to a limited read-only toolset; **never** include `swarm`, `call_mcp_tool`, `list_resources`, or `read_resource` in `tools:`, as the harness injects those 4 by default later and listing any of them prevents the agent from loading properly). The documented `skills` value is a list of skill paths the agent loads. Whether a path can point at a skill in another plugin (such as a cw skill) is untested, so refer to cw skills in the agent body as "load if present" instead of listing them.
- Install locations to document in the README: `~/.gemini/config/plugins/<slug>/` (global) or `<project>/.agents/plugins/<slug>/` (workspace).

## Workflow

The corpus is read verbatim **once**. Everything derived from it is produced in that one pass, written to disk, and reduced later from those files, not from the raw text. Intermediate files go to `<work_dir>/cache/`.

1. **Re-use check.** If `<slug>-references/` or any of its artifacts exist, reuse them. Do not regenerate or overwrite them without the author's approval. Report what exists and what is missing. For an append, treat only the new files as the corpus—and if `mind/` changes, regenerate `mind/brief-writer.md` and `mind/brief-critic.md`.

2. **Scan, zone, chunk.** Run `python scripts/scan_corpus.py <corpus_dir> [<process_dir>]`. It prints bytes, words, estimated tokens and the zone (Green ≤128k, Yellow 128–512k, Red >512k tokens) per `/cw-token-budgeting`. Cut every file into chunks of ≤10,000 words, **at chapter or scene boundaries**, and write the list to `<work_dir>/cache/chunks.md` (id, file, from, to).

3. **Map phase: read once, in parallel.** Launch one subagent per chunk, in batches the harness allows. Brief each with its chunk range, `resources/extraction-schema.md`, the schema variant (work or process), and the skills in "Skills to Load" that bear on extraction. Each writes `<work_dir>/cache/extract_<chunk-id>.md` before returning, and nothing else. No subagents available: do the same chunks one at a time, writing each file before starting the next.

4. **Reduce phase: build each artifact from the extractions.** Do not re-read raw text, except one range at a time to settle a conflict between extractions. Order:
   1. `maps/`: concatenate the MAP sections; one file per work, keeping style/register triggers (`registers`) on every row so passages can be pinpointed by style as well as plot.
   2. `plots/`: per `/cw-story-planning`; stitch the chunk summaries per work, keeping local voice and including the source line range (`data/previous-works/<file> L<from>-L<to>`) in each chapter or scene heading.
   3. `lore/` and `lore/entities.md`: merge LORE tables, one home per fact. `lore/` holds facts about entities and rules; `plots/` holds events in order and links to lore instead of restating it. `entities.md` maps each entity to its lore file, its plot sections and its map lines. Per `/cw-story-memory` and `/cw-shared-dao`.
   4. `persona/`: merge PERSONA tables; cite the source for each fact; where sources are silent write "not established".
   5. `mind/` and `evidence/`: follow `resources/mind-extraction.md`, using the MIND and REJECTION sections. Produce `thinking-procedure.md`, `working-loop.md` (Global Rules + compact Stage Matrix), `failure-modes.md`, and the two immutable subagent-only static brief cards (`brief-writer.md`, `brief-critic.md`, ~1,200–1,800 tokens each).
   6. `samples/`: see step 5.
   7. `style/`: see step 6.

5. **Samples (`samples/`).** Published works only. The target is a share of `corpus_dir` bytes: Green ≥30%, Yellow 20–30%, Red 10–15%. Pool every chunk's SAMPLE CANDIDATES, then select to reach the quota **per register**, so no register is starved. Write the selection as a manifest (including optional `mode`, `pov`, `tags`, `focus`) and run `python scripts/build_samples.py`, which cuts the exact lines from the corpus into bundles with verbatim markers and writes `samples/README.md` with the two-tier reading strategy, bundle summary (`~Tokens`), and per-passage precision index (bundle-local `L<from>-L<to>`). Do not retype passages by hand. Keep each bundle ≤ ~15k tokens by splitting along register.

6. **Style (`style/`).** Per `/cw-craft` (`resources/style-analysis.md`): principle-driven guides split by voice dimension (master voice, register shifts, dialogue, pacing, sensory craft), built from the STYLE sections and `samples/`. Boundary rule: `style/` holds only what shows at sentence or paragraph level. How the author engineers a plot, a scene's pressure, or a document's structure is method and belongs in `mind/`. Keep intentional patterns in `style/`. Log unconscious tics and legacy artifacts under "filter out at proofreading".

7. **Assemble.**
   - Copy the contents of `corpus_dir` (or the corpus in the given form) into `<slug>-references/data/previous-works/` and `process_dir` (if any; or the process in the given form if any) into `<slug>-references/data/prompts/`. Make sure every path in `maps/` and `samples/` resolves from the references folder.
   - Write `INDEX.md` from the template (keep descriptions to 3–5 words, and mark `mind/brief-*.md` subagents-only). It is the only place that lists files and their load rules. The skill and agent point to it.
   - Write the skill, agent, `plugin.json` and README from `resources/templates.md`, following `/cw-llm-writing`. Keep `SKILL.md` 100% self-contained; deduplicate `agents/<slug>.md` one-way against `SKILL.md` (it preloads `skills/<slug>` via frontmatter). With /cw-muse and a `kb/` present, use them. Otherwise fall back to `work/`.

8. **Verify (mandatory).**
   - `python scripts/audit_samples.py <output>/skills/<slug>/<slug>-references/data/previous-works <output>/skills/<slug>/<slug>-references/samples`. It reports the exact ratio and any block not found verbatim. Below target: reselect and rebuild.
   - Check `mind/brief-writer.md` and `mind/brief-critic.md`: each is ~1,200–1,800 tokens (not over-compressed to abstract bullets), retains concrete `Stop:` gates and Generic-LLM vs. Author contrast pairs, and is marked **subagents ONLY (main `<slug>` MUST NOT load)** in `INDEX.md` and `agents/<slug>.md`.
   - Check that every relative path in the agent, skill, `INDEX.md`, maps and samples resolves. Run `/cw-md-validation`.
   - **Blind A/B**: three fresh seeds in the author's genre, run with and without the plugin, plus a few fan-style chat questions. Show both to the user and let them judge. If they cannot tell which is which, or prefer the baseline, `mind/` is not specific enough: return to step 4.5 (and regenerate `mind/brief-*.md` after updating `mind/`).

9. **Report**: corpus size and zone, exact sample ratio, files written, points marked inferred, gaps, A/B result, and any companion skill that was missing.

## Principles

- **Read once.** Re-reading raw text defeats the pipeline. If an artifact needs something the extractions lack, fix the schema and re-run the affected chunks. Do not patch around it.
- **Procedure over description.** "He takes the seed seriously" describes. "State the mechanism, give one number, name one precedent, else flag it fictional" instructs. Only the second belongs in `mind/`.
- **Observed beats inferred.** Quoted process evidence outranks anything deduced from finished prose. Never present an inference as the author's stated method.
- **One mind, two surfaces.** Skill and agent read the same `mind/` files. The agent also states, in its own body, the rules that must always hold (modes, disclosure, provenance, reading order, budget).
- **One home per fact.** Events in `plots/`, entities and rules in `lore/`, voice in `style/`, method in `mind/`. Link, don't restate.
- **Don't overfit.** Recurring themes (a technology, a country, a genre trope) are material, not method. They go in `lore/`, not in `mind/`.
- **Cache as you go.** Write every extraction before moving on. Delete the chunk caches only after the reduce step is verified.
- **Language-aware.** Do not length-count or style-judge a non-English corpus with English heuristics. Count bytes and lines, and read samples in the original script.
- **Show, don't tell.** Style guides and samples show how the author reveals character and world through action, behavior and sensory detail (`/cw-writing-principles`).
