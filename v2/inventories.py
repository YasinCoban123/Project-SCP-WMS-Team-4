from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Response
from pydantic import BaseModel


class InventoryCreate(BaseModel):
    item_id: int
    location_id: int
    minimum_stock: int = 10
    quantity_on_hand: int
    quantity_expected: int
    quantity_ordered: int
    quantity_allocated: int


router = APIRouter(prefix="/v2/inventories")
inventories = {}


@router.get("")
def get_all_inventories():
    return list(inventories.values())


@router.get("/{item_id}/{location_id}")
def get_inventory(item_id: int, location_id: int):
    inventory = inventories.get((item_id, location_id))

    if inventory is None:
        raise HTTPException(status_code=404, detail="Inventory not found")

    return inventory


@router.post("", status_code=201)
def create_inventory(inventory: InventoryCreate):
    key = (inventory.item_id, inventory.location_id)

    if key in inventories:
        raise HTTPException(
            status_code=409,
            detail="Inventory already exists for this item and location",
        )

    now = datetime.now(timezone.utc)
    record = {**inventory.model_dump(), "created_at": now, "updated_at": now,}

    inventories[key] = record
    return record


@router.put("/{item_id}/{location_id}")
def update_inventory(item_id: int, location_id: int, inventory: InventoryCreate):
    key = (item_id, location_id)

    if (inventory.item_id, inventory.location_id) != key:
        raise HTTPException(
            status_code=400,
            detail="Item ID and location ID must match the URL",
        )

    existing_inventory = inventories.get(key)

    if existing_inventory is None:
        raise HTTPException(status_code=404, detail="Inventory not found")

    existing_inventory.update(inventory.model_dump())
    existing_inventory["updated_at"] = datetime.now(timezone.utc)
    return existing_inventory


@router.delete("/{item_id}/{location_id}", status_code=204)
def delete_inventory(item_id: int, location_id: int):
    if inventories.pop((item_id, location_id), None) is None:
        raise HTTPException(status_code=404, detail="Inventory not found")

    return Response(status_code=204)