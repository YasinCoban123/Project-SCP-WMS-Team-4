import os
from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field
from pymongo import ReturnDocument

DB_NAME = os.getenv("MONGODB_DB", "wms")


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


def get_db(request: Request):
    return request.app.mongodb_client[DB_NAME]


async def next_id(db, name: str) -> int:
    counter = await db["counters"].find_one_and_update(
        {"_id": name},
        {"$inc": {"seq": 1}},
        upsert=True,
        return_document=ReturnDocument.AFTER,
    )
    return counter["seq"]


@router.get("/v2/warehouses")
async def get_all_warehouses(request: Request):
    db = get_db(request)
    return await db["warehouses"].find({}, {"_id": 0}).to_list(length=None)


@router.get("/v2/warehouses/{warehouse_id}")
async def get_warehouse(warehouse_id: int, request: Request):
    db = get_db(request)
    warehouse = await db["warehouses"].find_one({"id": warehouse_id}, {"_id": 0})

    if warehouse is None:
        raise HTTPException(status_code=404, detail="Warehouse not found")

    return warehouse


@router.post("/v2/warehouses", status_code=201)
async def create_warehouse(warehouse: WarehouseCreate, request: Request):
    db = get_db(request)
    now = datetime.now(timezone.utc)

    record = {
        "id": await next_id(db, "warehouses"),
        **warehouse.model_dump(),
        "created_at": now,
        "updated_at": now,
    }

    await db["warehouses"].insert_one(record)
    record.pop("_id", None)  # insert_one adds the ObjectId to the dict
    return record


@router.put("/v2/warehouses/{warehouse_id}")
async def update_warehouse(
    warehouse_id: int, warehouse: WarehouseCreate, request: Request
):
    db = get_db(request)

    updated = await db["warehouses"].find_one_and_update(
        {"id": warehouse_id},
        {"$set": {**warehouse.model_dump(), "updated_at": datetime.now(timezone.utc)}},
        projection={"_id": 0},
        return_document=ReturnDocument.AFTER,
    )

    if updated is None:
        raise HTTPException(status_code=404, detail="Warehouse not found")

    return updated


@router.delete("/v2/warehouses/{warehouse_id}", status_code=204)
async def delete_warehouse(warehouse_id: int, request: Request):
    db = get_db(request)
    result = await db["warehouses"].delete_one({"id": warehouse_id})

    if result.deleted_count == 0:
        raise HTTPException(status_code=404, detail="Warehouse not found")