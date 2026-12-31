#!/usr/bin/env python3
"""Rewrites branches the assembler says are out of range as  b<opposite> *+5 / jmp target.
   usage: farbranch.py  (runs make, patches, repeats until none are left)"""
import re, subprocess, sys
INV = dict(beq="bne", bne="beq", bcc="bcs", bcs="bcc", bmi="bpl", bpl="bmi", bvc="bvs", bvs="bvc")
args = sys.argv[1:]
for _ in range(20):
    out = subprocess.run(["make"] + args, capture_output=True, text=True); text = out.stdout + out.stderr
    errs = re.findall(r"^(src/\S+):(\d+): Error: Range error", text, re.M)
    if not errs:
        print(text[-1500:]); break
    byfile = {}
    for f, l in errs: byfile.setdefault(f, set()).add(int(l))
    for f, lines in byfile.items():
        src = open(f).read().split("\n")
        for l in sorted(lines, reverse=True):
            m = re.match(r"^(\S*\s+)(b\w\w)\s+(\S+)(.*)$", src[l - 1])
            if not m or m.group(2) not in INV: print("cannot fix", f, l, src[l - 1]); sys.exit(1)
            pre, op, tgt, rest = m.groups()
            ind = " " * len(pre) if not pre.strip() else pre
            src[l - 1:l] = [f"{pre}{INV[op]} *+5{rest}", f"    jmp {tgt}"]
        open(f, "w").write("\n".join(src))
    print("fixed", sum(len(v) for v in byfile.values()))
