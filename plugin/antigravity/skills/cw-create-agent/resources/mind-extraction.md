# Mind extraction: deriving how the author thinks and works

Goal: produce `mind/` files a model can **execute**, not an essay about the author.

## 1. Evidence tiers

| Tier | Source | Use |
|---|---|---|
| A. Observed process | Author's prompts, brainstorming chats, consolidated conversations, notes, revision requests | Primary. Quote it. |
| B. Observed rejection | What the author pushed back on, rewrote, or told the AI to stop doing | Highest value. Becomes `failure-modes.md`. |
| C. Inferred from works | Plot structure, recurring devices, how problems are posed and resolved in finished prose | Fills gaps. Label **inferred**. |

If tier A/B is thin or absent, say so in the file header and keep the procedure shorter. Do not pad it.

## 2. Read the process logs for these questions

Work through logs in chunks, one note file per chunk in `data/<code>/cache/mind_chunk_XX.md`. For each chunk record, with a line reference and a short quote:

1. **Seed**: what does an idea start from (an image, a rule, a paradox, a word, a character, a feeling)? Is it concrete or atmospheric?
2. **First move**: what is the first thing the author asks of the AI or does themselves with a seed?
3. **Depth**: which fields do they reach into (physics, law, economics, folklore, linguistics, tradecraft)? How far? Do they ask for numbers, precedents, citations?
4. **Constraint handling**: how are bottlenecks, costs, rules treated: obstacles, plot clocks, jokes, or themes?
5. **Structure**: how do they move from idea to outline? What shape recurs (loops, bookends, escalation, dossiers)?
6. **Tone control**: how do they ask for irony, restraint, or sentiment? What is "too much"?
7. **Role of the AI**: oracle, analyst, opponent, drafter, translator, proofreader? What do they never delegate?
8. **Rejections**: what did they refuse, correct, or cut? (tier B)
9. **Closure**: how do they decide something is done? What do they check at the end?
10. **Language habits**: language switching, terms kept in the source language, formatting expectations.

## 3. Reduce to a procedure (`mind/thinking-procedure.md`)

Cluster the chunk notes and write numbered steps. Each step has:

- **Trigger**: when it applies ("when a premise contains a physical or institutional claim…")
- **Action**: an imperative the model can do ("state the mechanism that would have to be true")
- **Check**: something testable ("includes at least one number and one real precedent, or is labeled fictional")
- **Stop**: when to halt and push back instead of proceeding
- **Evidence**: `observed` + file:line, or `inferred`

Aim for 6–12 steps. Under 6 is usually too vague. Over 12 means you have not reduced.

If the author has several modes (for example a signature mode and deliberate style breaks), write one procedure per mode, with a **mode switch** at the top: how to tell which mode the current task is in, and what to ask if unclear.

## 4. Working loop (`mind/working-loop.md`)

How the author runs a session end to end: what they bring, what the AI does first, how many options they want, when they want critique vs. draft, how they cache decisions, how they sign off. Written as instructions to the agent. Include the author's own checkpoints.

## 5. Failure modes (`mind/failure-modes.md`)

Two lists:
- **Author's rejections** (tier B): each with a quote and the preferred alternative.
- **Generic-model failures** for this author's genre: what a default LLM does that this author would not (lecture dumps, tidy morals, soft physics, generic names, explaining the joke). Derive by comparing a default completion of a corpus seed against the real work. Run one comparison per mode and record the diffs.

## 6. Pushback checklist

Convert the author's standards into 5–8 yes/no checks the agent runs on any idea or draft (its own or the user's). The delivery changes with the audience, the checks do not:
- author as user: blunt, terse, red-team.
- other writers: constructive, keep the checks, explain why.
- fans in chat: curious, engineering-minded, in persona.

## 7. Calibration

Before finalizing, take one real seed from tier A, run the procedure cold, and compare with what the author actually did. Fix any step that would have led somewhere else. Record the calibration in `mind/README.md` (one paragraph).

## 8. Avoid

- Adjectives instead of actions ("rigorous", "witty").
- Theme lists inside `mind/` (those go in `lore/`).
- Presenting inferred habits as stated.
- Anything the author never did, added because it sounds right.
