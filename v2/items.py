from pydantic import BaseModel, ConfigDict, Field
from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone


class ItemCreate(BaseModel):

    model_config = ConfigDict(str_strip_whitespace=True)
    code: str = Field(min_length=1)
    description: str
    barcode: str
    model_number: str
    commodity_code: int
    unit_weight: float
    item_line_id: int
    item_group_id: int
    item_type_id: int
    min_purchase_qty: int
    case_size: int
    packaging_type: str
    order_multiple: int
    supplier_id: int
    supplier_sku: str


items = {}

router = APIRouter()


@router.get("/v2/items")
def get_items():
    return list(items.values())


@router.get("/v2/items/{item_id}")
def get_item(item_id: int):
    item = items.get(item_id)

    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")

    return item


@router.post("/v2/items", status_code=201)
def create_item(item: ItemCreate):
    new_id = max(items, default=0) + 1
    now = datetime.now(timezone.utc)

    record = {
        "id": new_id,
        **item.model_dump(),
        "created_at": now,
        "updated_at": now,
    }

    items[new_id] = record
    return record


@router.put("/v2/items/{item_id}")
def update_item(item_id: int, item: ItemCreate):
    existing_item = items.get(item_id)

    if existing_item is None:
        raise HTTPException(status_code=404, detail="Item not found")

    existing_item.update(item.model_dump())
    existing_item["updated_at"] = datetime.now(timezone.utc)
    return existing_item


@router.delete("/v2/items/{item_id}", status_code=204)
def delete_item(item_id: int):
    if items.pop(item_id, None) is None:
        raise HTTPException(status_code=404, detail="Item not found")