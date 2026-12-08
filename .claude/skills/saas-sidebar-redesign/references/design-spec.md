# Design spec

Concrete values to use when the app has no stronger conventions. If the app already has a palette or tokens, map these roles onto its values instead of replacing them.

## Contents
- Tokens
- App shell layout
- Sidebar anatomy
- Page header and content area
- Component finish (cards, tables, buttons, badges)
- Responsive behavior
- Accessibility checklist

## Tokens

Spacing uses a 4px base. Prefer these over raw numbers.

```css
:root {
  /* spacing */
  --space-1: 0.25rem;  /*  4px */
  --space-2: 0.5rem;   /*  8px */
  --space-3: 0.75rem;  /* 12px */
  --space-4: 1rem;     /* 16px */
  --space-5: 1.5rem;   /* 24px */
  --space-6: 2rem;     /* 32px */
  --space-7: 3rem;     /* 48px */

  /* radii */
  --radius-sm: 6px;    /* inputs, nav items, badges */
  --radius-md: 8px;    /* buttons */
  --radius-lg: 12px;   /* cards, modals */

  /* elevation */
  --shadow-sm: 0 1px 2px rgba(15, 23, 42, 0.05);
  --shadow-md: 0 4px 12px rgba(15, 23, 42, 0.08);

  /* type scale */
  --text-xs: 0.75rem;   --text-sm: 0.875rem;  --text-base: 0.9375rem;
  --text-lg: 1.125rem;  --text-xl: 1.5rem;

  /* layout */
  --sidebar-width: 248px;
  --toolbar-height: 56px;
  --content-max: 1360px;
  --z-sidebar: 200;  --z-drawer-backdrop: 190;  --z-modal: 1000;
}
```

Color roles (fill from the app's palette; these are the slate/blue defaults used by this project):

| Role | Value |
| --- | --- |
| App background | `#f8fafc` |
| Surface (cards, sidebar) | `#ffffff` |
| Border | `#e2e8f0` |
| Text strong / default / muted | `#0f172a` / `#1e293b` / `#64748b` |
| Accent | `#2563eb`, tint `#eff6ff` |
| Status | green `#16a34a`, blue `#2563eb`, yellow `#ca8a04`, red `#dc2626` (each with a light tint background) |

A dark sidebar (`#0f172a`) is an acceptable variant if the user asks for it; otherwise keep it light so the shell feels consistent with the content.

## App shell layout

```
.app-shell            display: flex; min-height: 100vh
 ├─ <aside.sidebar>   position: fixed; inset: 0 auto 0 0; width: var(--sidebar-width)
 └─ .app-main         margin-left: var(--sidebar-width); flex: 1; min-width: 0
     ├─ .app-toolbar  position: sticky; top: 0; height: var(--toolbar-height)  (global filters, search, page-level actions)
     └─ <main.app-content>  padding: var(--space-5) var(--space-6)
         └─ .content-inner  max-width: var(--content-max); margin: 0 auto
```

`min-width: 0` on `.app-main` stops wide tables from stretching the layout. Only `.app-main` content scrolls.

## Sidebar anatomy

Top to bottom:

1. **Brand** (height matches the toolbar, `var(--toolbar-height)`): company name (`--text-lg`, 700) and the subtitle in muted `--text-xs`. Hairline bottom border.
2. **Primary nav** (`flex: 1`, scrolls if long): list of links. Optional small uppercase section labels (`--text-xs`, letter-spacing 0.04em, muted) when the nav has more than about 6 items that group naturally.
3. **Footer**: language switcher and profile menu, separated by a top hairline, `padding: var(--space-3)`.

Nav item: `display: flex; align-items: center; gap: var(--space-3); height: 40px; padding: 0 var(--space-3); border-radius: var(--radius-sm); font-size: var(--text-base); font-weight: 500; color: muted`. Icon 20x20, `stroke: currentColor`, stroke-width 1.75, no fill.

States:
- hover: background `#f1f5f9`, text strong
- active: background accent tint, accent text, optional 3px accent bar on the left edge
- focus-visible: 2px accent outline with 2px offset
- transition: `background-color, color 150ms ease`, disabled under `prefers-reduced-motion`

Active matching: use the router's `exact-active-class` for `/` (otherwise it is active everywhere) and the default prefix match for the rest, so nested routes keep their parent highlighted.

## Page header and content area

Each view starts with the same header block: title (`--text-xl`, 700, strong), optional one-line description (`--text-sm`, muted), and an actions slot on the right. `margin-bottom: var(--space-5)`. Sections inside a view are separated by `var(--space-5)`; items inside a section by `var(--space-4)`. Do not mix `rem` literals and tokens in the same file.

## Component finish

- **Card**: surface background, 1px border, `--radius-lg`, `--shadow-sm`, padding `var(--space-5)`. Card header: title `--text-lg` 600, a hairline underneath only if the card has a body table.
- **Stat tile**: card with a muted label (`--text-sm`), a large value (`--text-xl`, 700, tabular numbers via `font-variant-numeric: tabular-nums`), and optional delta in status color. Tiles sit in a CSS Grid: `grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: var(--space-4)`.
- **Table**: header row on `#f8fafc`, `--text-xs` uppercase muted labels, row height about 48px, 1px row dividers, row hover tint, numbers right-aligned with tabular figures. Wrap in a container with `overflow-x: auto` and the card radius.
- **Button**: primary (accent fill, white text), secondary (white, border), ghost (no border). Height 36px, `--radius-md`, 500 weight, `:disabled` at 50% opacity with `cursor: not-allowed`.
- **Badge**: pill or `--radius-sm`, `--text-xs`, 600, status tint background with the matching darker text.
- **Inputs and selects**: 36px height, 1px border, `--radius-sm`, accent focus ring.
- **Empty and loading states**: centered, muted text, `padding: var(--space-7)`, no raw "Loading..." text floating at the top-left.
- **Modals**: backdrop dim, `--radius-lg`, `--shadow-md`, `z-index: var(--z-modal)` so they sit above the sidebar.

## Responsive behavior

| Width | Behavior |
| --- | --- |
| >= 1100px | Sidebar always visible |
| 900-1099px | Sidebar visible, content padding reduced to `var(--space-5)` |
| < 900px | Sidebar becomes a drawer: `transform: translateX(-100%)`, opens over the content with a backdrop; a menu button in the toolbar toggles it; it closes on route change, backdrop click and Escape; `.app-main` margin-left is 0 |

Lock body scroll while the drawer is open. The toolbar's filter controls wrap or collapse into a scrollable row on narrow screens.

## Accessibility checklist

- `<nav aria-label="Main">`, links are real `<a>` (router-link), `aria-current="page"` on the active link
- Menu button has an accessible name and `aria-expanded`
- All interactive elements have a visible focus style
- Color is never the only active-state signal (the tint plus the bar or weight change)
- Contrast: muted text on white must stay at or above 4.5:1 (`#64748b` on white passes)
- Animations are removed under `prefers-reduced-motion: reduce`
