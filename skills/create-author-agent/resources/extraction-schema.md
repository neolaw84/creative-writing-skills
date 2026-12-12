# Extraction schema (map phase → reduce phase)

Each parallel reader reads its chunk verbatim **once** and writes one file, `<work_dir>/cache/extract_<chunk-id>.md`, in this schema. The reduce phase builds every artifact from these files. Anything the reduce phase will need must be captured here.

## Rules for readers
- Read only your assigned range. Write the file before returning. Return only its path and a one-line status.
- Every item carries a line reference (`L<from>-L<to>`, absolute line numbers in the source file).
- Quotes are not long (≤ 50 words) and exact.
- Record what the text shows. Mark anything you deduced as `inferred`. Never fill a gap with invention.
- Do not summarize beyond the sections below. Do not editorialize.
- Compute sample byte counts exactly (`sed -n 'A,Bp' file | wc -c`) or state `approx`.

## Header (both variants)
```text
chunk: <id>
source: <path relative to corpus or process dir>
lines: <from>-<to>
words: <n>
kind: work | process
```

## Variant A: published work (`kind: work`)

### 1. MAP
Table of sections in order: `heading or label | from | to | one-line content | registers (style/register triggers) | POV/narrator | in-story time`. Boundaries on chapter or scene breaks. Tag `registers` with the scene's style/register triggers (e.g. `action`, `quiet interior`, `dialogue`, `epistolary`, `exposition`, `satire`) matching the register vocabulary used in `SAMPLE CANDIDATES`.

### 2. PLOT
Per chapter or scene, a voice-preserving summary with the source line range in every chapter/scene heading (e.g. `### Ch. 1 — Scene Title (L1-L148)`): what happens, in order, with the local pacing, signature phrasing and distinctive vocabulary kept. Target 800–1,000 words per 10,000 source words. Entities are named exactly as in the text.

### 3. LORE
- **Entities**: `name | type (person, place, org, object, concept) | fact | ref`. One row per fact.
- **Rules**: hard rules of the world (physical, economic, legal, social) as a stated rule plus the passage that shows it. `rule | ref`.
- **Timeline**: `in-story date or order | event | ref`.
- **Vocabulary**: `term | meaning or usage | ref`. Include coined terms, recurring phrases and names with variants.

### 4. PERSONA (what the work shows about the author)
Recurring references, stances the text itself voices, humor, preoccupations, language habits. `observation | ref | observed or inferred`. Only what the text supports.

### 5. STYLE
Sentence-level and paragraph-level patterns only: sentence length and rhythm, diction, figurative habits, dialogue handling, pacing devices, point-of-view handling, typographic habits. `pattern | ref | intentional or tic | reason`. Do not record plot-engineering or structure here (that goes in MIND).

### 6. MIND (inferred from the work)
How the work is engineered, visible in structure: how a premise is set up, how pressure builds, how problems are posed and resolved, how information is withheld or revealed. `observation | ref | inferred`. These are inputs to `mind/`, not conclusions.

### 7. SAMPLE CANDIDATES
Contiguous, paragraph-aligned passages worth quoting verbatim. Enough to cover about 1.5× the zone quota of this chunk's bytes, across the registers present. `id | from | to | bytes | mode & POV | register tags | scene focus | rank 1-5`. Typical size 1000–6,000 bytes; longer only when a scene cannot be cut. Register tags are about scene type and tone (for example action, quiet interior, dialogue, document or letter, exposition), not about plot. `mode & POV` and `scene focus` feed the per-passage precision index in `samples/README.md`.

## Variant B: process material (`kind: process`)
Brainstorming logs, prompts, consolidated conversations. These feed the method, persona and evidence. They never produce samples.

### 1. MAP
Sections by turn or topic: `label | from | to | one-line | who speaks (author / assistant)`.

### 2. MIND EVIDENCE
Answer each question in `resources/mind-extraction.md` §2 where the chunk has evidence: seed, first move, depth, constraint handling, structure, tone control, role of the AI, closure, language habits. `question | quote | ref | tier A`.

### 3. REJECTIONS (tier B)
What the author refused, corrected, cut or told the assistant to stop doing. `what was rejected | quote | what they wanted instead | ref`.

### 4. PERSONA
The author's own words about themselves, their opinions, life, tastes, relationships, humor and speech habits, with quotes. `fact or habit | quote | ref`. Mark each `stated` or `inferred`.

### 5. LORE SEEDS
World facts, characters or plans invented in the conversation but not in published works. `fact | status (unpublished / draft / abandoned) | ref`.

### 6. WORKING LOOP
How the author runs the session: what they bring, what they ask first, how many options they want, when they ask for critique versus a draft, how they sign off. Short list with refs.
