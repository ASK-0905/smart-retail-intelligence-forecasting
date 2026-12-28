"""Stage 10: Inventory Optimization & Reorder Recommendations.

Translates forecasted demand into practical inventory planning metrics:
- Reorder Point (ROP) = (avg_daily_demand * lead_time_days) + safety_stock
- Inventory Position = current_stock + incoming_po_qty
- Recommended Order Quantity = max(0, target_stock - inventory_position)
- Alert status: LOW_STOCK, OVERSTOCK, or HEALTHY

Note: These calculations are planning heuristics based on forecasted demand,
not guaranteed optimal quantities.
"""

from dataclasses import asdict, dataclass


@dataclass
class InventoryRecommendation:
    store_nbr: int
    product_id: int
    current_stock: float
    incoming_po_qty: float
    forecasted_daily_demand: float
    lead_time_days: int
    safety_stock: float
    reorder_point: float
    recommended_order_qty: float
    status: str
    risk_level: str

    def to_dict(self) -> dict:
        return asdict(self)


def calculate_inventory_recommendation(
    store_nbr: int,
    product_id: int,
    current_stock: float,
    forecasted_daily_demand: float,
    lead_time_days: int = 7,
    safety_stock: float | None = None,
    incoming_po_qty: float = 0.0,
    target_cover_days: int = 30,
    overstock_cover_days: int = 60,
) -> InventoryRecommendation:
    """Compute reorder point, order quantity, alert status, and risk level."""
    daily_demand = max(0.0, float(forecasted_daily_demand))
    stock = max(0.0, float(current_stock))
    incoming = max(0.0, float(incoming_po_qty))
    lead_time = max(1, int(lead_time_days))

    # Default safety stock = 20% of lead-time demand if not provided
    lead_time_demand = daily_demand * lead_time
    computed_safety = (
        float(safety_stock) if safety_stock is not None else round(0.2 * lead_time_demand, 2)
    )

    reorder_point = round(lead_time_demand + computed_safety, 2)
    inventory_position = stock + incoming
    target_stock = (daily_demand * target_cover_days) + computed_safety

    if inventory_position <= reorder_point:
        recommended_qty = round(max(0.0, target_stock - inventory_position), 2)
        status = "LOW_STOCK"
        risk_level = "HIGH" if stock <= computed_safety else "MEDIUM"
    elif daily_demand > 0 and inventory_position > (daily_demand * overstock_cover_days):
        recommended_qty = 0.0
        status = "OVERSTOCK"
        risk_level = "LOW"
    else:
        recommended_qty = 0.0
        status = "HEALTHY"
        risk_level = "LOW"

    return InventoryRecommendation(
        store_nbr=store_nbr,
        product_id=product_id,
        current_stock=round(stock, 2),
        incoming_po_qty=round(incoming, 2),
        forecasted_daily_demand=round(daily_demand, 2),
        lead_time_days=lead_time,
        safety_stock=round(computed_safety, 2),
        reorder_point=reorder_point,
        recommended_order_qty=recommended_qty,
        status=status,
        risk_level=risk_level,
    )


if __name__ == "__main__":
    sample = calculate_inventory_recommendation(
        store_nbr=1,
        product_id=10,
        current_stock=120,
        forecasted_daily_demand=25.0,
        lead_time_days=7,
        incoming_po_qty=30,
    )
    print(sample.to_dict())
