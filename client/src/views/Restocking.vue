<template>
  <div class="restocking">
    <div class="page-header">
      <h2>{{ t('restocking.title') }}</h2>
      <p>{{ t('restocking.description') }}</p>
    </div>

    <div v-if="loading" class="loading">{{ t('common.loading') }}</div>
    <div v-else-if="error" class="error">{{ error }}</div>
    <div v-else>
      <div class="card budget-card">
        <label class="budget-label" for="budget-slider">{{ t('restocking.budgetSlider') }}</label>
        <div class="budget-readout">{{ currencySymbol }}{{ money(shownBudget) }}</div>
        <input
          id="budget-slider"
          class="budget-slider"
          type="range"
          min="0"
          :max="sliderMax"
          :step="STEP"
          :value="shownBudget"
          :disabled="sliderMax === 0"
          @input="onSliderInput"
        />
        <div class="budget-scale">
          <span>{{ currencySymbol }}0</span>
          <span>{{ t('restocking.maxBudget', { amount: currencySymbol + money(maxBudget) }) }}</span>
        </div>
      </div>

      <div class="stats-grid">
        <div class="stat-card info">
          <div class="stat-label">{{ t('restocking.budget') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ money(shownBudget) }}</div>
        </div>
        <div class="stat-card warning">
          <div class="stat-label">{{ t('restocking.plannedSpend') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ money(totalCost) }}</div>
        </div>
        <div class="stat-card success">
          <div class="stat-label">{{ t('restocking.remaining') }}</div>
          <div class="stat-value">{{ currencySymbol }}{{ money(remaining) }}</div>
        </div>
      </div>

      <div v-if="orderSuccess" class="success-message">
        {{ t('restocking.orderSuccess', { id: orderSuccess.id, date: formatDate(orderSuccess.expected_delivery_date) }) }}
        <router-link to="/orders" class="success-link">{{ t('restocking.viewOrders') }}</router-link>
      </div>
      <div v-if="orderError" class="error">{{ orderError }}</div>
      <div v-if="refreshError" class="error">{{ refreshError }}</div>

      <div class="card">
        <div class="card-header header-row">
          <h3 class="card-title">
            {{ t('restocking.recommendations') }} ({{ items.length }})
            <span v-if="refreshing" class="updating">{{ t('restocking.updating') }}</span>
          </h3>
          <button class="place-order-btn" :disabled="items.length === 0 || submitting || refreshing || dirty" @click="placeOrder">
            {{ submitting ? t('restocking.placing') : t('restocking.placeOrder') }}
          </button>
        </div>

        <div v-if="items.length === 0" class="empty-state">
          {{ maxBudget === 0 ? t('restocking.noGaps') : t('restocking.empty') }}
        </div>
        <div v-else class="table-container">
          <table>
            <thead>
              <tr>
                <th>{{ t('restocking.table.sku') }}</th>
                <th>{{ t('restocking.table.itemName') }}</th>
                <th>{{ t('restocking.table.supplier') }}</th>
                <th class="num">{{ t('restocking.table.forecastGap') }}</th>
                <th class="num">{{ t('restocking.table.quantity') }}</th>
                <th class="num">{{ t('restocking.table.unitCost') }}</th>
                <th class="num">{{ t('restocking.table.lineCost') }}</th>
                <th class="num">{{ t('restocking.table.leadTime') }}</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="item in items" :key="item.item_sku">
                <td><strong>{{ item.item_sku }}</strong></td>
                <td>{{ translateProductName(item.item_name) }}</td>
                <td>{{ item.supplier }}</td>
                <td class="num">{{ item.forecast_gap.toLocaleString() }}</td>
                <td class="num"><strong>{{ item.quantity.toLocaleString() }}</strong></td>
                <td class="num">{{ currencySymbol }}{{ money(item.unit_cost) }}</td>
                <td class="num"><strong>{{ currencySymbol }}{{ money(item.line_cost) }}</strong></td>
                <td class="num">{{ item.lead_time_days }}</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>
  </div>
</template>

<script>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import { useI18n } from '../composables/useI18n'
import { formatMoney } from '../utils/money'

const STEP = 50
const DEBOUNCE_MS = 250

