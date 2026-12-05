#!/usr/bin/env python3
"""Apps Script Rhino -> V8 migration auditor and auto-fixer.

Scans .gs/.js files for the known Rhino-only patterns Google lists in its
V8 migration guide, reports each one with file:line and a fix, and can apply
the safe automatic rewrites.

Usage:
    python v8_audit.py path/to/project            # report only
    python v8_audit.py path/to/project --fix      # write fixed copies to *_v8/ folder
"""
from __future__ import annotations

import argparse
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Rule:
    name: str
    pattern: re.Pattern
    advice: str
    fix: callable | None = None  # function(match_line) -> new_line


def fix_for_each(line: str) -> str:
    # for each (var x in arr) -> for (var x of arr)
    return re.sub(r"for\s+each\s*\(\s*(var|let|const)?\s*(\w+)\s+in\s+", lambda m: f"for ({m.group(1) or 'const'} {m.group(2)} of ", line)


def fix_conditional_catch(line: str) -> str:
    return line  # needs manual restructuring; reported only


def fix_date_getyear(line: str) -> str:
    return re.sub(r"\.getYear\(\)", ".getFullYear()", line)


def fix_tolocale(line: str) -> str:
    return line


RULES = [
    Rule("for each...in", re.compile(r"\bfor\s+each\s*\("),
         "Rhino-only syntax. Use for...of (arrays) or Object.values(). Auto-fixable.", fix_for_each),
    Rule("conditional catch", re.compile(r"catch\s*\(\s*\w+\s+if\b"),
         "catch (e if cond) is not valid in V8. Use catch (e) { if (cond) {...} else { throw e; } }."),
    Rule("Date.getYear()", re.compile(r"\.getYear\(\)"),
         "getYear() returns year-1900 in V8 (Rhino returned the full year for 2000+). Use getFullYear(). Auto-fixable.", fix_date_getyear),
    Rule("__iterator__ / Iterator()", re.compile(r"__iterator__|\bnew\s+Iterator\(|\bIterator\("),
         "Rhino iterator protocol. Replace with Symbol.iterator or plain loops."),
    Rule("XML literal / E4X", re.compile(r"<\w+>\s*\{|\bnew\s+XML\(|\bXMLList\b"),
         "E4X XML is gone in V8. Use XmlService."),
    Rule("__defineGetter__/__defineSetter__", re.compile(r"__define[GS]etter__|__lookup[GS]etter__"),
         "Deprecated. Use Object.defineProperty() with get/set."),
    Rule("reserved word as identifier", re.compile(r"\b(var|let|const)\s+(class|enum|let|static|yield|await|implements|package|protected|interface|private|public)\b"),
         "These are reserved in V8. Rename the variable."),
    Rule("const in loops redeclared", re.compile(r"for\s*\(\s*const\s+\w+\s*=\s*[^;]+;[^;]+;\s*\w+\s*(\+\+|--|\+=)"),
         "const loop counters throw in V8. Use let."),
    Rule("Date parsing of non-ISO strings", re.compile(r"new\s+Date\(\s*['\"][^'\"]*\d{1,2}/\d{1,2}/\d{2,4}[^'\"]*['\"]\s*\)"),
         "V8 parses date strings differently. Build dates with new Date(y, m-1, d) or Utilities.parseDate()."),
    Rule("toLocaleDateString/Number formatting", re.compile(r"\.toLocale(Date|Time)?String\(\)"),
         "Output format can differ in V8. Use Utilities.formatDate(date, tz, pattern) for stable output."),
    Rule("Logger is fine, console preferred", re.compile(r"\bLogger\.log\("),
         "Works in V8, but console.log() gives structured Cloud Logging. Optional."),
    Rule("library/global function hoisting across files", re.compile(r"^\s*var\s+\w+\s*=\s*\w+\(\)\s*;\s*$"),
         "V8 loads files in order; a global that calls a function from a later file may run before it exists. Move into a function or lazy-init."),
]


def audit_file(path: Path, apply_fix: bool) -> tuple[list[str], str]:
    findings: list[str] = []
    out_lines = []
    for i, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        new = line
        for r in RULES:
            if r.pattern.search(line):
                findings.append(f"{path.name}:{i}: [{r.name}] {r.advice}\n    {line.strip()}")
                if apply_fix and r.fix:
                    new = r.fix(new)
        out_lines.append(new)
    return findings, "\n".join(out_lines) + "\n"


def main(argv=None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("project")
    ap.add_argument("--fix", action="store_true")
    a = ap.parse_args(argv)
    root = Path(a.project)
    files = sorted(p for p in root.rglob("*") if p.suffix in {".gs", ".js"} and "_v8" not in p.parts[-2])
    out_dir = root.parent / (root.name + "_v8")
    if a.fix:
        shutil.rmtree(out_dir, ignore_errors=True)
        out_dir.mkdir(parents=True)
    total = 0
    for f in files:
        findings, fixed = audit_file(f, a.fix)
        total += len(findings)
        for line in findings:
            print(line)
        if a.fix:
            (out_dir / f.name).write_text(fixed, encoding="utf-8")
    print(f"\n{total} issue(s) in {len(files)} file(s).", "Fixed copies in " + str(out_dir) if a.fix else "")
    print('Remember to set "runtimeVersion": "V8" in appsscript.json.')
    return 0


if __name__ == "__main__":
    sys.exit(main())
