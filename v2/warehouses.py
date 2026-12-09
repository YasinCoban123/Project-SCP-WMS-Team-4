from pydantic import BaseModel, ConfigDict, Field
from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone


class WarehouseCreate(BaseModel):

    model_config = ConfigDict(str_strip_whitespace=True)
    code: str = Field(min_length=1)
    name: str = Field(min_length=1)
    address: str
    city: str
    zip_code: str
    province: str
    country: str
    contact_name: str
    contact_phone: str
    contact_email: str


router = APIRouter()

warehouses = {}


@router.get("/v2/warehouses")
def get_all_warehouses():
    return list(warehouses.values())


@router.get("/v2/warehouses/{warehouse_id}")
def get_warehouse(warehouse_id: int):
    warehouse = warehouses.get(warehouse_id)

    if warehouse is None:
        raise HTTPException(status_code=404, detail="Warehouse not found")

    return warehouse


@router.post("/v2/warehouses", status_code=201)
def create_warehouse(warehouse: WarehouseCreate):
    new_id = max(warehouses, default=0) + 1
    now = datetime.now(timezone.utc)

    record = {
        "id": new_id,
        **warehouse.model_dump(),
        "created_at": now,
        "updated_at": now,
    }

    warehouses[new_id] = record
    return record


@router.put("/v2/warehouses/{warehouse_id}")
def update_warehouse(warehouse_id: int, warehouse: WarehouseCreate):
    existing_warehouse = warehouses.get(warehouse_id)

    if existing_warehouse is None:
        raise HTTPException(status_code=404, detail="Warehouse not found")

    existing_warehouse.update(warehouse.model_dump())
    existing_warehouse["updated_at"] = datetime.now(timezone.utc)
    return existing_warehouse


@router.delete("/v2/warehouses/{warehouse_id}", status_code=204)
def delete_warehouse(warehouse_id: int):
    removed_warehouse = warehouses.pop(warehouse_id, None)

    if removed_warehouse is None:
        raise HTTPException(status_code=404, detail="Warehouse not found")