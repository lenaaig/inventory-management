#!/usr/bin/env python3
"""
Cheap, deterministic first pass over Vue single-file components.

It finds *candidates* with regexes; it does not understand the code. Every hit still has to be
read in context before it goes into a report (a method call in a template is fine for a one-off
formatter and a problem inside a 250-row table). Standard library only.

Usage: python3 scan.py [DIR ...]      (default: client/src)
Output: one line per finding, "path:line  [check-id]  message", then a summary per check.
"""
import re
import sys
from collections import defaultdict
from pathlib import Path

# Template helpers that are cheap or framework-provided; calling them per render is not a finding.
IGNORED_CALLS = {"t", "$t", "$emit", "emit", "Math", "String", "Number", "Boolean", "parseInt", "parseFloat"}
BLOCK = re.compile(r"<(template|script|style)\b[^>]*>(.*?)</\1>", re.S)
FILE_LINES_LIMIT = 400


def split_blocks(text):
    """Return {block_name: (first_line_number, content)} for the top-level SFC blocks.

    The template block is matched greedily up to the LAST </template> because templates nest
    <template v-if> tags; a lazy match would stop at the first inner closing tag.
    """
    blocks = {}
    m = re.search(r"<template\b[^>]*>(.*)</template>", text, re.S)
    if m:
        blocks["template"] = (text[: m.start(1)].count("\n") + 1, m.group(1))
    for name in ("script", "style"):
        for m in re.finditer(rf"<{name}\b[^>]*>(.*?)</{name}>", text, re.S):
            blocks.setdefault(name, (text[: m.start(1)].count("\n") + 1, m.group(1)))
    return blocks


def line_of(start, content, offset):
    return start + content[:offset].count("\n")


def scan_file(path, findings, style_selectors, fn_defs):
    text = path.read_text(encoding="utf-8")
    blocks = split_blocks(text)
    total_lines = text.count("\n") + 1

    def add(line, check, msg):
        findings.append((str(path), line, check, msg))

    if total_lines > FILE_LINES_LIMIT:
        parts = ", ".join(f"{k} {v[1].count(chr(10))}" for k, v in blocks.items())
        add(1, "size", f"{total_lines} lines ({parts}); look for sub-components or composables to extract")

    if "template" in blocks:
        start, tpl = blocks["template"]

        # v-for without a key, or keyed by the loop index
        for m in re.finditer(r"<[\w-]+\b[^>]*\bv-for=\"([^\"]+)\"[^>]*>", tpl):
            tag, expr = m.group(0), m.group(1)
            line = line_of(start, tpl, m.start())
            key = re.search(r":key=\"([^\"]+)\"", tag)
            if not key:
                add(line, "v-for-key", f"v-for=\"{expr}\" has no :key")
                continue
            idx = re.match(r"\s*\(\s*\w+\s*,\s*(\w+)\s*\)", expr)
            if idx and key.group(1).strip() == idx.group(1):
                add(line, "v-for-key", f"v-for=\"{expr}\" is keyed by its index; use a stable id")
            # v-if on the same element as v-for: v-if runs first in Vue 3 and cannot see the loop variable
            if re.search(r"\bv-if=", tag):
                add(line, "v-if-with-v-for", "v-if on the same element as v-for; filter in a computed instead")

        # function calls in interpolations and bindings: re-run on every render of this component
        calls = defaultdict(list)
        for m in re.finditer(r"(?:\{\{|:[\w.-]+=\")([^}\"]*)", tpl):
            for c in re.finditer(r"(?<![\w.$])([A-Za-z_$][\w$]*)\(", m.group(1)):
                if c.group(1) not in IGNORED_CALLS:
                    calls[c.group(1)].append(line_of(start, tpl, m.start()))
        for name, lines in calls.items():
            if len(lines) >= 3:
                add(lines[0], "template-call",
                    f"{name}() is called {len(lines)} times in the template (lines {', '.join(map(str, lines[:5]))}"
                    f"{'...' if len(lines) > 5 else ''}); it re-runs on every render, so check it is cheap or move it to a computed")

        # array pipelines written inline in the template
        for m in re.finditer(r"\.(sort|filter|reduce|map)\(", tpl):
            add(line_of(start, tpl, m.start()), "template-pipeline",
                f".{m.group(1)}() inside the template runs on every render; use a computed property")

        # Inline object literals passed as props to *components* get a new identity every render, which
        # forces the child to update. Native elements (div, span...) and :style/:class bindings are
        # ignored: they are patched in place and are not a cost worth reporting.
        for m in re.finditer(r"<([A-Z][\w]*|[a-z]+-[\w-]+)\b[^>]*?\s:(?!style\b|class\b)([\w-]+)=\"\{[^}]*\}\"", tpl):
            add(line_of(start, tpl, m.start()), "inline-object",
                f"inline object literal passed as :{m.group(2)} to <{m.group(1)}> is a new object every render")

    if "script" in blocks:
        start, src = blocks["script"]

        for m in re.finditer(r"deep:\s*true", src):
            add(line_of(start, src, m.start()), "deep-watch", "deep watcher traverses the whole object on every change; watch a narrower source")

        has_cleanup = bool(re.search(r"onUnmounted|onBeforeUnmount|beforeUnmount|unmounted", src))
        for m in re.finditer(r"setInterval\(|addEventListener\(", src):
            if not has_cleanup:
                add(line_of(start, src, m.start()), "leak",
                    f"{m.group(0)[:-1]} with no unmount hook in this file; confirm it is cleaned up")

        for m in re.finditer(r"console\.(log|debug)\(", src):
            add(line_of(start, src, m.start()), "debug-log", "console." + m.group(1) + " left in the component")

        # sequential awaits that could run in parallel
        # Only reads are flagged: a write followed by a refetch (place order, then reload) is a real dependency.
        awaits = [m.start() for m in re.finditer(r"\bawait\s+(?:[\w.]*\.)?(?:get|fetch|load)\w*\(", src)]
        for a, b in zip(awaits, awaits[1:]):
            between = src[a:b]
            if between.count("\n") <= 2 and "if" not in between and "=>" not in between:
                add(line_of(start, src, a), "serial-await", "back-to-back awaited requests; Promise.all if they are independent")

        for m in re.finditer(r"^\s*(?:const|function|async function)\s+(\w+)\s*(?:=\s*(?:async\s*)?\(|\()", src, re.M):
            fn_defs[m.group(1)].append((str(path), line_of(start, src, m.start())))

    if "style" in blocks:
        start, css = blocks["style"]
        for m in re.finditer(r"(^|\})\s*([.#][\w-]+(?:\s*[.#:>][\w-]+)*)\s*\{", css):
            style_selectors[m.group(2).strip()].append((str(path), line_of(start, css, m.start(2))))