export default {
  name: 'Restocking',
  setup() {
    const { t, currentCurrency, currentLocale, translateProductName } = useI18n()

    const currencySymbol = computed(() => (currentCurrency.value === 'JPY' ? '¥' : '$'))

    const loading = ref(true)
    const error = ref(null)
    const refreshing = ref(false)
    const refreshError = ref(null)
    const submitting = ref(false)
    const orderError = ref(null)
    const orderSuccess = ref(null)

    const budget = ref(0)
    const maxBudget = ref(0)
    const items = ref([])
    const totalCost = ref(0)
    const remaining = ref(0)

    // Slider max is rounded up to a multiple of STEP so the thumb can reach the true max
    const sliderMax = computed(() => Math.ceil(maxBudget.value / STEP) * STEP)

    // Value shown by slider and readout; never exceeds the slider max
    const shownBudget = computed(() => Math.min(budget.value, sliderMax.value))

    const money = (amount) => formatMoney(amount, currentLocale.value, currentCurrency.value)

    // True while the displayed recommendations do not match the current slider
    // value (slider moved, or the last fetch failed). Blocks Place Order so a
    // stale list can never be submitted.
    const dirty = ref(false)

    // Only the response for the most recent request may update state; older
    // responses that arrive late are discarded.
    let requestSeq = 0
    let debounceTimer = null

    const applyResponse = (data) => {
      maxBudget.value = data.max_budget
      items.value = data.items
      totalCost.value = data.total_cost
      remaining.value = data.remaining
      dirty.value = false
    }

    const fetchRecommendations = async () => {
      const seq = ++requestSeq
      refreshing.value = true
      refreshError.value = null
      try {
        const data = await api.getRestockRecommendations(budget.value)
        if (seq !== requestSeq) return
        applyResponse(data)
        // Max can shrink after an order is placed (backend subtracts ordered
        // units). If the budget now exceeds the new max, clamp it and refetch
        // so the list matches the clamped budget.
        if (budget.value > sliderMax.value) {
          budget.value = sliderMax.value
          dirty.value = true
          clearTimeout(debounceTimer)
          debounceTimer = setTimeout(fetchRecommendations, 0)
        }
      } catch (err) {
        if (seq !== requestSeq) return
        console.error('Restocking load error:', err)
        // Shown list is unreliable now: clear it and block ordering
        items.value = []
        totalCost.value = 0
        remaining.value = 0
        dirty.value = true
        refreshError.value = t('restocking.loadFailed') + ': ' + (err.response?.data?.detail || err.message)
      } finally {
        if (seq === requestSeq) refreshing.value = false
      }
    }

    const loadInitial = async () => {
      try {
        loading.value = true
        error.value = null
        // budget=0 is used only to learn max_budget (cost to cover all gaps)
        const data = await api.getRestockRecommendations(0)
        maxBudget.value = data.max_budget
        // Start at the slider max (a multiple of STEP) so thumb and readout agree
        budget.value = sliderMax.value
        await fetchRecommendations()
      } catch (err) {
        console.error('Restocking load error:', err)
        error.value = t('restocking.loadFailed') + ': ' + (err.response?.data?.detail || err.message)
      } finally {
        loading.value = false
      }
    }

    const onSliderInput = (event) => {
      budget.value = Number(event.target.value)
      dirty.value = true
      orderSuccess.value = null
      clearTimeout(debounceTimer)
      debounceTimer = setTimeout(fetchRecommendations, DEBOUNCE_MS)
    }

    const placeOrder = async () => {
      if (items.value.length === 0 || submitting.value || refreshing.value || dirty.value) return
      // A pending debounced fetch would race with the post-order refresh
      clearTimeout(debounceTimer)
      submitting.value = true
      orderError.value = null
      orderSuccess.value = null
      try {
        // Server recomputes costs; send only SKU and quantity
        const payload = { items: items.value.map(i => ({ item_sku: i.item_sku, quantity: i.quantity })) }
        orderSuccess.value = await api.placeRestockOrder(payload)
        await fetchRecommendations()
      } catch (err) {
        console.error('Place order error:', err)
        orderError.value = t('restocking.orderFailed') + ': ' + (err.response?.data?.detail || err.message)
      } finally {
        submitting.value = false
      }
    }

    const formatDate = (dateString) => {
      const date = new Date(dateString)
      if (isNaN(date.getTime())) return dateString
      return date.toLocaleDateString(currentLocale.value === 'ja' ? 'ja-JP' : 'en-US', {
        year: 'numeric',
        month: 'short',
        day: 'numeric'
      })
    }

    onMounted(loadInitial)
    onBeforeUnmount(() => {
      clearTimeout(debounceTimer)
      requestSeq++ // discard any in-flight response
    })

    return {
      t,
      STEP,
      currencySymbol,
      loading,
      error,
      refreshing,
      refreshError,
      submitting,
      orderError,
      orderSuccess,
      budget,
      shownBudget,
      dirty,
      money,
      maxBudget,
      sliderMax,
      items,
      totalCost,
      remaining,
      onSliderInput,
      placeOrder,
      formatDate,
      translateProductName
    }
  }
}
</script>

<style scoped>
.budget-card {
  padding: 1.5rem;
  margin-bottom: 1.5rem;
}

.budget-label {
  display: block;
  font-size: 0.875rem;
  font-weight: 600;
  color: #64748b;
  text-transform: uppercase;
  letter-spacing: 0.05em;
}

.budget-readout {
  font-size: 2.5rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0.5rem 0 1rem;
}

.budget-slider {
  width: 100%;
  accent-color: #3b82f6;
}

.budget-scale {
  display: flex;
  justify-content: space-between;
  font-size: 0.813rem;
  color: #64748b;
  margin-top: 0.5rem;
}

.header-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.updating {
  font-size: 0.813rem;
  font-weight: 400;
  color: #64748b;
  margin-left: 0.5rem;
}

.place-order-btn {
  background: #3b82f6;
  color: white;
  border: none;
  border-radius: 6px;
  padding: 0.5rem 1.25rem;
  font-weight: 600;
  cursor: pointer;
}

.place-order-btn:hover:not(:disabled) {
  background: #2563eb;
}

.place-order-btn:disabled {
  background: #cbd5e1;
  cursor: not-allowed;
}

.num {
  text-align: right;
}

.empty-state {
  padding: 2rem;
  text-align: center;
  color: #64748b;
}

.success-message {
  background: #d1fae5;
  border: 1px solid #10b981;
  color: #065f46;
  border-radius: 8px;
  padding: 0.75rem 1rem;
  margin-bottom: 1rem;
}

.success-link {
  color: #2563eb;
  font-weight: 600;
  margin-left: 0.5rem;
}
</style>
