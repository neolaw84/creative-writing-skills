#!/usr/bin/env python3
"""Cut verbatim sample bundles from the corpus by line range.

usage: build_samples.py <corpus_dir> <manifest.json> <samples_dir> [--source-prefix PREFIX]

manifest.json is a list of selected passages:
  {"id": "BA-01", "bundle": "action", "file": "novel.md", "from": 120, "to": 158,
   "title": "Short label", "registers": ["action", "technical"], "work": "Novel Title",
   "mode": "1st-person close", "pov": "Protagonist", "tags": ["action", "technical"],
   "focus": "Short scene focus"}
  - from/to are 1-based, inclusive line numbers in <corpus_dir>/<file>.
  - bundle names the output file (<bundle>.md); one bundle per register family.
  - mode, pov, tags, and focus are optional (falling back to registers and title).

Writes <samples_dir>/<bundle>.md with each passage wrapped in
  <!-- VERBATIM_START:ID --> ... <!-- VERBATIM_END:ID -->
plus <samples_dir>/README.md with a two-tier reading strategy, a bundle summary
table (~tokens), and a per-passage precision index (bundle-local L<from>-L<to>).
--source-prefix is the path written in each block's Source line (default
"data/previous-works"); it should resolve from the references folder.
Then run audit_samples.py to confirm ratio and verbatim fidelity.
Passages are cut by the script, never retyped.
"""
import sys, os, json, argparse
from collections import OrderedDict

def read_lines(path, cache={}):
    if path not in cache:
        text = open(path, "rb").read().decode("utf-8", "replace")
        cache[path] = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    return cache[path]

def estimate_tokens(text, raw_bytes):
    words = len(text.split())
    non_latin = sum(1 for c in text if ord(c) > 0x2FF) / max(len(text), 1)
    tok = max(raw_bytes * 0.25, words * 1.3)
    if non_latin > 0.3:
        tok = max(tok, raw_bytes / 3.0)
    return int(round(tok))

def md_cell(val):
    return str(val).replace("|", "\\|").replace("\n", " ").strip()

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("corpus_dir")
    ap.add_argument("manifest")
    ap.add_argument("samples_dir")
    ap.add_argument("--source-prefix", default="data/previous-works")
    a = ap.parse_args()

    items = json.load(open(a.manifest, encoding="utf-8"))
    bundles = OrderedDict()
    errors = []
    for it in items:
        path = os.path.join(a.corpus_dir, it["file"])
        if not os.path.isfile(path):
            errors.append(f"{it['id']}: missing file {it['file']}")
            continue
        lines = read_lines(path)
        lo, hi = int(it["from"]), int(it["to"])
        if lo < 1 or hi < lo or hi > len(lines):
            errors.append(f"{it['id']}: bad range {lo}-{hi} (file has {len(lines)} lines)")
            continue
        body = "\n".join(lines[lo - 1:hi]).strip("\n")
        it["_body"] = body
        it["_bytes"] = len(body.encode("utf-8"))
        it["_tokens"] = estimate_tokens(body, it["_bytes"])
        bundles.setdefault(it["bundle"], []).append(it)
    if errors:
        sys.exit("manifest errors:\n  " + "\n  ".join(errors))

    os.makedirs(a.samples_dir, exist_ok=True)
    total = 0
    total_tok = 0
    rows = []
    passage_rows = []
    for name, group in bundles.items():
        out = [f"# Verbatim samples: {name}\n",
               "> Passages are cut from the source by line range and not edited. "
               "Each block is wrapped in VERBATIM markers for the audit.\n",
               "---\n"]
        cur_line = sum(chunk.count("\n") + 1 for chunk in out) + 1
        regs, size, bundle_tok = set(), 0, 0
        for it in group:
            regs.update(it.get("registers", []))
            size += it["_bytes"]
            bundle_tok += it["_tokens"]
            block = [
                f"## {it['id']}: {it.get('title', '')}",
                f"- **Source**: `{a.source_prefix.rstrip('/') + '/' + it['file']}` (`L{it['from']}-L{it['to']}`)"
                + (f", {it['work']}" if it.get("work") else ""),
                f"- **Registers**: {', '.join(it.get('registers', []))}",
                f"- **Bytes**: {it['_bytes']} (~{it['_tokens']} tok)\n",
                f"<!-- VERBATIM_START:{it['id']} -->",
                it["_body"],
                f"<!-- VERBATIM_END:{it['id']} -->\n",
                "---\n",
            ]
            start_line = cur_line
            end_line = start_line + sum(chunk.count("\n") + 1 for chunk in block[:-1]) - 1
            # Exclude trailing blank line after VERBATIM_END
            end_line -= 1
            out.extend(block)
            cur_line += sum(chunk.count("\n") + 1 for chunk in block)

            mode_pov = " / ".join(x for x in (it.get("mode"), it.get("pov")) if x) or "-"
            tags = ", ".join(it.get("tags") or it.get("registers", [])) or "-"
            focus = it.get("focus") or it.get("title", "") or "-"
            passage_rows.append((
                it["id"], name, f"L{start_line}-L{end_line}",
                it["_bytes"], it["_tokens"], mode_pov, tags, focus,
            ))
        open(os.path.join(a.samples_dir, f"{name}.md"), "w", encoding="utf-8", newline="\n").write("\n".join(out))
        total += size
        total_tok += bundle_tok
        rows.append((name, sorted(regs), len(group), size, bundle_tok))

    readme = [
        "# Samples: routing & precision index\n",
        "## Reading strategy",
        "- **Routine chapters / scenes:** precision-read **2–3 mode/register-matched passages** from the Per-Passage Precision Index below using bundle-local `StartLine`/`EndLine` (`L<from>-L<to>`).",
        "- **Initial book / project calibration:** read **1 full bundle** matching the primary register.",
        "- **Exact unbundled scenes:** look up the passage in `../maps/` and read only that line range of `../data/previous-works/`.\n",
        "## Bundle summary\n",
        "| Bundle | Registers | Passages | Bytes | ~Tokens |",
        "|---|---|---:|---:|---:|",
    ]
    for name, regs, n, size, btok in rows:
        readme.append(f"| [{name}.md]({name}.md) | {md_cell(', '.join(regs))} | {n} | {size} | ~{btok} |")
    readme.extend([
        "\n## Per-passage precision index\n",
        "| ID | Bundle | Lines | Bytes | ~Tok | Mode & POV | Tags | Scene Focus |",
        "|---|---|---|---:|---:|---|---|---|",
    ])
    for pid, bname, lrange, pbytes, ptok, mode_pov, tags, focus in passage_rows:
        readme.append(
            f"| {md_cell(pid)} | [{bname}.md]({bname}.md) | `{lrange}` | {pbytes} | ~{ptok} "
            f"| {md_cell(mode_pov)} | {md_cell(tags)} | {md_cell(focus)} |"
        )
    readme.append(f"\nTotal verbatim bytes: {total} (~{total_tok} tokens). Ratio against the corpus is reported by `audit_samples.py` "
                  "(see the audit report, not this file).")
    open(os.path.join(a.samples_dir, "README.md"), "w", encoding="utf-8", newline="\n").write("\n".join(readme) + "\n")
    print(f"wrote {len(bundles)} bundles, {len(items)} passages, {total} bytes (~{total_tok} tokens) -> {a.samples_dir}")

main()
