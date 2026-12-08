import { ref } from 'vue'

const STORAGE_KEY = 'sidebar-collapsed'
// Between these widths the sidebar defaults to the icons-only rail
const RAIL_MIN = 900
const RAIL_MAX = 1099

// Storage can throw (private mode, blocked cookies); treat that as "no preference"
const readSaved = () => {
  try {
    const v = localStorage.getItem(STORAGE_KEY)
    return v === 'true' ? true : v === 'false' ? false : null
  } catch (e) {
    return null
  }
}

const defaultForWidth = () =>
  typeof window !== 'undefined' &&
  window.innerWidth >= RAIL_MIN && window.innerWidth <= RAIL_MAX

// Module-level state so every caller shares one value
let hasSavedPreference = readSaved() !== null
const collapsed = ref(hasSavedPreference ? readSaved() : defaultForWidth())
let listening = false

export function useSidebar() {
  const toggle = () => {
    collapsed.value = !collapsed.value
    hasSavedPreference = true
    try {
      localStorage.setItem(STORAGE_KEY, String(collapsed.value))
    } catch (e) {
      // ignore: preference just won't persist
    }
  }

  // Without a saved preference, follow the viewport; a saved preference always wins
  if (!listening && typeof window !== 'undefined') {
    listening = true
    window.addEventListener('resize', () => {
      if (!hasSavedPreference) collapsed.value = defaultForWidth()
    })
  }

  return { collapsed, toggle }
}
