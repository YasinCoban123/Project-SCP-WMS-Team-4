from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict

from auth import check_api_key
from db import db, get_timestamp
from warehouses import warehouses


# Zelfde velden en types als REQUIRED_FIELDS en FIELD_TYPES in v1
class Location(BaseModel):
    model_config = ConfigDict(strict=True)

    id: int
    warehouse_id: int
    code: str
    name: str


# Zelfde class en methodes als models/locations.py in v1,
# alleen staat de data nu in MongoDB in plaats van in een json bestand
class Locations:
    def __init__(self):
        self.collection = db["locations"]

    def get_locations(self):
        return list(self.collection.find({}, {"_id": 0}))

    def get_location(self, location_id):
        return self.collection.find_one({"id": location_id}, {"_id": 0})

    def add_location(self, location):
        location["created_at"] = get_timestamp()
        location["updated_at"] = get_timestamp()
        self.collection.insert_one(location)
        location.pop("_id", None)

    def update_location(self, location_id, location):
        location["updated_at"] = get_timestamp()
        self.collection.update_one({"id": location_id}, {"$set": location})

    def remove_location(self, location_id):
        self.collection.delete_one({"id": location_id})


locations = Locations()
router = APIRouter(dependencies=[Depends(check_api_key)])


# Deze check zat al in v2 en niet in v1, een location moet bij een bestaand warehouse horen
def ensure_warehouse_exists(warehouse_id):
    if warehouses.get_warehouse(warehouse_id) is None:
        raise HTTPException(status_code=404, detail="Warehouse not found")


# Hieronder dezelfde stappen als in main.py van v1


@router.get("/v2/locations")
def get_locations():
    return locations.get_locations()


@router.get("/v2/locations/{location_id}")
def get_location(location_id: int):
    location = locations.get_location(location_id)
    if location is None:
        raise HTTPException(status_code=404, detail="Location not found")
    return location


@router.post("/v2/locations", status_code=201)
def add_location(location: Location):
    if locations.get_location(location.id) is not None:
        raise HTTPException(status_code=409, detail="Location already exists")
    ensure_warehouse_exists(location.warehouse_id)
    new_location = location.model_dump()
    locations.add_location(new_location)
    return new_location


@router.put("/v2/locations/{location_id}")
def update_location(location_id: int, location: Location):
    # Voorkomt dat een PUT het id verandert en er dubbele id's ontstaan
    if location.id != location_id:
        raise HTTPException(status_code=400, detail="id in body must match id in URL")
    if locations.get_location(location_id) is None:
        raise HTTPException(status_code=404, detail="Location not found")
    ensure_warehouse_exists(location.warehouse_id)
    locations.update_location(location_id, location.model_dump())
    return locations.get_location(location_id)


@router.delete("/v2/locations/{location_id}")
def remove_location(location_id: int):
    if locations.get_location(location_id) is None:
        raise HTTPException(status_code=404, detail="Location not found")
    locations.remove_location(location_id)
    return {"message": "Location deleted"}
