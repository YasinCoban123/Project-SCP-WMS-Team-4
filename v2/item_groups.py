from pydantic import BaseModel, ConfigDict, Field
from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone


class ItemGroupCreate(BaseModel):

    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1)
    description: str


item_groups = {}

router = APIRouter()


@router.get("/v2/item_groups")
def get_item_groups():
    return list(item_groups.values())


@router.get("/v2/item_groups/{item_group_id}")
def get_item_group(item_group_id: int):
    item_group = item_groups.get(item_group_id)

    if item_group is None:
        raise HTTPException(status_code=404, detail="Item group not found")

    return item_group


@router.post("/v2/item_groups", status_code=201)
def create_item_group(item_group: ItemGroupCreate):
    new_id = max(item_groups, default=0) + 1
    now = datetime.now(timezone.utc)

    record = {
        "id": new_id,
        **item_group.model_dump(),
        "created_at": now,
        "updated_at": now,
    }

    item_groups[new_id] = record
    return record


@router.put("/v2/item_groups/{item_group_id}")
def update_item_group(item_group_id: int, item_group: ItemGroupCreate):
    existing_item_group = item_groups.get(item_group_id)

    if existing_item_group is None:
        raise HTTPException(status_code=404, detail="Item group not found")

    existing_item_group.update(item_group.model_dump())
    existing_item_group["updated_at"] = datetime.now(timezone.utc)
    return existing_item_group


@router.delete("/v2/item_groups/{item_group_id}", status_code=204)
def delete_item_group(item_group_id: int):
    if item_groups.pop(item_group_id, None) is None:
        raise HTTPException(status_code=404, detail="Item group not found")