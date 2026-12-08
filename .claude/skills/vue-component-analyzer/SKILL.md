---
name: vue-component-analyzer
description: Analyze Vue 3 single-file components and produce a prioritized, evidence-backed report of performance and code-reuse improvements, without changing any code. Focuses on reactivity and rendering problems (work done on every render, computed vs method vs watcher misuse, v-for keys, deep watchers, leaks, serial requests) and on duplicated logic or styles that should become a shared component, composable or util. Use this skill whenever the user asks to review, audit, profile, analyze or optimize Vue components, asks why a Vue page feels slow or re-renders too much, wants to find duplicated code across views, or asks for refactoring suggestions on a Vue 3 codebase, even if they never say "performance" or "reuse".
---

# Vue component analyzer

Read a Vue 3 codebase and report what is worth fixing for performance and reuse, ranked by payoff, with the file and line behind every claim. This skill is report-only: it never edits code. A reviewer can only act on a report they trust, and one wrong "fix this" costs more credibility than ten correct ones earn, so every finding has to survive a look at the surrounding code.

## Workflow

### 1. Scope
Take the target from the user (a file, a view, or the whole `src/`). If none is given, use the whole `src/` of the frontend. Check `CLAUDE.md` and the README for project rules that shape what counts as a problem (for example "custom SVG charts", "no UI library"); do not recommend adding a dependency the project has deliberately avoided.

### 2. Run the scanner for candidates
```bash
python3 -I <skill-dir>/scripts/scan.py <target-dir>
```
It lists candidate findings by regex: oversized components, bad `v-for` keys, template function calls, inline pipelines, deep watchers, cleanup gaps, debug logs, duplicated function names and CSS selectors across components. These are leads, not conclusions. It cannot tell a cheap formatter from an expensive computation, or a dependent request from an independent one.

### 3. Read before you judge
Open the code around each candidate and the components with the most candidates. Decide for each one:
- **Real and worth reporting**, **real but trivial** (batch these into one line), or **false positive** (drop it silently).
- Weigh by how often it runs and how much data it touches. A function called per row of a 250-row table matters; the same call in a page header does not. Estimate with the actual data sizes in the project where you can find them.

Then look for what regexes miss, using `references/checks.md`: computed properties that could be derived instead of watched, state that is copied instead of derived, data-fetching mixed into presentational components, props passed through several layers, and the same markup repeated across views.

### 4. Look for reuse
Group duplicates by what they would become: a shared component (repeated markup), a composable (repeated reactive logic such as fetch, filter and loading state), a util (pure formatting or math), or a shared stylesheet rule. Only recommend extraction when the copies are really the same thing; two functions with the same name that differ in behavior are a naming problem, not a reuse opportunity. Prefer the project's existing homes for shared code (for example `composables/`, `utils/`) over inventing new ones.

### 5. Report
Use this structure, kept short enough to read in one sitting:

```
## Summary
One or two sentences: overall health, the single most valuable change.

## Findings (highest payoff first)
### 1. <short title>   [impact: high|medium|low] [effort: small|medium|large]
- Where: path:line (and other occurrences)
- Problem: what happens and when (for example "re-sorts 250 orders on every filter change")
- Why it matters: the concrete cost, with numbers if known
- Suggested change: the smallest fix, with a short code sketch only when it clarifies

## Quick wins
One line each for trivial items (debug logs, missing keys).

## Checked and fine
What you looked at and found acceptable, so the reader knows the coverage.

## Not verified
Anything that needs profiling in the browser or a decision from the owner.
```

Rank by impact first, then by lowest effort. Do not pad the report with every scanner hit; a list of 60 equal-weight items hides the three that matter.

## Principles

- **Measure or reason, do not guess.** Say what runs how often. If a claim needs a profiler (for example "this causes jank"), put it under "Not verified" and say how to check it with Vue devtools or the browser performance tab.
- **Smallest change that fixes it.** Prefer a `computed` over a new abstraction, and a key fix over a rewrite.
- **Do not trade correctness for speed.** Never suggest `v-once`, `v-memo`, `shallowRef` or `markRaw` without stating the condition that makes it safe.
- **Respect the project's rules.** If it requires delegating `.vue` edits to a subagent, say in the report that applying the suggestions should go through it.
- **Stay in scope.** Report style, accessibility or correctness bugs you notice only in a short "Also noticed" line; they are not the point of this skill.
