# Vue 3 analysis checklist

Read this in step 3 of the workflow. Each check says what to look for, why it costs something, and what the usual fix is. Use judgment about scale before reporting any of them.

## Contents
- Rendering work
- Reactivity
- Lists
- Lifecycle and requests
- Component structure
- Reuse
- Things that look wrong but are fine

## Rendering work

**Function calls in the template.** `{{ format(x) }}` and `:class="getClass(x)"` run on every render of the component, not only when `x` changes. Cheap formatters are fine. Report when the function does real work (sorting, filtering, reducing, searching an array) or is called per row of a long list. Fix: a `computed` that returns the finished array or map, so the work happens once per dependency change.

**Array pipelines in the template.** `.sort()`, `.filter()`, `.reduce()` written inline re-run each render. `.sort()` also mutates the source array in place, which can trigger further updates; sort a copy (`[...list].sort()`) inside a computed.

**Computed vs method.** A method that takes no arguments and is called from the template several times is a computed waiting to happen. The reverse is a computed with side effects or one that depends on non-reactive data (it will go stale).

**Derived state stored in a ref.** A `ref` that is kept in sync with other state by a `watch` is usually a `computed`. The watcher version renders twice (once with stale data) and can drift.

**Inline objects and arrow functions passed to child components.** A new object each render makes the child's props "change", so it updates. It matters only for expensive children or long lists of them. Ignore it on native elements and `:style`/`:class`.

**Expensive static content.** `v-once` for content that never changes, `v-memo="[a, b]"` for rows in very long lists. Both are opt-in sharp tools; recommend only with evidence of a long list and with the exact dependencies listed.

## Reactivity

**Deep reactivity on big data.** `ref([...thousands of objects])` makes every nested property reactive. If the data is replaced wholesale and never mutated in place (typical for API results), `shallowRef` avoids the proxy cost. Only suggest it when the code never mutates nested fields.

**Deep watchers.** `watch(x, fn, { deep: true })` traverses the whole structure on every change. Watch the specific field, or a computed that extracts it.

**Watchers that should be computed, and computeds that should be watchers.** Use `watch` for side effects (fetch, storage, DOM), `computed` for values.

**Lost reactivity.** Destructuring a reactive object or props (`const { a } = props`) copies the value once; use `toRefs`, `toRef`, or access through the object. Reassigning a `reactive()` variable replaces the proxy and drops watchers; use a `ref` or mutate in place. Report these as correctness-adjacent bugs, since they also cause stale UI.

**Shared state in composables.** A composable that creates its refs inside the function gives each caller its own state; module-level refs share it. Check which one the code intends, especially for filters and other global state.

## Lists

- Every `v-for` needs a `:key` that is stable and unique (an id, not the index when items can be added, removed or reordered). An index key is acceptable only for static, never-reordered lists.
- `v-if` and `v-for` on the same element: in Vue 3 `v-if` runs first and cannot read the loop variable. Filter in a computed, or move `v-if` to a wrapper `<template>`.
- Long tables (hundreds of rows with several cells each): consider pagination or windowing before micro-optimizations. Do not recommend a virtualization library if the project avoids dependencies; a "show more" or paging control may be enough.
- Expanding rows that render a nested `v-for` for every row even when collapsed: guard the nested list with `v-if` on the expanded flag.

## Lifecycle and requests

- `setInterval`, `setTimeout` loops, `addEventListener` on `window` or `document`, and third-party subscriptions need cleanup in `onUnmounted`. Missing cleanup leaks handlers each time the route is visited.
- Independent GET requests awaited one after another: `await Promise.all([...])`. A request that needs the result of the previous one, or a refetch after a write, is a real dependency and is not a finding.
- Refetching on every filter or keystroke: debounce text input and ignore stale responses (a request counter or `AbortController`), otherwise a slow old response can overwrite a newer one.
- The same endpoint fetched by several components on the same page: lift it into a shared composable with one cached ref.
- `console.log` left in code that runs per item (inside a formatter used by every row) is a real cost, not only noise.

## Component structure

- **Oversized components** (hundreds of lines of script plus template): suggest seams, not a rewrite. Good seams: a table, a chart, a modal, a filter bar, a block of data-fetching and derived state that can move to a composable.
- **Data fetching inside presentational components** that are also reused: split the fetching into the parent or a composable.
- **Prop drilling** through two or more layers: `provide`/`inject` or a shared composable. Do not suggest a store library when a composable is enough.
- **Emitting and mutating**: a child that mutates a prop object directly hides data flow; use an emit or `v-model`.
- **Route-level code splitting**: `component: () => import('./views/X.vue')` for large or rarely visited views. Check whether the build output (`npm run build`) shows a single large chunk before recommending it.

## Reuse

Look for these across components:
- The same formatting function (currency, date, number) defined in several files: one util, ideally locale-aware.
- The same fetch, loading, error and filter pattern repeated in each view: one composable.
- The same card, table, badge or modal markup copied between views: one component with slots.
- The same CSS rules in several scoped style blocks (page headers, cards, tables): one shared stylesheet or the global styles. Check for an existing shared stylesheet first.
- Constants repeated in several files (colors, status labels, thresholds): one module.

For each, list the occurrences with file and line, name the destination file, and note any difference between copies that the shared version must handle.

## Things that look wrong but are fine

- A method call in a template that is cheap and runs a handful of times.
- An index key on a static list that is never reordered.
- `v-if` on a child inside a `v-for` (not on the same element).
- A watcher that performs a real side effect.
- Large components that are cohesive and rarely change; length alone is not a defect.
