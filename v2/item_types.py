from pydantic import BaseModel, ConfigDict, Field
from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone


class ItemTypeCreate(BaseModel):

    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1)
    description: str
    
item_types = {
        1: {"id": 1, "name": "Single", "description": "Packaging for one item"}
    }

router = APIRouter()

@router.get("/v2/item_types")
def get_item_types():
    return list(item_types.values())

@router.get("/v2/item_types/{item_type_id}")
def get_item_type(item_type_id: int):
    
    item_type = item_types.get(item_type_id)

    if item_type is None:
        raise HTTPException(status_code=404, detail="Item type not found")

    return item_type


@router.post("/v2/item_types/", status_code=201)
def create_item_type(item_type: ItemTypeCreate):
    new_id = max(item_types, default=0) +1
    record = {"id": new_id, **item_type.model_dump()}
    now = datetime.now(timezone.utc)
    record["created_at"] = now
    record["updated_at"] = now
    item_types[new_id] =record
    return record

@router.put("/v2/item_types/{item_type_id}")
def update_item_type(item_type_id: int, item_type: ItemTypeCreate):

    existing_item_type = item_types.get(item_type_id)

    if existing_item_type is None:
        raise HTTPException(status_code=404, detail="Item type not found")
    
    existing_item_type.update(item_type.model_dump())
    existing_item_type["updated_at"] = datetime.now(timezone.utc)
    return existing_item_type


@router.delete("/v2/item_types/{item_type_id}", status_code=204)
def delete_item_type(item_type_id: int):
    if item_types.pop(item_type_id, None) is None:
        raise HTTPException(status_code=404, detail="Item type not found")