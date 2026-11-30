---
name: transcribe-manga
description: >-
  Transadapts Japanese manga and Japanese storyboards into intermediate literary
  transcripts in batches of 2-8 pages based on model context window. Analyzes
  multi-page spreads, whole-page compositions, polyptychs, ballpark aspect ratios,
  and maps panel sizes to prose paragraph lengths to adapt manga/comics into
  novels, novelettes, or literature.
model-invocable: true
metadata:
  type: mode-shift
---

# Transcribe Manga

Transadapts sequential graphic art—specifically **Japanese manga** and **Japanese storyboards (*ekonte*)**—into rich, intermediate literary transcripts. This skill enables fiction writers and the creative workflow under `/creative-writing-muse` to study visual storytelling, assess medium-fitness, and translate comic/cinematic pacing into literature (novels, novelettes, short fiction).

## Muse Integration & Companion Skills

- Load `/token-budgeting` alongside this skill when processing full volumes or multi-chapter archives.
- Within `/creative-writing-muse` and `/story-workflow`, run `/transcribe-manga` as the upstream visual-extraction stage. Feed the resulting intermediate transcript into `/story-planning` (arc/chapter adaptation), `/training-wheel` (if the human author will draft the prose beat-by-beat), or `/story-workflow` drafting, and record settled adaptation canon via `/story-memory` (`kb-lead`).
- Resolve `<skill-dir>` in the commands below to the directory containing this `SKILL.md` (whether installed globally or in the workspace plugin tree).

---

## 1. Core Operating Principles

### A. Japanese Reading Direction (Manga & Storyboards)
- **Right to Left, Top to Bottom (RTL / TTB):** Manga panels and pages are read starting from the upper right, moving horizontally to the left, then descending down tier by tier to the bottom left.
- **Eye-Trace Continuity:** Panel layout directs the reader's eye diagonally down across the page. Follow this exact visual path when indexing panels.

### B. Whole-Page Composition First
Never evaluate panels in isolation. Always analyze the whole page before transcribing individual panels:
1. **Tier Architecture:** Identify whether the page is structured as a 3-tier, 4-tier, diagonal action split, or full-bleed splash.
2. **Polyptych Detection (Divided Images):** Look for continuous visual elements (a panoramic background, a long vehicle like a train, or a continuous character action) that span across multiple panels separated by gutters. Note how the artist uses these cuts for dramatic or comedic timing pauses.
3. **Emotional Center of Gravity:** Identify the visual climax of the page (usually the largest panel or the lower-left page-turn exit panel).

### C. Ballpark Aspect Ratios (No Tedious Decimals)
Do not waste computation or tokens calculating hyper-exact decimal aspect ratios. Use intuitive storyboard classifications:
- `~1:1` (Square / Balanced two-shot or medium shot)
- `~4:3` (Landscape / Standard TV or establishing shot)
- `~16:9` (Cinematic Widescreen / Wide panoramic establishing tier)
- `~3:4` or `~2:3` (Portrait / Character focus or vertical framing)
- `~1:2` or `~1:3` (Narrow Vertical Strip / Reaction beat, sliver, or sudden entrance)
- `~3:1` or `~2:1` (Wide Horizontal Strip / Panoramic horizon, impact band, or eye-line close-up)

### D. Panel-Size-to-Prose-Length Mapping Rule
The visual area a panel occupies directly reflects its narrative weight and pacing:
- **Splash / Full Page (70–100% of page):** Expansive, atmospheric multi-paragraph prose establishing mood, grand scale, major revelation, or climactic emotional apex.
- **Large Tier (30–50% of page):** Rich, full narrative paragraph capturing detailed environmental setting, character postures, facial nuance, and primary dialogue beats.
- **Medium Panel (15–25% of page):** Balanced, focused narrative paragraph carrying the conversation and immediate physical interaction.
- **Small / Beat Panel (5–15% of page):** Tight, punchy single-sentence beat or short paragraph capturing a fleeting glance, footstep, hesitation, sound cue, or comedic reaction.

### E. Exhaustive Transcription of Silent Beats & Sound Effects
- **Wordless Panels:** Every panel must be transcribed into narrative prose. Describe gaze shifts, pauses, atmospheric establishing shots, and unspoken tension.
- **Manga Onomatopoeia (*SFX*):** Transadapt sound effects (*gattan*, *doki-doki*, *bishi*, *clank*, *rumble*) into active sensory verbs and evocative prose rather than leaving raw untranslated strings.

### F. Context-Aware Batching & Incremental Appending
Do not process pages one by one. Process pages in dynamically sized batches of **2 to 8 pages** per iteration, calibrated to the active model's context window:

| Model Context Window | Recommended Batch Size | Operational Focus |
| :--- | :--- | :--- |
| **~256k tokens** | **2 pages** | Facing-page pairs / double-page spread (*mihiraki*) continuity without token pressure |
| **~500k – 1M tokens** | **4 – 6 pages** | Complete scene beats and micro-dialogue sequences |
| **1M – 2M+ tokens** | **up to 8 pages** | Full episodic chunks or complete multi-page action sequences |

