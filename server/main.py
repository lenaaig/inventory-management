from fastapi import FastAPI, HTTPException, Query
import threading
from fastapi.middleware.cors import CORSMiddleware
from typing import List, Optional
from datetime import date, timedelta
from pydantic import BaseModel
from mock_data import inventory_items, orders, demand_forecasts, backlog_items, spending_summary, monthly_spending, category_spending, recent_transactions, purchase_orders

app = FastAPI(title="Factory Inventory Management System")

# Quarter mapping for date filtering
QUARTER_MAP = {
    'Q1-2025': ['2025-01', '2025-02', '2025-03'],
    'Q2-2025': ['2025-04', '2025-05', '2025-06'],
    'Q3-2025': ['2025-07', '2025-08', '2025-09'],
    'Q4-2025': ['2025-10', '2025-11', '2025-12']
}

def filter_by_month(items: list, month: Optional[str]) -> list:
    """Filter items by month/quarter based on order_date field"""
    if not month or month == 'all':
        return items

    if month.startswith('Q'):
        # Handle quarters
        if month in QUARTER_MAP:
            months = QUARTER_MAP[month]
            return [item for item in items if any(m in item.get('order_date', '') for m in months)]
    else:
        # Direct month match
        return [item for item in items if month in item.get('order_date', '')]

    return items

def apply_filters(items: list, warehouse: Optional[str] = None, category: Optional[str] = None,
                 status: Optional[str] = None) -> list:
    """Apply common filters to a list of items"""
    filtered = items

    if warehouse and warehouse != 'all':
        filtered = [item for item in filtered if item.get('warehouse') == warehouse]

    if category and category != 'all':
        filtered = [item for item in filtered if item.get('category', '').lower() == category.lower()]

    if status and status != 'all':
        filtered = [item for item in filtered if item.get('status', '').lower() == status.lower()]

    return filtered

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Data models
class InventoryItem(BaseModel):
    id: str
    sku: str
    name: str
    category: str
    warehouse: str
    quantity_on_hand: int
    reorder_point: int
    unit_cost: float
    location: str
    last_updated: str

class Order(BaseModel):
    id: str
    order_number: str
    customer: str
    items: List[dict]
    status: str
    order_date: str
    expected_delivery: str
    total_value: float
    actual_delivery: Optional[str] = None
    warehouse: Optional[str] = None
    category: Optional[str] = None

class DemandForecast(BaseModel):
    id: str
    item_sku: str
    item_name: str
    current_demand: int
    forecasted_demand: int
    trend: str
    period: str
    unit_cost: Optional[float] = None
    lead_time_days: Optional[int] = None
    supplier: Optional[str] = None

class BacklogItem(BaseModel):
    id: str
    order_id: str
    item_sku: str
    item_name: str
    quantity_needed: int
    quantity_available: int
    days_delayed: int
    priority: str
    has_purchase_order: Optional[bool] = False

class PurchaseOrder(BaseModel):
    id: str
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    status: str
    created_date: str
    notes: Optional[str] = None

class CreatePurchaseOrderRequest(BaseModel):
    backlog_item_id: str
    supplier_name: str
    quantity: int
    unit_cost: float
    expected_delivery_date: str
    notes: Optional[str] = None

class RestockLine(BaseModel):
    item_sku: str
    item_name: str
    supplier: Optional[str] = None
    trend: str
    forecast_gap: int
    quantity: int
    unit_cost: float
    line_cost: float
    lead_time_days: int

class RestockRecommendation(BaseModel):
    budget: float
    total_cost: float
    remaining: float
    max_budget: float
    items: List[RestockLine]

class RestockOrderItemRequest(BaseModel):
    item_sku: str
    quantity: int

class RestockOrderRequest(BaseModel):
    items: List[RestockOrderItemRequest]

class RestockOrderLine(BaseModel):
    item_sku: str
    item_name: str
    supplier: Optional[str] = None
    quantity: int
    unit_cost: float
    line_cost: float
    lead_time_days: int
    expected_delivery_date: str

class RestockOrder(BaseModel):
    id: str
    submitted_date: str
    status: str
    items: List[RestockOrderLine]
    total_cost: float
    lead_time_days: int
    expected_delivery_date: str

# In-memory store for submitted restocking orders (resets on restart like other mock data)
submitted_restock_orders: list = []

# API endpoints
@app.get("/")
def root():
    return {"message": "Factory Inventory Management System API", "version": "1.0.0"}

@app.get("/api/inventory", response_model=List[InventoryItem])
def get_inventory(
    warehouse: Optional[str] = None,
    category: Optional[str] = None
):
    """Get all inventory items with optional filtering"""
    return apply_filters(inventory_items, warehouse, category)

@app.get("/api/inventory/{item_id}", response_model=InventoryItem)
def get_inventory_item(item_id: str):
    """Get a specific inventory item"""
    item = next((item for item in inventory_items if item["id"] == item_id), None)
    if not item:
        raise HTTPException(status_code=404, detail="Item not found")
    return item

