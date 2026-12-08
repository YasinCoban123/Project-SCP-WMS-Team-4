from pydantic import BaseModel, ConfigDict, Field
from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone


class ShipmentCreate(BaseModel):

    model_config = ConfigDict(str_strip_whitespace=True)
    reference: str = Field(min_length=1)
    order_id: int
    shipment_date: datetime
    shipment_type: str
    shipment_status: str
    carrier_name: str
    shipping_method: str
    payment_type: str


router = APIRouter()

shipments = {}


@router.get("/v2/shipments")
def get_all_shipments():
    return list(shipments.values())


@router.get("/v2/shipments/{shipment_id}")
def get_shipment(shipment_id: int):
    shipment = shipments.get(shipment_id)

    if shipment is None:
        raise HTTPException(status_code=404, detail="Shipment not found")

    return shipment


@router.post("/v2/shipments", status_code=201)
def create_shipment(shipment: ShipmentCreate):
    new_id = max(shipments, default=0) + 1
    now = datetime.now(timezone.utc)

    record = {
        "id": new_id,
        **shipment.model_dump(),
        "created_at": now,
        "updated_at": now,
    }

    shipments[new_id] = record
    return record


@router.put("/v2/shipments/{shipment_id}")
def update_shipment(shipment_id: int, shipment: ShipmentCreate):
    existing_shipment = shipments.get(shipment_id)

    if existing_shipment is None:
        raise HTTPException(status_code=404, detail="Shipment not found")

    existing_shipment.update(shipment.model_dump())
    existing_shipment["updated_at"] = datetime.now(timezone.utc)
    return existing_shipment


@router.delete("/v2/shipments/{shipment_id}", status_code=204)
def delete_shipment(shipment_id: int):
    removed_shipment = shipments.pop(shipment_id, None)

    if removed_shipment is None:
        raise HTTPException(status_code=404, detail="Shipment not found")
