from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict

from auth import check_api_key
from db import db, get_timestamp
from locations import locations


# Zelfde als ORDER_ITEM_TYPES in v1.
# Niet strict, want de v1 tests sturen item_id als tekst ("1"), dat wordt dan 1
class TransferItem(BaseModel):
    item_id: int
    amount: int


# Zelfde velden en types als REQUIRED_FIELDS en FIELD_TYPES in v1
class Transfer(BaseModel):
    model_config = ConfigDict(strict=True)

    id: int
    reference: str
    from_location_id: int
    to_location_id: int
    items: list[TransferItem]


# Zelfde class en methodes als models/transfers.py en models/transfer_items.py in v1,
# alleen staat de data nu in MongoDB in plaats van in een json bestand
class Transfers:
    def __init__(self):
        self.collection = db["transfers"]
        self.items_collection = db["transfer_items"]

    def get_transfers(self):
        transfers = list(self.collection.find({}, {"_id": 0}))
        # Haalt alle items in een keer op in plaats van per transfer
        items_by_transfer = {}
        for row in self.items_collection.find({}, {"_id": 0}):
            items_by_transfer.setdefault(row["transfer_id"], []).append(
                {"item_id": row["item_id"], "amount": row["amount"]}
            )
        for transfer in transfers:
            transfer["items"] = items_by_transfer.get(transfer["id"], [])
        return transfers

    def get_transfer(self, transfer_id):
        transfer = self.collection.find_one({"id": transfer_id}, {"_id": 0})
        if transfer is None:
            return None
        transfer["items"] = self.get_items_in_transfer(transfer_id)
        return transfer

    def get_items_in_transfer(self, transfer_id):
        rows = self.items_collection.find({"transfer_id": transfer_id}, {"_id": 0})
        return [{"item_id": row["item_id"], "amount": row["amount"]} for row in rows]

    def add_transfer(self, transfer):
        items = transfer.pop("items")
        transfer["transfer_status"] = "Scheduled"
        transfer["created_at"] = get_timestamp()
        transfer["updated_at"] = get_timestamp()
        self.collection.insert_one(transfer)
        transfer.pop("_id", None)
        self.set_items_for_transfer(transfer["id"], items)

    def update_transfer(self, transfer_id, transfer):
        items = transfer.pop("items")
        transfer["updated_at"] = get_timestamp()
        self.collection.update_one({"id": transfer_id}, {"$set": transfer})
        self.set_items_for_transfer(transfer_id, items)

    def remove_transfer(self, transfer_id):
        self.collection.delete_one({"id": transfer_id})
        self.items_collection.delete_many({"transfer_id": transfer_id})

    # Zelfde als set_items_for_transfer() in models/transfer_items.py van v1:
    # haalt de oude items weg en zet de nieuwe erin
    def set_items_for_transfer(self, transfer_id, items):
        self.items_collection.delete_many({"transfer_id": transfer_id})
        last = self.items_collection.find_one({}, {"id": 1}, sort=[("id", -1)])
        next_id = last["id"] if last else 0
        rows = []
        for item in items:
            next_id += 1
            rows.append({
                "id": next_id,
                "transfer_id": transfer_id,
                "item_id": item["item_id"],
                "amount": item["amount"],
            })
        if rows:
            self.items_collection.insert_many(rows)


transfers = Transfers()
router = APIRouter(dependencies=[Depends(check_api_key)])


# Deze checks zaten al in v2 en niet in v1, een transfer moet tussen twee bestaande en verschillende locaties gaan
def ensure_locations_exist(transfer):
    if locations.get_location(transfer.from_location_id) is None:
        raise HTTPException(status_code=404, detail="From location not found")
    if locations.get_location(transfer.to_location_id) is None:
        raise HTTPException(status_code=404, detail="To location not found")
    if transfer.from_location_id == transfer.to_location_id:
        raise HTTPException(status_code=400, detail="From and to location must be different")