@app.get("/api/orders", response_model=List[Order])
def get_orders(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get all orders with optional filtering"""
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)
    return filtered_orders

@app.get("/api/orders/{order_id}", response_model=Order)
def get_order(order_id: str):
    """Get a specific order"""
    order = next((order for order in orders if order["id"] == order_id), None)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    return order

@app.get("/api/demand", response_model=List[DemandForecast])
def get_demand_forecasts():
    """Get demand forecasts"""
    return demand_forecasts

@app.get("/api/backlog", response_model=List[BacklogItem])
def get_backlog():
    """Get backlog items with purchase order status"""
    # Add has_purchase_order flag to each backlog item
    result = []
    for item in backlog_items:
        item_dict = dict(item)
        # Check if this backlog item has a purchase order
        has_po = any(po["backlog_item_id"] == item["id"] for po in purchase_orders)
        item_dict["has_purchase_order"] = has_po
        result.append(item_dict)
    return result

@app.get("/api/dashboard/summary")
def get_dashboard_summary(
    warehouse: Optional[str] = None,
    category: Optional[str] = None,
    status: Optional[str] = None,
    month: Optional[str] = None
):
    """Get summary statistics for dashboard with optional filtering"""
    # Filter inventory
    filtered_inventory = apply_filters(inventory_items, warehouse, category)

    # Filter orders
    filtered_orders = apply_filters(orders, warehouse, category, status)
    filtered_orders = filter_by_month(filtered_orders, month)

    total_inventory_value = sum(item["quantity_on_hand"] * item["unit_cost"] for item in filtered_inventory)
    low_stock_items = len([item for item in filtered_inventory if item["quantity_on_hand"] <= item["reorder_point"]])
    pending_orders = len([order for order in filtered_orders if order["status"] in ["Processing", "Backordered"]])
    total_backlog_items = len(backlog_items)

    return {
        "total_inventory_value": round(total_inventory_value, 2),
        "low_stock_items": low_stock_items,
        "pending_orders": pending_orders,
        "total_backlog_items": total_backlog_items,
        "total_orders_value": sum(order["total_value"] for order in filtered_orders)
    }

@app.get("/api/spending/summary")
def get_spending_summary():
    """Get spending summary statistics"""
    return spending_summary

@app.get("/api/spending/monthly")
def get_monthly_spending():
    """Get monthly spending breakdown"""
    return monthly_spending

@app.get("/api/spending/categories")
def get_category_spending():
    """Get spending by category"""
    return category_spending

@app.get("/api/spending/transactions")
def get_recent_transactions():
    """Get recent transactions"""
    return recent_transactions

@app.get("/api/reports/quarterly")
def get_quarterly_reports():
    """Get quarterly performance reports"""
    # Calculate quarterly statistics from orders
    quarters = {}

    for order in orders:
        order_date = order.get('order_date', '')
        # Determine quarter
        if '2025-01' in order_date or '2025-02' in order_date or '2025-03' in order_date:
            quarter = 'Q1-2025'
        elif '2025-04' in order_date or '2025-05' in order_date or '2025-06' in order_date:
            quarter = 'Q2-2025'
        elif '2025-07' in order_date or '2025-08' in order_date or '2025-09' in order_date:
            quarter = 'Q3-2025'
        elif '2025-10' in order_date or '2025-11' in order_date or '2025-12' in order_date:
            quarter = 'Q4-2025'
        else:
            continue

        if quarter not in quarters:
            quarters[quarter] = {
                'quarter': quarter,
                'total_orders': 0,
                'total_revenue': 0,
                'delivered_orders': 0,
                'avg_order_value': 0
            }

        quarters[quarter]['total_orders'] += 1
        quarters[quarter]['total_revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            quarters[quarter]['delivered_orders'] += 1

    # Calculate averages and fulfillment rate
    result = []
    for q, data in quarters.items():
        if data['total_orders'] > 0:
            data['avg_order_value'] = round(data['total_revenue'] / data['total_orders'], 2)
            data['fulfillment_rate'] = round((data['delivered_orders'] / data['total_orders']) * 100, 1)
        result.append(data)

    # Sort by quarter
    result.sort(key=lambda x: x['quarter'])
    return result

@app.get("/api/reports/monthly-trends")
def get_monthly_trends():
    """Get month-over-month trends"""
    months = {}

    for order in orders:
        order_date = order.get('order_date', '')
        if not order_date:
            continue

        # Extract month (format: YYYY-MM-DD)
        month = order_date[:7]  # Gets YYYY-MM

        if month not in months:
            months[month] = {
                'month': month,
                'order_count': 0,
                'revenue': 0,
                'delivered_count': 0
            }

        months[month]['order_count'] += 1
        months[month]['revenue'] += order.get('total_value', 0)
        if order.get('status') == 'Delivered':
            months[month]['delivered_count'] += 1

    # Convert to list and sort
    result = list(months.values())
    result.sort(key=lambda x: x['month'])
    return result

def _ordered_quantities() -> dict:
    """Units already ordered per SKU across submitted restock orders."""
    ordered: dict = {}
    for order in submitted_restock_orders:
        for line in order["items"]:
            ordered[line["item_sku"]] = ordered.get(line["item_sku"], 0) + line["quantity"]
    return ordered

def _restock_candidates() -> list:
    """Forecast items worth restocking: rising demand, an open gap and a known price."""
    ordered = _ordered_quantities()
    candidates = []
    for f in demand_forecasts:
        # Units already ordered count against the gap, so the same shortfall isn't bought twice
        gap = f["forecasted_demand"] - f["current_demand"] - ordered.get(f["item_sku"], 0)
        # A missing or zero unit_cost means the item can't be priced, so it is never recommended
        if f["trend"] == "increasing" and gap > 0 and f.get("unit_cost"):
            candidates.append({**f, "forecast_gap": gap})
    # Largest unit gap first, so the budget goes to the biggest expected demand increase.
    # Ties and price are not considered; an unaffordable item is skipped, not a stop signal.
    candidates.sort(key=lambda c: c["forecast_gap"], reverse=True)
    return candidates

@app.get("/api/restocking/recommendations", response_model=RestockRecommendation)
def get_restock_recommendations(budget: float = Query(0, ge=0, allow_inf_nan=False)):
    """Recommend items to restock within a budget, filled greedily by forecast gap"""
    candidates = _restock_candidates()
    # Cost of covering every gap; the client uses it as the slider maximum
    max_cents = sum(c["forecast_gap"] * round(c["unit_cost"] * 100) for c in candidates)

    # Money is tracked in integer cents: float floor division can under-buy a unit
    # (e.g. 0.3 // 0.1 == 2.0), which would break "budget == max_budget buys everything".
    budget_cents = round(budget * 100)
    remaining_cents = budget_cents
    lines = []
    for c in candidates:
        unit_cents = round(c["unit_cost"] * 100)
        # Buy the full gap if affordable, otherwise as many whole units as the remaining budget allows
        quantity = min(c["forecast_gap"], remaining_cents // unit_cents)
        if quantity <= 0:
            continue  # Can't afford a single unit; later (cheaper) items may still fit
        line_cents = quantity * unit_cents
        remaining_cents -= line_cents
        lines.append({
            "item_sku": c["item_sku"], "item_name": c["item_name"], "supplier": c.get("supplier"),
            "trend": c["trend"], "forecast_gap": c["forecast_gap"], "quantity": quantity,
            "unit_cost": c["unit_cost"], "line_cost": line_cents / 100, "lead_time_days": c["lead_time_days"],
        })

    spent_cents = budget_cents - remaining_cents
    return {
        "budget": budget, "total_cost": spent_cents / 100, "remaining": remaining_cents / 100,
        "max_budget": max_cents / 100, "items": lines,
    }

# Guards id generation and the append so concurrent POSTs (threadpool) can't share an id
_restock_order_lock = threading.Lock()

@app.post("/api/restock-orders", response_model=RestockOrder, status_code=201)
def create_restock_order(request: RestockOrderRequest):
    """Submit a restocking order; prices and lead times come from the server, not the client"""
    if not request.items:
        raise HTTPException(status_code=400, detail="Order must contain at least one item")

    skus = [i.item_sku for i in request.items]
    if len(skus) != len(set(skus)):
        raise HTTPException(status_code=400, detail="Each SKU may appear only once per order")

    forecasts_by_sku = {f["item_sku"]: f for f in demand_forecasts}
    open_gap = {c["item_sku"]: c["forecast_gap"] for c in _restock_candidates()}
    today = date.today()
    lines = []
    for item in request.items:
        forecast = forecasts_by_sku.get(item.item_sku)
        if not forecast or not forecast.get("unit_cost"):
            raise HTTPException(status_code=400, detail=f"Unknown SKU: {item.item_sku}")
        if item.quantity <= 0:
            raise HTTPException(status_code=400, detail=f"Quantity must be positive for {item.item_sku}")
        if item.quantity > open_gap.get(item.item_sku, 0):
            raise HTTPException(status_code=400, detail=f"Quantity for {item.item_sku} exceeds the open forecast gap")
        lead = forecast["lead_time_days"]
        lines.append({
            "item_sku": forecast["item_sku"], "item_name": forecast["item_name"],
            "supplier": forecast.get("supplier"), "quantity": item.quantity,
            "unit_cost": forecast["unit_cost"],
            "line_cost": round(item.quantity * forecast["unit_cost"], 2),
            "lead_time_days": lead,
            "expected_delivery_date": (today + timedelta(days=lead)).isoformat(),
        })

    # The order is only complete when its slowest item arrives, so overall lead time is the max
    order_lead = max(l["lead_time_days"] for l in lines)
    with _restock_order_lock:
        order = {
            "id": f"RSO-{len(submitted_restock_orders) + 1:04d}",
            "submitted_date": today.isoformat(),
            "status": "Submitted",
            "items": lines,
            "total_cost": round(sum(l["line_cost"] for l in lines), 2),
            "lead_time_days": order_lead,
            "expected_delivery_date": (today + timedelta(days=order_lead)).isoformat(),
        }
        submitted_restock_orders.append(order)
    return order

@app.get("/api/restock-orders", response_model=List[RestockOrder])
def get_restock_orders():
    """Get submitted restocking orders, newest first"""
    return list(reversed(submitted_restock_orders))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)
