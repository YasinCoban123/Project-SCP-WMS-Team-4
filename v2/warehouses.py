from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict

from auth import check_api_key
from db import db, get_timestamp


# Zelfde velden en types als REQUIRED_FIELDS en FIELD_TYPES in v1
class Warehouse(BaseModel):
    model_config = ConfigDict(strict=True)

    id: int
    code: str
    name: str
    address: str
    city: str
    zip_code: str
    province: str
    country: str
    contact_name: str
    contact_phone: str
    contact_email: str


# Zelfde class en methodes als models/warehouses.py in v1,
# alleen staat de data nu in MongoDB in plaats van in een json bestand
class Warehouses:
    def __init__(self):
        self.collection = db["warehouses"]

    def get_warehouses(self):
        return list(self.collection.find({}, {"_id": 0}))

    def get_warehouse(self, warehouse_id):
        return self.collection.find_one({"id": warehouse_id}, {"_id": 0})

    def add_warehouse(self, warehouse):
        warehouse["created_at"] = get_timestamp()
        warehouse["updated_at"] = get_timestamp()
        self.collection.insert_one(warehouse)
        warehouse.pop("_id", None)

    def update_warehouse(self, warehouse_id, warehouse):
        warehouse["updated_at"] = get_timestamp()
        self.collection.update_one({"id": warehouse_id}, {"$set": warehouse})

    def remove_warehouse(self, warehouse_id):
        self.collection.delete_one({"id": warehouse_id})


warehouses = Warehouses()
router = APIRouter(dependencies=[Depends(check_api_key)])


# Hieronder dezelfde stappen als in main.py van v1


@router.get("/v2/warehouses")
def get_warehouses():
    return warehouses.get_warehouses()


@router.get("/v2/warehouses/{warehouse_id}")
def get_warehouse(warehouse_id: int):
    warehouse = warehouses.get_warehouse(warehouse_id)
    if warehouse is None:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    return warehouse


@router.get("/v2/warehouses/{warehouse_id}/locations")
def get_locations_in_warehouse(warehouse_id: int):
    if warehouses.get_warehouse(warehouse_id) is None:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    # In v1 is dit locations.get_locations_in_warehouse()
    return list(db["locations"].find({"warehouse_id": warehouse_id}, {"_id": 0}))


@router.post("/v2/warehouses", status_code=201)
def add_warehouse(warehouse: Warehouse):
    if warehouses.get_warehouse(warehouse.id) is not None:
        raise HTTPException(status_code=409, detail="Warehouse already exists")
    new_warehouse = warehouse.model_dump()
    warehouses.add_warehouse(new_warehouse)
    return new_warehouse


@router.put("/v2/warehouses/{warehouse_id}")
def update_warehouse(warehouse_id: int, warehouse: Warehouse):
    # Voorkomt dat een PUT het id verandert en er dubbele id's ontstaan
    if warehouse.id != warehouse_id:
        raise HTTPException(status_code=400, detail="id in body must match id in URL")
    if warehouses.get_warehouse(warehouse_id) is None:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    warehouses.update_warehouse(warehouse_id, warehouse.model_dump())
    return warehouses.get_warehouse(warehouse_id)


@router.delete("/v2/warehouses/{warehouse_id}")
def remove_warehouse(warehouse_id: int):
    if warehouses.get_warehouse(warehouse_id) is None:
        raise HTTPException(status_code=404, detail="Warehouse not found")
    warehouses.remove_warehouse(warehouse_id)
    return {"message": "Warehouse deleted"}
