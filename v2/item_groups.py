from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict

from auth import check_api_key
from db import db, get_timestamp


# Zelfde velden en types als REQUIRED_FIELDS en FIELD_TYPES in v1
class ItemGroup(BaseModel):
    model_config = ConfigDict(strict=True)

    id: int
    name: str
    description: str


# Zelfde class en methodes als models/item_groups.py in v1,
# alleen staat de data nu in MongoDB in plaats van in een json bestand
class ItemGroups:
    def __init__(self):
        self.collection = db["item_groups"]

    def get_item_groups(self):
        return list(self.collection.find({}, {"_id": 0}))

    def get_item_group(self, item_group_id):
        return self.collection.find_one({"id": item_group_id}, {"_id": 0})

    def add_item_group(self, item_group):
        item_group["created_at"] = get_timestamp()
        item_group["updated_at"] = get_timestamp()
        self.collection.insert_one(item_group)
        item_group.pop("_id", None)

    def update_item_group(self, item_group_id, item_group):
        item_group["updated_at"] = get_timestamp()
        self.collection.update_one({"id": item_group_id}, {"$set": item_group})

    def remove_item_group(self, item_group_id):
        self.collection.delete_one({"id": item_group_id})


item_groups = ItemGroups()
router = APIRouter(dependencies=[Depends(check_api_key)])


# Hieronder dezelfde stappen als in main.py van v1


@router.get("/v2/item_groups")
def get_item_groups():
    return item_groups.get_item_groups()


@router.get("/v2/item_groups/{item_group_id}")
def get_item_group(item_group_id: int):
    item_group = item_groups.get_item_group(item_group_id)
    if item_group is None:
        raise HTTPException(status_code=404, detail="Item group not found")
    return item_group


@router.get("/v2/item_groups/{item_group_id}/items")
def get_items_for_item_group(item_group_id: int):
    if item_groups.get_item_group(item_group_id) is None:
        raise HTTPException(status_code=404, detail="Item group not found")
    # In v1 is dit items.get_items_for_item_group(), verplaats het als items naar Mongo gaat
    # Net als in v1 geeft dit alleen de id's van de items terug
    return [item["id"] for item in db["items"].find({"item_group_id": item_group_id}, {"_id": 0, "id": 1})]


@router.post("/v2/item_groups", status_code=201)
def add_item_group(item_group: ItemGroup):
    if item_groups.get_item_group(item_group.id) is not None:
        raise HTTPException(status_code=409, detail="Item group already exists")
    new_item_group = item_group.model_dump()
    item_groups.add_item_group(new_item_group)
    return new_item_group


@router.put("/v2/item_groups/{item_group_id}")
def update_item_group(item_group_id: int, item_group: ItemGroup):
    # Voorkomt dat een PUT het id verandert en er dubbele id's ontstaan
    if item_group.id != item_group_id:
        raise HTTPException(status_code=400, detail="id in body must match id in URL")
    if item_groups.get_item_group(item_group_id) is None:
        raise HTTPException(status_code=404, detail="Item group not found")
    item_groups.update_item_group(item_group_id, item_group.model_dump())
    return item_groups.get_item_group(item_group_id)


@router.delete("/v2/item_groups/{item_group_id}")
def remove_item_group(item_group_id: int):
    if item_groups.get_item_group(item_group_id) is None:
        raise HTTPException(status_code=404, detail="Item group not found")
    item_groups.remove_item_group(item_group_id)
    return {"message": "Item group deleted"}
