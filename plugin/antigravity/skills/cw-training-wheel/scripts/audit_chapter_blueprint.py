#!/usr/bin/env python3
"""
audit_chapter_blueprint.py
Validates a training-wheel chapter blueprint for structural completeness,
pillar adherence, word budget math, and de-AI compliance.
"""

import sys
import re
import argparse
from pathlib import Path

REQUIRED_PILLARS = [
    (r"1\.\s*Storytelling Purpose", "Pillar 1: Storytelling Purpose"),
    (r"2\.\s*Information Management", "Pillar 2: Information Management"),
    (r"3\.\s*Word Choices", "Pillar 3: Word Choices / Prose Rhythm"),
    (r"4\.\s*Target Scope", "Pillar 4: Target Scope & Length"),
    (r"5\.\s*Craft Directives", "Pillar 5: Craft Directives & Author Alerts")
]

COMMON_AI_CLICHES = [
    r"it wasn't .*, it was",
    r"much like the rest of humanity",
    r"a testament to",
    r"couldn't help but",
    r"dance of",
    r"symphony of",
    r"shiver down (his|her|their) spine"
]

def audit_blueprint(file_path: Path):
    if not file_path.exists():
        print(f"[-] Error: File not found: {file_path}")
        sys.exit(1)

    content = file_path.read_text(encoding="utf-8")
    lines = content.splitlines()

    print(f"[+] Auditing Chapter Blueprint: {file_path.name}")
    print(f"    Total lines: {len(lines)} | File size: {len(content)} bytes\n")

    # 1. Parse Beats
    beat_headers = list(re.finditer(r"^###\s+Beat\s+([0-9A-Za-z\.]+):?\s*(.*)$", content, re.MULTILINE))
    if not beat_headers:
        print("[-] FAIL: No beats found matching format '### Beat X.Y: Title'")
        sys.exit(1)

    print(f"[+] Detected {len(beat_headers)} beats:")

    total_min_words = 0
    total_max_words = 0
    issues = []

    for i, match in enumerate(beat_headers):
        beat_id = match.group(1)
        beat_title = match.group(2).strip()
        start_pos = match.start()
        end_pos = beat_headers[i + 1].start() if i + 1 < len(beat_headers) else len(content)
        beat_text = content[start_pos:end_pos]

        print(f"    - Beat {beat_id}: {beat_title}")

        # Check the 5 pillars
        for pattern, name in REQUIRED_PILLARS:
            if not re.search(pattern, beat_text, re.IGNORECASE):
                issues.append(f"Beat {beat_id} is missing '{name}'")

        # Extract word count
        wc_match = re.search(r"Word Count\*?:\s*(\d+)\s*[–-]\s*(\d+)", beat_text)
        if wc_match:
            min_w, max_w = int(wc_match.group(1)), int(wc_match.group(2))
            total_min_words += min_w
            total_max_words += max_w
        else:
            issues.append(f"Beat {beat_id} missing parseable word count range (e.g. '220 – 260 words')")

    # 2. Check Summary Table
    if "| Beat |" in content and "| :---" in content:
        print("\n[+] Summary table detected.")
    else:
        issues.append("Missing Chapter Summary & Word Budget table.")

    # 3. Check for unintended AI cliches inside blueprint guidelines
    print("\n[+] Scanning for synthetic rhetorical cliches in craft directives...")
    cliche_hits = 0
    for pattern in COMMON_AI_CLICHES:
        matches = list(re.finditer(pattern, content, re.IGNORECASE))
        for m in matches:
            # Check context: if it's explicitly under De-AI Red Lines, it's a rule/warning (valid)
            line_idx = content[:m.start()].count("\n")
            line_text = lines[line_idx].strip()
            if "De-AI" in line_text or "Cut" in line_text or "Avoid" in line_text or "Strip" in line_text or "ban" in line_text:
                continue
            issues.append(f"Potential unflagged AI cliché on line {line_idx + 1}: '{m.group(0)}'")
            cliche_hits += 1

    if cliche_hits == 0:
        print("    [+] Zero unflagged synthetic cliches detected.")

    # Report word budget
    print(f"\n[+] Cumulative Blueprint Word Budget: {total_min_words:,} – {total_max_words:,} words across {len(beat_headers)} beats.")

    # Results
    if issues:
        print("\n[!] AUDIT WARNINGS / ISSUES FOUND:")
        for issue in issues:
            print(f"    - {issue}")
        return False
    else:
        print("\n[OK] PASSED: Chapter blueprint meets all 5 pillars, structural standards, and word budget checks.")
        return True

def main():
    parser = argparse.ArgumentParser(description="Audit a training-wheel chapter blueprint.")
    parser.add_argument("file", type=Path, help="Path to the chapter blueprint markdown file")
    args = parser.parse_args()

    success = audit_blueprint(args.file)
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
