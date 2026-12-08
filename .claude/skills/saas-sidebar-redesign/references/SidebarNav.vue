<!--
  Starting template for a SaaS-style sidebar. Adapt it to the app: take the route list, brand
  text, translation function and the footer widgets (language switcher, profile menu) from the
  existing top bar. Replace the example icon paths with simple stroke icons that suit each page.
  Uses the tokens from references/design-spec.md.
-->
<template>
  <aside class="sidebar" :class="{ open }" aria-label="Sidebar">
    <div class="sidebar-brand">
      <span class="brand-name">{{ brand }}</span>
      <span v-if="subtitle" class="brand-subtitle">{{ subtitle }}</span>
    </div>

    <nav class="sidebar-nav" aria-label="Main">
      <router-link
        v-for="item in items"
        :key="item.to"
        :to="item.to"
        class="nav-item"
        :exact-active-class="item.to === '/' ? 'active' : ''"
        active-class="active"
        :title="item.label"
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
    // [{ to: '/inventory', label: 'Inventory', icon: 'M4 6h16M4 12h16M4 18h16' }]
    items: { type: Array, required: true },
    // Controls the off-canvas drawer on narrow screens; ignored on wide screens
    open: { type: Boolean, default: false }
  },
  emits: ['navigate']
}
</script>

<style scoped>
.sidebar {
  position: fixed;
  inset: 0 auto 0 0;
  width: var(--sidebar-width);
  display: flex;
  flex-direction: column;
  background: #fff;
  border-right: 1px solid #e2e8f0;
  z-index: var(--z-sidebar);
}

.sidebar-brand {
  height: var(--toolbar-height);
  display: flex;
  flex-direction: column;
  justify-content: center;
  padding: 0 var(--space-4);
  border-bottom: 1px solid #e2e8f0;
}
.brand-name { font-size: var(--text-lg); font-weight: 700; color: #0f172a; letter-spacing: -0.02em; }
.brand-subtitle { font-size: var(--text-xs); color: #64748b; }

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
  padding: 0 var(--space-3);
  border-radius: var(--radius-sm);
  color: #64748b;
  font-size: var(--text-base);
  font-weight: 500;
  text-decoration: none;
  transition: background-color 150ms ease, color 150ms ease;
}
.nav-item:hover { background: #f1f5f9; color: #0f172a; }
.nav-item:focus-visible { outline: 2px solid #2563eb; outline-offset: 2px; }
.nav-item.active { background: #eff6ff; color: #2563eb; }
.nav-item.active::before {
  content: '';
  position: absolute;
  left: 0; top: 8px; bottom: 8px;
  width: 3px;
  border-radius: 0 3px 3px 0;
  background: #2563eb;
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
  padding: var(--space-3);
  border-top: 1px solid #e2e8f0;
  display: flex;
  flex-direction: column;
  gap: var(--space-2);
}

@media (max-width: 899px) {
  .sidebar { transform: translateX(-100%); transition: transform 200ms ease; box-shadow: var(--shadow-md); }
  .sidebar.open { transform: translateX(0); }
}
@media (prefers-reduced-motion: reduce) {
  .sidebar, .nav-item { transition: none; }
}
</style>
