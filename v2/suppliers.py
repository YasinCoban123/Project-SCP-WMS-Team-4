from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict

from auth import check_api_key
from db import db, get_timestamp


# Zelfde velden en types als REQUIRED_FIELDS en FIELD_TYPES in v1
class Supplier(BaseModel):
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
    phone_number: str
    reference: str


# Zelfde class en methodes als models/suppliers.py in v1,
# alleen staat de data nu in MongoDB in plaats van in een json bestand
class Suppliers:
    def __init__(self):
        self.collection = db["suppliers"]

    def get_suppliers(self):
        return list(self.collection.find({}, {"_id": 0}))

    def get_supplier(self, supplier_id):
        return self.collection.find_one({"id": supplier_id}, {"_id": 0})

    def add_supplier(self, supplier):
        supplier["created_at"] = get_timestamp()
        supplier["updated_at"] = get_timestamp()
        self.collection.insert_one(supplier)
        supplier.pop("_id", None)

    def update_supplier(self, supplier_id, supplier):
        supplier["updated_at"] = get_timestamp()
        self.collection.update_one({"id": supplier_id}, {"$set": supplier})

    def remove_supplier(self, supplier_id):
        self.collection.delete_one({"id": supplier_id})


suppliers = Suppliers()
router = APIRouter(dependencies=[Depends(check_api_key)])


# Hieronder dezelfde stappen als in main.py van v1


@router.get("/v2/suppliers")
def get_suppliers():
    return suppliers.get_suppliers()


@router.get("/v2/suppliers/{supplier_id}")
def get_supplier(supplier_id: int):
    supplier = suppliers.get_supplier(supplier_id)
    if supplier is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    return supplier


@router.get("/v2/suppliers/{supplier_id}/items")
def get_items_for_supplier(supplier_id: int):
    if suppliers.get_supplier(supplier_id) is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    # In v1 is dit items.get_items_for_supplier(), verplaats het als items naar Mongo gaat
    return list(db["items"].find({"supplier_id": supplier_id}, {"_id": 0}))


@router.post("/v2/suppliers", status_code=201)
def add_supplier(supplier: Supplier):
    if suppliers.get_supplier(supplier.id) is not None:
        raise HTTPException(status_code=409, detail="Supplier already exists")
    new_supplier = supplier.model_dump()
    suppliers.add_supplier(new_supplier)
    return new_supplier


@router.put("/v2/suppliers/{supplier_id}")
def update_supplier(supplier_id: int, supplier: Supplier):
    # Voorkomt dat een PUT het id verandert en er dubbele id's ontstaan
    if supplier.id != supplier_id:
        raise HTTPException(status_code=400, detail="id in body must match id in URL")
    if suppliers.get_supplier(supplier_id) is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    suppliers.update_supplier(supplier_id, supplier.model_dump())
    return suppliers.get_supplier(supplier_id)


@router.delete("/v2/suppliers/{supplier_id}")
def remove_supplier(supplier_id: int):
    if suppliers.get_supplier(supplier_id) is None:
        raise HTTPException(status_code=404, detail="Supplier not found")
    suppliers.remove_supplier(supplier_id)
    return {"message": "Supplier deleted"}
