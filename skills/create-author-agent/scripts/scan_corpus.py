#!/usr/bin/env python3
"""Scan an author corpus: sizes, token estimate, zone, chunk plan.

usage: scan_corpus.py <corpus_dir> [<process_dir> ...]
Token estimate: max(bytes*0.25, words*1.3) for Latin-ish text; for non-Latin
scripts (multi-byte UTF-8) bytes/3 chars-per-token is closer, so we report both
and use the larger for the zone.
"""
import sys, os

def zone(tokens):
    return "Green" if tokens <= 128_000 else "Yellow" if tokens <= 512_000 else "Red"

def scan(path):
    rows = []
    for root, _, files in os.walk(path):
        for f in sorted(files):
            if not f.lower().endswith((".md", ".txt", ".docx.txt")):
                continue
            p = os.path.join(root, f)
            data = open(p, "rb").read()
            text = data.decode("utf-8", "replace")
            words = len(text.split())
            lines = text.count("\n") + 1
            non_latin = sum(1 for c in text if ord(c) > 0x2FF) / max(len(text), 1)
            tok = max(len(data) * 0.25, words * 1.3)
            if non_latin > 0.3:
                tok = max(tok, len(data) / 3.0)
            rows.append((p, len(data), words, lines, int(tok), non_latin))
    return rows

def main():
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    total_b = total_t = 0
    for d in sys.argv[1:]:
        rows = scan(d)
        print(f"\n== {d}")
        sub_b = 0
        print(f"{'file':60} {'bytes':>9} {'words':>8} {'lines':>7} {'~tokens':>9}  script")
        for p, b, w, l, t, nl in rows:
            name = os.path.relpath(p, d)
            print(f"{name[:60]:60} {b:9} {w:8} {l:7} {t:9}  {'non-Latin' if nl > 0.3 else 'Latin'}")
            total_b += b; total_t += t; sub_b += b
            if w > 10_000:
                print(f"    -> map in ~{-(-w // 10_000)} chunks of <=10,000 words (cut at chapter/scene breaks)")
        print(f"subtotal bytes={sub_b}  (sample quota base is the published-works folder only)")
    print(f"\nTOTAL bytes={total_b} ~tokens={total_t} zone={zone(total_t)}")
    print("Sample targets (verbatim share of raw bytes): Green>=30%  Yellow 20-30%  Red 10-15%")

main()