Rules for batching:
1. **Facing-Page Alignment:** When batching 2 pages, align them as facing pairs (even/odd or tankōbon spreads) whenever possible to inspect cross-page spreads (*mihiraki*).
2. **Spread Continuity:** Identify visual elements spanning across the central gutter of facing pages before transcribing panels.
3. **Crash Resilience:** Append each completed batch of transcribed pages to the output transcript file immediately upon finishing the batch.
4. **No Greedy Lookahead (Anti-Pattern):** NEVER call `read_file` or inspect page images beyond the current active batch. A large context window must NOT be used to pre-read future pages. Complete and append the current batch to disk before touching the next batch.

---

## 2. Step-by-Step Workflow

```mermaid
flowchart TD
    A["Input Manga / Storyboard PDF or Images"] --> B["Step 1: Extract Pages & Filter Ads (extract_manga_pages.py)"]
    B --> B2["Step 1b: Pre-Flight Spread Calibration (Identify Standalone Covers/Intros & Anchor)"]
    B2 --> C["Determine Batch Size (2–8 pages based on Context Window)"]
    C --> D["Step 2: Generate Stitched RTL Centerfold Batch (concat_manga_spreads.py)"]
    D --> E["Step 3: Single-Turn Visual Inspection (Facing Spreads & Polyptychs)"]
    E --> F{"Cross-Page Spread or Polyptych?"}
    F -- Yes --> G["Document continuous artwork, gutters, and timing pauses"]
    F -- No --> H["Document standard tier layout & RTL reading vectors"]
    G --> I["Step 4: Panel Metadata Extraction (Per Page in Batch)"]
    H --> I
    I --> J["Step 5: Transadapt into Prose (Map size to paragraph length)"]
    J --> K["Step 6: Append Batch to Intermediate Transcript"]
    K --> L{"More Pages Remaining?"}
    L -- Yes --> C
    L -- No --> M["Final Review & Integration with Muse"]
```

### Step 1: Ingestion and Extraction
Run the reusable extraction script ([scripts/extract_manga_pages.py](./scripts/extract_manga_pages.py)) to convert raw PDF pages into clean, indexed images while stripping web browser wrappers, banner ads, and non-story artifacts:
```bash
python "<skill-dir>/scripts/extract_manga_pages.py" \
  --input "path/to/manga.pdf" \
  --output "extracted_pages/"
```

### Step 1b: Pre-Flight Spread Calibration Protocol
Manga PDFs come from varied sources (tankōbon scans, digital releases, magazine rips) and frequently contain **multiple standalone front-matter pages** before the regular facing-spread rhythm begins:
1. **Inspect Front-Matter (Pages 1 to 4):**
   - Look at the first few extracted images or manifest dimensions.
   - Identify standalone pages that should NOT be paired into a centerfold (e.g., front cover, copyright/colophon, blank inside covers, character intro sheets, or standalone title splash pages).
2. **Establish Facing-Page Spread Anchors:**
   - Determine which page begins the true two-page spread rhythm.
   - Note whether the first story page opens on the **Right** (standard Japanese tankōbon recto) or **Left** (verso).
   - Define your batch parameter: e.g., `--standalone-pages "1"` or `--standalone-pages "1,2"`.

### Step 2: Context-Aware Batch Size Selection & Concatenation

1. **Pick Batch Size Based on Model Context Window:**
   Do not guess batch size or default blindly. Select the batch size (2 to 8 pages) calibrated to the active model's context capacity:

   | Active Model Context Window | Recommended Batch Slice | Operational Scope & Stacking |
   | :--- | :--- | :--- |
   | **~200k – 256k tokens** | **2 pages** (or 1 standalone) | Single 2-page centerfold spread (`[Left \| Right]`) without token pressure |
   | **~500k – 1M tokens** | **4 – 6 pages** | 2 to 3 centerfolds stacked vertically (TTB); complete scene/dialogue beats |
   | **1M – 2M+ tokens** | **up to 8 pages** | Up to 4 centerfolds stacked vertically; full action sequences or chapters |

   *Rule:* Respect spread boundaries. When batching regular story pages, batch in even counts (e.g., 2, 4, 6, 8) aligned to facing-page spreads.

   **Exceptions & Edge Cases:**
   - **Terminal Odd Pages (Chapter End):** If the chapter has an odd number of remaining pages (e.g. 1, 3, or 5 pages left), the final batch will be an odd count. `concat_manga_spreads.py` automatically renders the trailing page cleanly as an unpaired page (`single_spread`) on its correct side.
   - **Mixed Batches (Standalone + Spreads):** If a batch spans across a standalone page (e.g., Page 1 Cover + Pages 2–3 Spread = 3 pages total), the gross batch count is odd, but the facing-spread sub-slice remains an even pair.
   - **Pre-Merged Double-Page Spreads (2-in-1 Landscape Scans):** In some digital releases, two-page spreads are already pre-stitched in the PDF as a single wide landscape image (aspect ratio $\ge 1.3$, e.g., 1800×1200 px). Count this single file as **2 narrative pages / 1 complete spread**, and pass it as a standalone page so it is not mistakenly paired side-by-side with an adjacent portrait page.
   - **Mid-Chapter Parity Shifts:** An interleaved single page (e.g., a mid-chapter 4-koma omake, character stat card, or intermission map) inverts the left/right parity for all subsequent pages. Include the mid-chapter page number in `--standalone-pages` (e.g., `--standalone-pages "1,15"`) to restore proper centerfold pairing for the rest of the chapter.

