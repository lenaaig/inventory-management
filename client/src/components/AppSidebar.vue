<template>
  <aside id="app-sidebar" class="sidebar" :class="{ open, collapsed }">
    <div class="sidebar-brand">
      <!-- Compact mark, only visible in the collapsed rail -->
      <span class="brand-mark" aria-hidden="true">{{ brand.charAt(0) }}</span>
      <span class="brand-text">
        <span class="brand-name" :title="brand">{{ brand }}</span>
        <span v-if="subtitle" class="brand-subtitle">{{ subtitle }}</span>
      </span>
    </div>

    <button
      type="button"
      class="collapse-toggle"
      :aria-label="collapsed ? expandLabel : collapseLabel"
      :title="collapsed ? expandLabel : collapseLabel"
      :aria-expanded="collapsed ? 'false' : 'true'"
      aria-controls="app-sidebar"
      @click="$emit('toggle-collapse')"
    >
      <svg viewBox="0 0 24 24" aria-hidden="true">
        <path d="M15 6l-6 6 6 6" />
      </svg>
    </button>

    <nav class="sidebar-nav" :aria-label="navLabel">
      <router-link
        v-for="item in items"
        :key="item.to"
        :to="item.to"
        class="nav-item"
        :exact-active-class="item.to === '/' ? 'active' : ''"
        :active-class="item.to === '/' ? '' : 'active'"
        :title="item.label"
        :aria-label="item.label"
        @click="$emit('navigate')"
      >
        <svg class="nav-icon" viewBox="0 0 24 24" aria-hidden="true">
          <path :d="item.icon" />
        </svg>
        <span class="nav-label">{{ item.label }}</span>
      </router-link>
    </nav>

    <div class="sidebar-footer">
      <slot name="footer" />
    </div>
  </aside>
</template>

<script>
export default {
  name: 'AppSidebar',
  props: {
    brand: { type: String, required: true },
    subtitle: { type: String, default: '' },
    // [{ to: '/inventory', label: 'Inventory', icon: '<svg path d>' }]
    items: { type: Array, required: true },
    navLabel: { type: String, default: 'Main' },
    // Controls the off-canvas drawer below 900px; ignored on wide screens
    open: { type: Boolean, default: false },
    // Icons-only rail; only applies at >= 900px (the mobile drawer always shows labels)
    collapsed: { type: Boolean, default: false },
    collapseLabel: { type: String, default: 'Collapse sidebar' },
    expandLabel: { type: String, default: 'Expand sidebar' }
  },
  emits: ['navigate', 'toggle-collapse']
}
</script>

<style scoped>
.sidebar {
  position: fixed;
  inset: 0 auto 0 0;
  width: var(--sidebar-width);
  display: flex;
  flex-direction: column;
  background: var(--color-surface);
  border-right: 1px solid var(--color-border);
  z-index: var(--z-sidebar);
  transition: width 200ms ease;
}

