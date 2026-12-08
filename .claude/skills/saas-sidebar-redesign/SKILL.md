---
name: saas-sidebar-redesign
description: Redesign a Vue 3 app's UI into a modern, polished SaaS-style interface with a vertical navigation sidebar on the left instead of a top nav bar, consistent spacing, and a professional look. Use this skill whenever the user asks to redesign, modernize, restyle, or "make it look professional/SaaS/like a dashboard app" for a Vue 3 frontend, to move navigation from a top bar or tabs to a left sidebar, to add an app shell or side menu, or to clean up inconsistent spacing, cards, tables and buttons across views, even if they never say "sidebar" or "SaaS".
---

# SaaS sidebar redesign for Vue 3

Turn a Vue 3 app with a top navigation bar into a SaaS-style app shell: a fixed left sidebar, a clean content area, and one consistent spacing and component system across every view. The goal is a visible upgrade in layout and polish while the app keeps working exactly as before.

Two principles drive everything below:

- **Change presentation, not behavior.** Routes, props, events, API calls, store/composable logic and data flow stay as they are. A redesign that breaks a feature is worse than no redesign, and reviewers can only trust a diff that is purely visual.
- **Respect the app's identity.** Keep its existing color palette, fonts and written conventions (check `CLAUDE.md`, README, design notes: for example "no emojis", "custom SVG charts"). Upgrade the structure and finish around them. Only invent a new palette if the user asks.

## Workflow

### 1. Audit before touching anything

Read enough to answer these, and write the answers down in your head (or a short note to the user):

- Where is the shell? Usually `App.vue` plus `main.js` / `router`. Note every element that is part of the top bar: logo, nav links, language switcher, profile menu, notifications, global filter bar.
- How are routes defined, and which ones appear in the nav? Reuse the same route list; do not invent or drop destinations.
- How is styling done? Global CSS in `App.vue`, scoped styles per view, Tailwind, a UI library, or CSS variables. Follow the existing approach. Do not introduce Tailwind or a component library just for this.
- Which class names are shared across views (`.card`, `.page-header`, `.stat-card`, `.table-container`, `.badge`)? Restyling a shared class improves every view at once, which is far cheaper and more consistent than editing each view.
- What else is fixed or layered? Sticky bars, modals and dropdowns with `z-index`, anything positioned against the viewport. The new sidebar changes the layout box they live in.
- How are labels translated? If the app uses i18n, every new visible string needs a key in every locale file.
- Project rules about delegating work (for example, "all `.vue` changes go through a vue-expert subagent"). Follow them.

### 2. Define design tokens once

Create or extend one place for tokens (a `:root` block in the global stylesheet, or `src/styles/tokens.css` imported from `main.js`). Derive colors from the palette the app already uses. Use the scale in `references/design-spec.md`: a 4px spacing base, a small set of radii, shadows, and a type scale. Everything you write afterwards uses `var(--space-*)` and friends, never one-off pixel values. Consistent spacing comes from this discipline, not from eyeballing each view.

### 3. Build the app shell

Replace the top bar with a left sidebar and a main column. Details, measurements and a starting template are in `references/design-spec.md` and `references/SidebarNav.vue`. In short:

- Sidebar: fixed, full height, about 248px wide, brand at the top, nav items with a consistent inline SVG icon + label, a clear active state, and utilities (language switcher, profile) pinned at the bottom.
- Main column: offset by the sidebar width, a consistent page padding, a content max-width so wide screens stay readable, and a page header pattern (title, optional description, actions).
- Global elements that lived in the top bar (filters, search) move into a sticky toolbar at the top of the main column, so they still apply everywhere and stay reachable.
- Responsive: below roughly 900px the sidebar becomes an off-canvas drawer opened by a menu button, closes on route change and Escape, and has a backdrop.
- Use `<nav aria-label="...">`, `aria-current="page"` on the active link, visible `:focus-visible` outlines, and respect `prefers-reduced-motion`.

Extract the sidebar into its own component (for example `components/AppSidebar.vue`) so `App.vue` stays a thin shell.

### 4. Normalize components across views

Restyle the shared classes (cards, stat tiles, tables, badges, buttons, form controls, empty and loading states, modals) to use the tokens: one card padding, one gap between sections, one table row height, one badge shape. Then scan the views for outliers: hard-coded paddings or margins, a view that wraps itself in its own max-width, inconsistent heading sizes, and fix those by pointing them at the shared tokens. Resist rewriting view logic or markup beyond what the visual change needs.

Charts and custom SVG: leave their drawing code alone. Adjust only their container spacing and card chrome.

### 5. Verify like a user would

- Run the production build (`npm run build`) and fix any errors.
- Start the dev server and open every route. If browser automation (Playwright MCP) is available, take screenshots at roughly 1440, 1024 and 390 px wide and look at them; do not assume the CSS worked. If it isn't available, say so and give the user a short checklist to click through.
- Check the things the shell change tends to break: modals and dropdowns appear above the sidebar, sticky headers still stick, page content isn't hidden under the sidebar, horizontal scrolling doesn't appear, the active nav item matches the current route (including nested routes), and keyboard Tab order reaches the sidebar first.
- Confirm behavior is unchanged: filters still filter, forms still submit, language switching still works.

### 6. Report

Tell the user what changed (shell, tokens, shared components, any outlier views), what you did not touch, what you verified and how, and anything you could not verify. Keep it short, and list the files touched. Do not commit unless asked.

## Common pitfalls

- **Icon sources.** Prefer inline SVG paths written by hand (simple stroke icons, 20px, `currentColor`). Do not add an icon package unless one is already a dependency. Never use emoji as icons.
- **Fixed offsets.** After the sidebar is fixed-position, any `position: fixed` element that assumed the full viewport width (toasts, modals, banners) may need to be recentered or left alone deliberately. Modals should stay full-viewport with a higher `z-index` than the sidebar.
- **Double scroll.** Make only the main column scroll (or only the body), not both.
- **Long labels / i18n.** Translations can be much longer than English. Let nav labels truncate with an ellipsis and a `title`, rather than wrapping the sidebar.
- **Over-reach.** If the app is big, do the shell and shared classes first, then ask before restyling every view's local styles.