2. **Deterministic Batch Concatenation:**
   Rather than loading individual images across multiple slow network turns, run [scripts/concat_manga_spreads.py](./scripts/concat_manga_spreads.py) to stitch the selected batch slice into a single, high-efficiency composite image:
```bash
# Example for a 2-page centerfold spread (Pages 2 and 3):
python "<skill-dir>/scripts/concat_manga_spreads.py" \
  --input-dir "extracted_pages/" \
  --from 2 --to 3 \
  --output "extracted_pages/batch_p02_p03.png"

# Example for a 4-page batch (Pages 2 to 5 stacked vertically):
python "<skill-dir>/scripts/concat_manga_spreads.py" \
  --input-dir "extracted_pages/" \
  --from 2 --to 5 \
  --output "extracted_pages/batch_p02_p05.png"

# Example for standalone front-matter (Page 1):
python "<skill-dir>/scripts/concat_manga_spreads.py" \
  --input-dir "extracted_pages/" \
  --from 1 --to 1 \
  --standalone-pages "1" \
  --output "extracted_pages/batch_p01.png"
```

3. **Strict Anti-Lookahead Constraint:**
   Do NOT pre-read, concatenate, or inspect pages beyond the current active batch boundary. Finish, transcribe, and append the current batch to disk before touching the next slice.

### Step 3: Single-Turn Visual Inspection & Macro Continuity
Call `read_file` **once** on the generated batch composite:
1. **Japanese RTL Centerfold Orientation:**
   - For facing spreads, the script places the right page on the right (`PAGE X [RIGHT / 1st]`) and the left page on the left (`PAGE X+1 [LEFT / 2nd]`). Read the right page first, then proceed across the center gutter to the left page.
2. **Multi-Spread Vertical Stacking (TTB):**
   - When batch size $> 2$, spreads are stacked vertically in top-to-bottom order (Row 1: Spread 1, Row 2: Spread 2).
3. **Spread Continuity & Polyptychs:**
   - Check if background art, horizon lines, or large vehicles seamlessly cross the center gutter divider between facing pages.
4. Refer to [page_composition_and_polyptychs.md](./references/page_composition_and_polyptychs.md) for deep-dive examples.

### Step 4: Panel Metadata Extraction (Per Page in Batch)
For each page in the batch, iterate through its panels in RTL/TTB order:
- **Panel Size:** Small, Medium, Large, or Full Splash (with ballpark area percentage).
- **Aspect Ratio:** Ballpark ratio (`~1:1`, `~4:3`, `~16:9`, `~2:3`, `~1:2`).
- **Standard Grid Division:** e.g., 1/3 Upper Tier, Middle Tier Split, Bottom Tier Strip.
- **Multi-panel Division:** Explicitly note if part of a split panel, polyptych, or reaction sequence.
- **Orientation & Composition:** Camera angle (low/high angle, Dutch tilt, eye-level), framing (extreme close-up, medium shot, wide shot), character staging, speedlines, and lighting/screentone.

### Step 5: Transadapt into Literary Prose
Using the guidelines in [visual_to_prose_mapping.md](./references/visual_to_prose_mapping.md) for each page in the batch:
- Scale paragraph length strictly by panel size.
- Incorporate dialogue bubbles, thought bubbles, and narrative captions.
- Transmute visual comic tropes (chibi simplifications, anger veins, sweat drops) into prose character expressions and internal states.
- Fully transadapt silent action and establishing beats.

### Step 6: Append Batch to Intermediate Transcript
Append all transcribed pages in the current batch into the destination intermediate transcript following [intermediate_transcript_template.md](./assets/intermediate_transcript_template.md).
*CRITICAL:* You must write/append the finished batch to disk BEFORE picking or concatenating the next batch slice.

---

## 3. Directory Resources

- **Helper Scripts:**
  - [concat_manga_spreads.py](./scripts/concat_manga_spreads.py): Deterministic RTL centerfold stitching and multi-spread TTB stacking helper.
  - [extract_manga_pages.py](./scripts/extract_manga_pages.py): Automated PDF page extractor and ad banner filter.
  - [analyze_manga_layout.py](./scripts/analyze_manga_layout.py): Computer vision layout analysis helper.
- **Reference Guides:**
  - [visual_to_prose_mapping.md](./references/visual_to_prose_mapping.md): Comprehensive rules for translating visual manga tropes and storyboard cuts into literature.
  - [page_composition_and_polyptychs.md](./references/page_composition_and_polyptychs.md): Whole-page architecture, eye trace, and polyptych analysis.
- **Assets & Templates:**
  - [intermediate_transcript_template.md](./assets/intermediate_transcript_template.md): Standard Markdown schema for intermediate transcripts.