def main():
    roots = [Path(a) for a in sys.argv[1:]] or [Path("client/src")]
    files = sorted(p for r in roots for p in (r.rglob("*.vue") if r.is_dir() else [r]))
    if not files:
        print("no .vue files found under", ", ".join(map(str, roots)))
        return 1

    findings, style_selectors, fn_defs = [], defaultdict(list), defaultdict(list)
    for f in files:
        scan_file(f, findings, style_selectors, fn_defs)

    # Cross-file duplication: same function name or same CSS selector defined in several components
    skip_fn = {"setup", "mounted", "created", "data", "render", "init", "load", "close", "open", "toggle"}
    for name, locs in fn_defs.items():
        paths = {p for p, _ in locs}
        if len(paths) >= 3 and name not in skip_fn and not name.startswith("on"):
            where = ", ".join(f"{Path(p).name}:{ln}" for p, ln in locs[:6])
            findings.append((locs[0][0], locs[0][1], "dup-function", f"{name}() is defined in {len(paths)} components ({where}); extract to a util or composable"))
    for sel, locs in style_selectors.items():
        paths = {p for p, _ in locs}
        if len(paths) >= 3:
            where = ", ".join(f"{Path(p).name}:{ln}" for p, ln in locs[:6])
            findings.append((locs[0][0], locs[0][1], "dup-style", f"{sel} is styled in {len(paths)} components ({where}); move to a shared stylesheet"))

    findings.sort(key=lambda f: (f[0], f[1]))
    for path, line, check, msg in findings:
        print(f"{path}:{line}  [{check}]  {msg}")

    counts = defaultdict(int)
    for _, _, check, _ in findings:
        counts[check] += 1
    print(f"\nscanned {len(files)} components, {len(findings)} candidate findings")
    for check, n in sorted(counts.items(), key=lambda kv: -kv[1]):
        print(f"  {check}: {n}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
