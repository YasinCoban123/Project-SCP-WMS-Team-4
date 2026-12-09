from pydantic import BaseModel, ConfigDict, Field
from fastapi import APIRouter, HTTPException, Request
from datetime import datetime, timezone

from warehouses import DB_NAME


class LocationCreate(BaseModel):

    model_config = ConfigDict(str_strip_whitespace=True)
    warehouse_id: int
    code: str = Field(min_length=1)
    name: str = Field(min_length=1)


router = APIRouter()

locations = {}


async def ensure_warehouse_exists(request: Request, warehouse_id: int):
    db = request.app.mongodb_client[DB_NAME]
    warehouse = await db["warehouses"].find_one({"id": warehouse_id})

    if warehouse is None:
        raise HTTPException(status_code=404, detail="Warehouse not found")


@router.get("/v2/locations")
def get_all_locations():
    return list(locations.values())


@router.get("/v2/locations/{location_id}")
def get_location(location_id: int):
    location = locations.get(location_id)

    if location is None:
        raise HTTPException(status_code=404, detail="Location not found")

    return location


@router.post("/v2/locations", status_code=201)
async def create_location(location: LocationCreate, request: Request):
    await ensure_warehouse_exists(request, location.warehouse_id)

    new_id = max(locations, default=0) + 1
    now = datetime.now(timezone.utc)

    record = {
        "id": new_id,
        **location.model_dump(),
        "created_at": now,
        "updated_at": now,
    }

    locations[new_id] = record
    return record


@router.put("/v2/locations/{location_id}")
async def update_location(
    location_id: int, location: LocationCreate, request: Request
):
    existing_location = locations.get(location_id)

    if existing_location is None:
        raise HTTPException(status_code=404, detail="Location not found")

    await ensure_warehouse_exists(request, location.warehouse_id)

    existing_location.update(location.model_dump())
    existing_location["updated_at"] = datetime.now(timezone.utc)
    return existing_location


@router.delete("/v2/locations/{location_id}", status_code=204)
def delete_location(location_id: int):
    removed_location = locations.pop(location_id, None)

    if removed_location is None:
        raise HTTPException(status_code=404, detail="Location not found")