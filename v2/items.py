from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict

from auth import check_api_key
from db import db, get_timestamp


# Zelfde velden en types als REQUIRED_FIELDS en FIELD_TYPES in v1
class Item(BaseModel):
    model_config = ConfigDict(strict=True)

    id: int
    code: str
    description: str
    barcode: str
    model_number: str
    commodity_code: int
    unit_weight: int | float
    item_line_id: int
    item_group_id: int
    item_type_id: int
    min_purchase_qty: int
    case_size: int
    packaging_type: str
    order_multiple: int
    supplier_id: int
    supplier_sku: str


# Zelfde class en methodes als models/items.py in v1,
# alleen staat de data nu in MongoDB in plaats van in een json bestand
class Items:
    def __init__(self):
        self.collection = db["items"]

    def get_items(self):
        return list(self.collection.find({}, {"_id": 0}))

    def get_item(self, item_id):
        return self.collection.find_one({"id": item_id}, {"_id": 0})

    def add_item(self, item):
        item["created_at"] = get_timestamp()
        item["updated_at"] = get_timestamp()
        self.collection.insert_one(item)
        item.pop("_id", None)

    def update_item(self, item_id, item):
        item["updated_at"] = get_timestamp()
        self.collection.update_one({"id": item_id}, {"$set": item})

    def remove_item(self, item_id):
        self.collection.delete_one({"id": item_id})


items = Items()
router = APIRouter(dependencies=[Depends(check_api_key)])


# Hieronder dezelfde stappen als in main.py van v1


@router.get("/v2/items")
def get_items():
    return items.get_items()


@router.get("/v2/items/{item_id}")
def get_item(item_id: int):
    item = items.get_item(item_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Item not found")
    return item


@router.get("/v2/items/{item_id}/inventory")
def get_inventories_for_item(item_id: int):
    if items.get_item(item_id) is None:
        raise HTTPException(status_code=404, detail="Item not found")
    # In v1 is dit inventories.get_inventories_for_item()
    return list(db["inventories"].find({"item_id": item_id}, {"_id": 0}))


@router.get("/v2/items/{item_id}/inventory/totals")
def get_inventory_totals_for_item(item_id: int):
    if items.get_item(item_id) is None:
        raise HTTPException(status_code=404, detail="Item not found")
    # In v1 is dit inventories.get_inventory_totals_for_item()
    # Telt de voorraad van dit item op over alle locaties
    result = {
        "total_expected": 0,
        "total_ordered": 0,
        "total_allocated": 0,
        "total_available": 0,
    }
    for x in db["inventories"].find({"item_id": item_id}, {"_id": 0}):
        result["total_expected"] += x["quantity_expected"]
        result["total_ordered"] += x["quantity_ordered"]
        result["total_allocated"] += x["quantity_allocated"]
        result["total_available"] += x["quantity_on_hand"] - x["quantity_allocated"]
    return result


@router.post("/v2/items", status_code=201)
def add_item(item: Item):
    if items.get_item(item.id) is not None:
        raise HTTPException(status_code=409, detail="Item already exists")
    new_item = item.model_dump()
    items.add_item(new_item)
    return new_item


@router.put("/v2/items/{item_id}")
def update_item(item_id: int, item: Item):
    # Voorkomt dat een PUT het id verandert en er dubbele id's ontstaan
    if item.id != item_id:
        raise HTTPException(status_code=400, detail="id in body must match id in URL")
    if items.get_item(item_id) is None:
        raise HTTPException(status_code=404, detail="Item not found")
    items.update_item(item_id, item.model_dump())
    return items.get_item(item_id)


@router.delete("/v2/items/{item_id}")
def remove_item(item_id: int):
    if items.get_item(item_id) is None:
        raise HTTPException(status_code=404, detail="Item not found")
    items.remove_item(item_id)
    return {"message": "Item deleted"}