.sidebar-brand {
  height: var(--toolbar-height);
  flex: none;
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 0 var(--space-4);
  border-bottom: 1px solid var(--color-border);
  min-width: 0;
}
.brand-mark { display: none; }
.brand-text { display: flex; flex-direction: column; min-width: 0; }
.brand-name {
  font-size: var(--text-lg);
  font-weight: 700;
  line-height: 1.2;
  color: var(--color-text-strong);
  letter-spacing: -0.02em;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.brand-subtitle {
  font-size: var(--text-xs);
  color: var(--color-text-muted);
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.sidebar-nav {
  flex: 1;
  overflow-y: auto;
  padding: var(--space-3);
  display: flex;
  flex-direction: column;
  gap: var(--space-1);
}

.nav-item {
  position: relative;
  display: flex;
  align-items: center;
  gap: var(--space-3);
  height: 40px;
  flex: none;
  padding: 0 var(--space-3);
  border-radius: var(--radius-sm);
  color: var(--color-text-muted);
  font-size: var(--text-base);
  font-weight: 500;
  text-decoration: none;
  transition: background-color 150ms ease, color 150ms ease;
}
.nav-item:hover { background: var(--color-hover); color: var(--color-text-strong); }
.nav-item:focus-visible { outline: 2px solid var(--color-accent); outline-offset: 2px; }
.nav-item.active { background: var(--color-accent-tint); color: var(--color-accent); }
/* Left bar so the active state is not conveyed by color alone */
.nav-item.active::before {
  content: '';
  position: absolute;
  left: 0; top: 8px; bottom: 8px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: var(--color-accent);
}

.nav-icon {
  flex: none;
  width: 20px; height: 20px;
  fill: none; stroke: currentColor; stroke-width: 1.75;
  stroke-linecap: round; stroke-linejoin: round;
}
/* Long translations truncate instead of wrapping the sidebar */
.nav-label { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

.sidebar-footer {
  flex: none;
  padding: var(--space-3);
  border-top: 1px solid var(--color-border);
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

/*
 * LanguageSwitcher and ProfileMenu anchor their dropdowns below and right-aligned
 * (top: 100%, right: 0), which would run off the bottom of the viewport here.
 * Open them upward and fit them to the sidebar width instead.
 */
.sidebar-footer :deep(.language-button),
.sidebar-footer :deep(.profile-button) {
  width: 100%;
  min-width: 0;
}
.sidebar-footer :deep(.profile-name) {
  flex: 1;
  min-width: 0;
  text-align: left;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.sidebar-footer :deep(.language-label) { flex: 1; text-align: left; }
.sidebar-footer :deep(.dropdown-menu) {
  top: auto;
  bottom: calc(100% + var(--space-2));
  left: 0;
  right: auto;
  width: 100%;
  min-width: 0;
}

/* Edge-straddling toggle; hidden in the mobile drawer */
.collapse-toggle {
  position: absolute;
  top: calc(var(--toolbar-height) / 2 - 12px);
  right: -12px;
  z-index: 1;
  width: 24px;
  height: 24px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0;
  background: var(--color-surface);
  border: 1px solid var(--color-border);
  border-radius: 50%;
  color: var(--color-text-muted);
  box-shadow: var(--shadow-sm);
  cursor: pointer;
}
.collapse-toggle:hover { background: var(--color-hover); color: var(--color-text-strong); }
.collapse-toggle:focus-visible { outline: 2px solid var(--color-accent); outline-offset: 2px; }
.collapse-toggle svg {
  width: 14px; height: 14px;
  fill: none; stroke: currentColor; stroke-width: 2;
  stroke-linecap: round; stroke-linejoin: round;
  transition: transform 200ms ease;
}
.sidebar.collapsed .collapse-toggle svg { transform: rotate(180deg); }

/* Collapsed rail (wide screens only) */
@media (min-width: 900px) {
  .sidebar.collapsed { width: var(--sidebar-width-collapsed); }
  .sidebar.collapsed .brand-text,
  .sidebar.collapsed .nav-label { display: none; }
  .sidebar.collapsed .sidebar-brand { align-items: center; padding: 0; }
  .sidebar.collapsed .brand-mark {
    display: flex;
    align-items: center;
    justify-content: center;
    width: 36px;
    height: 36px;
    border-radius: var(--radius-md);
    background: var(--color-accent);
    color: #fff;
    font-weight: 700;
    font-size: var(--text-lg);
  }
  .sidebar.collapsed .nav-item { justify-content: center; padding: 0; }
  .sidebar.collapsed .nav-item.active::before { left: 0; }
  .sidebar.collapsed .sidebar-footer { align-items: stretch; padding: var(--space-3) var(--space-2); }
  .sidebar.collapsed .sidebar-footer :deep(.language-button),
  .sidebar.collapsed .sidebar-footer :deep(.profile-button) {
    justify-content: center;
    padding: var(--space-2) 0;
  }
  .sidebar.collapsed .sidebar-footer :deep(.language-label),
  .sidebar.collapsed .sidebar-footer :deep(.profile-name),
  .sidebar.collapsed .sidebar-footer :deep(.chevron) { display: none; }
  /* Rail is too narrow for a dropdown: open it beside the rail, bottom-aligned */
  .sidebar.collapsed .sidebar-footer :deep(.dropdown-menu) {
    bottom: 0;
    left: calc(100% + var(--space-4));
    width: max-content;
    min-width: 200px;
  }
}

@media (max-width: 899px) {
  .collapse-toggle { display: none; }
  .sidebar {
    transform: translateX(-100%);
    transition: transform 200ms ease;
  }
  .sidebar.open { transform: translateX(0); box-shadow: var(--shadow-md); }
}
@media (prefers-reduced-motion: reduce) {
  .sidebar, .nav-item, .collapse-toggle svg { transition: none; }
}
</style>
