from enum import Enum

from pydantic import BaseModel, ConfigDict
from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone

from .locations import locations


class TransferStatus(str, Enum):
    scheduled = "Scheduled"
    in_transit = "In Transit"
    completed = "Completed"
    cancelled = "Cancelled"


class TransferCreate(BaseModel):

    model_config = ConfigDict(str_strip_whitespace=True)
    from_location_id: int
    to_location_id: int
    transfer_status: TransferStatus = TransferStatus.scheduled


router = APIRouter()

transfers = {}


def ensure_locations_exist(transfer: TransferCreate):
    if transfer.from_location_id not in locations:
        raise HTTPException(status_code=404, detail="From location not found")

    if transfer.to_location_id not in locations:
        raise HTTPException(status_code=404, detail="To location not found")

    if transfer.from_location_id == transfer.to_location_id:
        raise HTTPException(
            status_code=422,
            detail="From and to location must be different",
        )


@router.get("/v2/transfers")
def get_all_transfers():
    return list(transfers.values())


@router.get("/v2/transfers/{transfer_id}")
def get_transfer(transfer_id: int):
    transfer = transfers.get(transfer_id)

    if transfer is None:
        raise HTTPException(status_code=404, detail="Transfer not found")

    return transfer


@router.post("/v2/transfers", status_code=201)
def create_transfer(transfer: TransferCreate):
    ensure_locations_exist(transfer)

    new_id = max(transfers, default=0) + 1
    now = datetime.now(timezone.utc)

    record = {
        "id": new_id,
        "reference": f"TRF-{new_id:06d}",
        **transfer.model_dump(),
        "created_at": now,
        "updated_at": now,
    }

    transfers[new_id] = record
    return record


@router.put("/v2/transfers/{transfer_id}")
def update_transfer(transfer_id: int, transfer: TransferCreate):
    existing_transfer = transfers.get(transfer_id)

    if existing_transfer is None:
        raise HTTPException(status_code=404, detail="Transfer not found")

    ensure_locations_exist(transfer)

    existing_transfer.update(transfer.model_dump())
    existing_transfer["updated_at"] = datetime.now(timezone.utc)
    return existing_transfer


@router.delete("/v2/transfers/{transfer_id}", status_code=204)
def delete_transfer(transfer_id: int):
    removed_transfer = transfers.pop(transfer_id, None)

    if removed_transfer is None:
        raise HTTPException(status_code=404, detail="Transfer not found")