# Zelfde als _move_inventory() in main.py van v1:
# haalt de voorraad weg bij de ene locatie en zet hem bij de andere
def move_inventory(item_id, from_location_id, to_location_id, amount):
    inventories = db["inventories"]

    src = inventories.find_one({"item_id": item_id, "location_id": from_location_id})
    if src is not None:
        inventories.update_one(
            {"item_id": item_id, "location_id": from_location_id},
            {"$inc": {"quantity_on_hand": -amount}, "$set": {"updated_at": get_timestamp()}},
        )

    dst = inventories.find_one({"item_id": item_id, "location_id": to_location_id})
    if dst is not None:
        inventories.update_one(
            {"item_id": item_id, "location_id": to_location_id},
            {"$inc": {"quantity_on_hand": amount}, "$set": {"updated_at": get_timestamp()}},
        )
    else:
        inventories.insert_one({
            "item_id": item_id,
            "location_id": to_location_id,
            "quantity_on_hand": amount,
            "quantity_expected": 0,
            "quantity_ordered": 0,
            "quantity_allocated": 0,
            "created_at": get_timestamp(),
            "updated_at": get_timestamp(),
        })


# Hieronder dezelfde stappen als in main.py van v1


@router.get("/v2/transfers")
def get_transfers():
    return transfers.get_transfers()


@router.get("/v2/transfers/{transfer_id}")
def get_transfer(transfer_id: int):
    transfer = transfers.get_transfer(transfer_id)
    if transfer is None:
        raise HTTPException(status_code=404, detail="Transfer not found")
    return transfer


@router.get("/v2/transfers/{transfer_id}/items")
def get_items_in_transfer(transfer_id: int):
    if transfers.get_transfer(transfer_id) is None:
        raise HTTPException(status_code=404, detail="Transfer not found")
    return transfers.get_items_in_transfer(transfer_id)


@router.post("/v2/transfers", status_code=201)
def add_transfer(transfer: Transfer):
    if transfers.get_transfer(transfer.id) is not None:
        raise HTTPException(status_code=409, detail="Transfer already exists")
    ensure_locations_exist(transfer)
    transfers.add_transfer(transfer.model_dump())
    return transfers.get_transfer(transfer.id)


@router.put("/v2/transfers/{transfer_id}")
def update_transfer(transfer_id: int, transfer: Transfer):
    # Voorkomt dat een PUT het id verandert en er dubbele id's ontstaan
    if transfer.id != transfer_id:
        raise HTTPException(status_code=400, detail="id in body must match id in URL")
    if transfers.get_transfer(transfer_id) is None:
        raise HTTPException(status_code=404, detail="Transfer not found")
    ensure_locations_exist(transfer)
    transfers.update_transfer(transfer_id, transfer.model_dump())
    return transfers.get_transfer(transfer_id)


# Zelfde als _commit_transfer() in main.py van v1:
# verplaatst de voorraad van alle items en zet de transfer op "Processed"
@router.put("/v2/transfers/{transfer_id}/commit")
def commit_transfer(transfer_id: int):
    transfer = transfers.get_transfer(transfer_id)
    if transfer is None:
        raise HTTPException(status_code=404, detail="Transfer not found")
    # Een transfer mag maar een keer verwerkt worden
    if transfer.get("transfer_status") == "Processed":
        raise HTTPException(status_code=400, detail="Transfer is already processed")

    for x in transfer["items"]:
        move_inventory(x["item_id"], transfer["from_location_id"], transfer["to_location_id"], x["amount"])

    transfers.collection.update_one(
        {"id": transfer_id},
        {"$set": {"transfer_status": "Processed", "updated_at": get_timestamp()}},
    )
    return transfers.get_transfer(transfer_id)


@router.delete("/v2/transfers/{transfer_id}")
def remove_transfer(transfer_id: int):
    if transfers.get_transfer(transfer_id) is None:
        raise HTTPException(status_code=404, detail="Transfer not found")
    transfers.remove_transfer(transfer_id)
    return {"message": "Transfer deleted"}
