"""
Tests for restocking API endpoints (recommendations and submitted restock orders).
"""
import pytest

import main


@pytest.fixture(autouse=True)
def clear_restock_orders():
    """Submitted orders live in module-level memory; isolate each test from the others."""
    main.submitted_restock_orders.clear()
    yield
    main.submitted_restock_orders.clear()


class TestRestockRecommendations:
    """Test suite for the budget-based recommendation endpoint."""

    def test_zero_budget_returns_no_items(self, client):
        """Test that a zero budget recommends nothing but still reports max_budget."""
        response = client.get("/api/restocking/recommendations?budget=0")
        assert response.status_code == 200

        data = response.json()
        assert data["items"] == []
        assert data["total_cost"] == 0
        assert data["remaining"] == 0
        assert data["max_budget"] > 0

    def test_recommendation_structure(self, client):
        """Test that each recommended line has the expected fields and types."""
        max_budget = client.get("/api/restocking/recommendations?budget=0").json()["max_budget"]
        data = client.get(f"/api/restocking/recommendations?budget={max_budget}").json()

        assert len(data["items"]) > 0
        for line in data["items"]:
            for field in ["item_sku", "item_name", "supplier", "forecast_gap", "quantity",
                          "unit_cost", "line_cost", "lead_time_days"]:
                assert field in line
            assert isinstance(line["quantity"], int)
            assert line["quantity"] > 0
            assert abs(line["line_cost"] - line["quantity"] * line["unit_cost"]) < 0.01

    def test_spend_never_exceeds_budget(self, client):
        """Test that total cost stays within the budget for a range of budgets."""
        for budget in [1, 10, 100, 500, 1500, 5000, 9000]:
            data = client.get(f"/api/restocking/recommendations?budget={budget}").json()
            assert data["total_cost"] <= budget
            assert abs(data["remaining"] - (budget - data["total_cost"])) < 0.01

    def test_full_budget_covers_every_gap(self, client):
        """Test that max_budget buys the full forecast gap of every candidate."""
        max_budget = client.get("/api/restocking/recommendations?budget=0").json()["max_budget"]
        data = client.get(f"/api/restocking/recommendations?budget={max_budget}").json()

        for line in data["items"]:
            assert line["quantity"] == line["forecast_gap"]
        assert abs(data["total_cost"] - max_budget) < 0.01

    def test_only_increasing_demand_items_recommended(self, client):
        """Test that stable and decreasing items are never recommended."""
        forecasts = {f["item_sku"]: f for f in client.get("/api/demand").json()}
        max_budget = client.get("/api/restocking/recommendations?budget=0").json()["max_budget"]
        data = client.get(f"/api/restocking/recommendations?budget={max_budget}").json()

        for line in data["items"]:
            assert forecasts[line["item_sku"]]["trend"] == "increasing"

    def test_items_ordered_by_forecast_gap(self, client):
        """Test that the largest forecast gap is prioritised."""
        max_budget = client.get("/api/restocking/recommendations?budget=0").json()["max_budget"]
        data = client.get(f"/api/restocking/recommendations?budget={max_budget}").json()

        gaps = [line["forecast_gap"] for line in data["items"]]
        assert gaps == sorted(gaps, reverse=True)

    def test_small_budget_buys_partial_quantity(self, client):
        """Test that a budget below the first item's full cost buys fewer units than the gap."""
        data = client.get("/api/restocking/recommendations?budget=100").json()

        assert len(data["items"]) > 0
        assert data["items"][0]["quantity"] < data["items"][0]["forecast_gap"]

    def test_negative_budget_rejected(self, client):
        """Test that a negative budget is rejected by validation."""
        response = client.get("/api/restocking/recommendations?budget=-5")
        assert response.status_code == 422

    @pytest.mark.parametrize("value", ["nan", "inf"])
    def test_non_finite_budget_rejected(self, client, value):
        """Test that nan/inf budgets are rejected instead of crashing the server."""
        response = client.get(f"/api/restocking/recommendations?budget={value}")
        assert response.status_code == 422

    def test_ordering_reduces_later_recommendations(self, client):
        """Test that units already ordered no longer count toward the open gap."""
        first = self._first_line(client)
        client.post("/api/restock-orders",
                    json={"items": [{"item_sku": first["item_sku"], "quantity": first["forecast_gap"]}]})

        max_budget = client.get("/api/restocking/recommendations?budget=0").json()["max_budget"]
        after = client.get(f"/api/restocking/recommendations?budget={max_budget}").json()
        assert first["item_sku"] not in [l["item_sku"] for l in after["items"]]

    def _first_line(self, client):
        max_budget = client.get("/api/restocking/recommendations?budget=0").json()["max_budget"]
        return client.get(f"/api/restocking/recommendations?budget={max_budget}").json()["items"][0]


