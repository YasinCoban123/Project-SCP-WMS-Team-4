from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict

from auth import check_api_key
from db import db, get_timestamp


# Zelfde velden en types als REQUIRED_FIELDS en FIELD_TYPES in v1
class ItemType(BaseModel):
    model_config = ConfigDict(strict=True)

    id: int
    name: str
    description: str


# Zelfde class en methodes als models/item_types.py in v1,
# alleen staat de data nu in MongoDB in plaats van in een json bestand
class ItemTypes:
    def __init__(self):
        self.collection = db["item_types"]

    def get_item_types(self):
        return list(self.collection.find({}, {"_id": 0}))

    def get_item_type(self, item_type_id):
        return self.collection.find_one({"id": item_type_id}, {"_id": 0})

    def add_item_type(self, item_type):
        item_type["created_at"] = get_timestamp()
        item_type["updated_at"] = get_timestamp()
        self.collection.insert_one(item_type)
        item_type.pop("_id", None)

    def update_item_type(self, item_type_id, item_type):
        item_type["updated_at"] = get_timestamp()
        self.collection.update_one({"id": item_type_id}, {"$set": item_type})

    def remove_item_type(self, item_type_id):
        self.collection.delete_one({"id": item_type_id})


item_types = ItemTypes()
router = APIRouter(dependencies=[Depends(check_api_key)])


# Hieronder dezelfde stappen als in main.py van v1


@router.get("/v2/item_types")
def get_item_types():
    return item_types.get_item_types()


@router.get("/v2/item_types/{item_type_id}")
def get_item_type(item_type_id: int):
    item_type = item_types.get_item_type(item_type_id)
    if item_type is None:
        raise HTTPException(status_code=404, detail="Item type not found")
    return item_type


@router.get("/v2/item_types/{item_type_id}/items")
def get_items_for_item_type(item_type_id: int):
    if item_types.get_item_type(item_type_id) is None:
        raise HTTPException(status_code=404, detail="Item type not found")
    # In v1 is dit items.get_items_for_item_type(), verplaats het als items naar Mongo gaat
    # Net als in v1 geeft dit alleen de id's van de items terug
    return [item["id"] for item in db["items"].find({"item_type_id": item_type_id}, {"_id": 0, "id": 1})]


@router.post("/v2/item_types", status_code=201)
def add_item_type(item_type: ItemType):
    if item_types.get_item_type(item_type.id) is not None:
        raise HTTPException(status_code=409, detail="Item type already exists")
    new_item_type = item_type.model_dump()
    item_types.add_item_type(new_item_type)
    return new_item_type


@router.put("/v2/item_types/{item_type_id}")
def update_item_type(item_type_id: int, item_type: ItemType):
    # Voorkomt dat een PUT het id verandert en er dubbele id's ontstaan
    if item_type.id != item_type_id:
        raise HTTPException(status_code=400, detail="id in body must match id in URL")
    if item_types.get_item_type(item_type_id) is None:
        raise HTTPException(status_code=404, detail="Item type not found")
    item_types.update_item_type(item_type_id, item_type.model_dump())
    return item_types.get_item_type(item_type_id)


@router.delete("/v2/item_types/{item_type_id}")
def remove_item_type(item_type_id: int):
    if item_types.get_item_type(item_type_id) is None:
        raise HTTPException(status_code=404, detail="Item type not found")
    item_types.remove_item_type(item_type_id)
    return {"message": "Item type deleted"}
