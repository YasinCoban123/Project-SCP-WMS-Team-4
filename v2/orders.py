from pydantic import BaseModel, ConfigDict, Field
from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone


class OrderCreate(BaseModel):
    client_id: int
    order_date: datetime
    request_date: datetime
    reference: str
    customer_po_number: str
    order_status: str
    shipping_notes: str | None
    warehouse_id: int
    ship_to_client_id: int
    bill_to_client_id: int



router = APIRouter()

orders = {}

@router.get("/v2/orders")
def get_all_orders():
    return list(orders.values())


@router.get("/v2/orders/{order_id}")
def get_order(order_id: int):
    order = orders.get(order_id)

    if order is None:
        raise HTTPException(status_code=404, detail="Order not found")

    return order

@router.post("/v2/orders", status_code=201)
def create_order(order: OrderCreate):
    new_id = max(orders, default=0) + 1
    now = datetime.now(timezone.utc)

    record = {
        "id": new_id,
        **order.model_dump(),
        "created_at": now,
        "updated_at": now,
    }

    orders[new_id] = record
    return record


@router.put("/v2/orders/{order_id}")
def update_order(order_id: int, order: OrderCreate):
    existing_order = orders.get(order_id)

    if existing_order is None:
        raise HTTPException(status_code=404, detail="Order not found")

    existing_order.update(order.model_dump())
    existing_order["updated_at"] = datetime.now(timezone.utc)
    return existing_order


@router.delete("/v2/orders/{order_id}", status_code=204)
def delete_order(order_id: int):
    removed_order = orders.pop(order_id, None)

    if removed_order is None:
        raise HTTPException(status_code=404, detail="Order not found")