class TestRestockOrders:
    """Test suite for submitting and listing restock orders."""

    def _recommended_sku(self, client):
        max_budget = client.get("/api/restocking/recommendations?budget=0").json()["max_budget"]
        return client.get(f"/api/restocking/recommendations?budget={max_budget}").json()["items"]

    def test_create_order(self, client):
        """Test placing an order uses server-side prices and the max item lead time."""
        lines = self._recommended_sku(client)
        payload = {"items": [{"item_sku": l["item_sku"], "quantity": 2} for l in lines]}

        response = client.post("/api/restock-orders", json=payload)
        assert response.status_code == 201

        order = response.json()
        assert order["id"].startswith("RSO-")
        assert order["status"] == "Submitted"
        assert order["lead_time_days"] == max(l["lead_time_days"] for l in lines)
        assert abs(order["total_cost"] - sum(2 * l["unit_cost"] for l in lines)) < 0.01
        for item in order["items"]:
            assert "expected_delivery_date" in item
            assert item["lead_time_days"] > 0

    def test_client_cannot_set_price(self, client):
        """Test that extra client-supplied price fields are ignored."""
        sku = self._recommended_sku(client)[0]
        payload = {"items": [{"item_sku": sku["item_sku"], "quantity": 1, "unit_cost": 0.01}]}

        order = client.post("/api/restock-orders", json=payload).json()
        assert order["items"][0]["unit_cost"] == sku["unit_cost"]

    def test_create_order_empty_items(self, client):
        """Test that an empty order returns 400."""
        response = client.post("/api/restock-orders", json={"items": []})
        assert response.status_code == 400
        assert "detail" in response.json()

    def test_create_order_duplicate_sku(self, client):
        """Test that the same SKU twice in one order returns 400."""
        sku = self._recommended_sku(client)[0]["item_sku"]
        response = client.post("/api/restock-orders", json={"items": [
            {"item_sku": sku, "quantity": 1}, {"item_sku": sku, "quantity": 1}]})
        assert response.status_code == 400

    def test_create_order_exceeding_gap(self, client):
        """Test that ordering more than the open forecast gap returns 400."""
        line = self._recommended_sku(client)[0]
        response = client.post("/api/restock-orders", json={"items": [
            {"item_sku": line["item_sku"], "quantity": line["forecast_gap"] + 1}]})
        assert response.status_code == 400

    def test_create_order_unknown_sku(self, client):
        """Test that an unknown SKU returns 400."""
        response = client.post("/api/restock-orders",
                               json={"items": [{"item_sku": "NOPE-000", "quantity": 1}]})
        assert response.status_code == 400
        assert "unknown sku" in response.json()["detail"].lower()

    @pytest.mark.parametrize("quantity", [0, -3])
    def test_create_order_non_positive_quantity(self, client, quantity):
        """Test that zero or negative quantities return 400."""
        sku = self._recommended_sku(client)[0]["item_sku"]
        response = client.post("/api/restock-orders",
                               json={"items": [{"item_sku": sku, "quantity": quantity}]})
        assert response.status_code == 400

    def test_orders_listed_newest_first(self, client):
        """Test that GET returns submitted orders with the newest first."""
        assert client.get("/api/restock-orders").json() == []

        sku = self._recommended_sku(client)[0]["item_sku"]
        first = client.post("/api/restock-orders", json={"items": [{"item_sku": sku, "quantity": 1}]}).json()
        second = client.post("/api/restock-orders", json={"items": [{"item_sku": sku, "quantity": 2}]}).json()

        listed = client.get("/api/restock-orders").json()
        assert [o["id"] for o in listed] == [second["id"], first["id"]]

    def test_restock_orders_not_in_historical_orders(self, client):
        """Test that submitted restock orders don't leak into /api/orders."""
        before = len(client.get("/api/orders").json())
        sku = self._recommended_sku(client)[0]["item_sku"]
        client.post("/api/restock-orders", json={"items": [{"item_sku": sku, "quantity": 1}]})

        assert len(client.get("/api/orders").json()) == before
