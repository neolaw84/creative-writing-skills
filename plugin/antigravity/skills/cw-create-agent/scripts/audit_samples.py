#!/usr/bin/env python3
"""Audit verbatim samples.

usage: audit_samples.py <corpus_dir> <samples_dir>

Samples files wrap each passage in
  <!-- VERBATIM_START:ID --> ... <!-- VERBATIM_END:ID -->
Checks: (1) every block occurs verbatim in some corpus file (line endings and
trailing spaces normalised); (2) prints sample/corpus byte ratio.
Exit code 1 if any block is not found.
"""
import sys, os, re

def norm(s):
    s = s.replace("\r\n", "\n").replace("\r", "\n")
    return "\n".join(l.rstrip() for l in s.split("\n")).strip()

def read_corpus(d):
    docs, total = {}, 0
    for root, _, files in os.walk(d):
        for f in files:
            if f.lower().endswith((".md", ".txt")):
                p = os.path.join(root, f)
                b = open(p, "rb").read()
                total += len(b)
                docs[p] = norm(b.decode("utf-8", "replace"))
    return docs, total

def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    corpus, samples = sys.argv[1:]
    docs, corpus_bytes = read_corpus(corpus)
    pat = re.compile(r"<!-- VERBATIM_START:(\S+) -->(.*?)<!-- VERBATIM_END:\1 -->", re.S)
    sample_bytes, blocks, bad = 0, 0, []
    for root, _, files in os.walk(samples):
        for f in files:
            if not f.endswith(".md") or f.lower() == "readme.md":
                continue
            text = open(os.path.join(root, f), "rb").read().decode("utf-8", "replace")
            for m in pat.finditer(text):
                blocks += 1
                body = norm(m.group(2))
                sample_bytes += len(body.encode("utf-8"))
                if not any(body in d for d in docs.values()):
                    bad.append(f"{f}:{m.group(1)}")
    ratio = 100 * sample_bytes / max(corpus_bytes, 1)
    print(f"corpus_bytes={corpus_bytes} sample_bytes={sample_bytes} blocks={blocks} ratio={ratio:.2f}%")
    print("Targets: Green>=30%  Yellow 20-30%  Red 10-15%")
    if bad:
        print("NOT VERBATIM / NOT FOUND:", *bad, sep="\n  ")
        sys.exit(1)
    print("all blocks verified verbatim")

main()
