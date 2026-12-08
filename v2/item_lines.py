from pydantic import BaseModel, ConfigDict, Field
from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone


class ItemLineCreate(BaseModel):

    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1)
    description: str


item_lines = {}

router = APIRouter()


@router.get("/v2/item_lines")
def get_item_lines():
    return list(item_lines.values())


@router.get("/v2/item_lines/{item_line_id}")
def get_item_line(item_line_id: int):
    item_line = item_lines.get(item_line_id)

    if item_line is None:
        raise HTTPException(status_code=404, detail="Item line not found")

    return item_line


@router.post("/v2/item_lines", status_code=201)
def create_item_line(item_line: ItemLineCreate):
    new_id = max(item_lines, default=0) + 1
    now = datetime.now(timezone.utc)

    record = {
        "id": new_id,
        **item_line.model_dump(),
        "created_at": now,
        "updated_at": now,
    }

    item_lines[new_id] = record
    return record


@router.put("/v2/item_lines/{item_line_id}")
def update_item_line(item_line_id: int, item_line: ItemLineCreate):
    existing_item_line = item_lines.get(item_line_id)

    if existing_item_line is None:
        raise HTTPException(status_code=404, detail="Item line not found")

    existing_item_line.update(item_line.model_dump())
    existing_item_line["updated_at"] = datetime.now(timezone.utc)
    return existing_item_line


@router.delete("/v2/item_lines/{item_line_id}", status_code=204)
def delete_item_line(item_line_id: int):
    if item_lines.pop(item_line_id, None) is None:
        raise HTTPException(status_code=404, detail="Item line not found")