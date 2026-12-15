from fastapi import APIRouter, Body, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from auth import check_api_key
from db import db, get_timestamp


# Zelfde als ORDER_ITEM_TYPES in v1.
# Niet strict, net als bij transfers, zodat item_id als tekst ("1") ook 1 wordt
class ShipmentItem(BaseModel):
    item_id: int
    amount: int


# Zelfde velden en types als REQUIRED_FIELDS en FIELD_TYPES in v1.
# In v1 was items niet verplicht, maar een shipment zonder items kan niet, dus hier moet er minstens een item zijn
class Shipment(BaseModel):
    model_config = ConfigDict(strict=True)

    id: int
    reference: str
    order_id: int
    shipment_date: str
    shipment_type: str
    shipment_status: str
    carrier_name: str
    shipping_method: str
    payment_type: str
    items: list[ShipmentItem] = Field(min_length=1)


# Zelfde class en methodes als models/shipments.py en models/shipment_items.py in v1,
# alleen staat de data nu in MongoDB in plaats van in een json bestand
class Shipments:
    def __init__(self):
        self.collection = db["shipments"]
        self.items_collection = db["shipment_items"]

    def get_shipments(self):
        shipments = list(self.collection.find({}, {"_id": 0}))
        # Haalt alle items in een keer op in plaats van per shipment, net als in v1
        items_by_shipment = {}
        for row in self.items_collection.find({}, {"_id": 0}):
            items_by_shipment.setdefault(row["shipment_id"], []).append(
                {"item_id": row["item_id"], "amount": row["amount"]}
            )
        for shipment in shipments:
            shipment["items"] = items_by_shipment.get(shipment["id"], [])
        return shipments

    def get_shipment(self, shipment_id):
        shipment = self.collection.find_one({"id": shipment_id}, {"_id": 0})
        if shipment is None:
            return None
        shipment["items"] = self.get_items_in_shipment(shipment_id)
        return shipment

    def get_items_in_shipment(self, shipment_id):
        rows = self.items_collection.find({"shipment_id": shipment_id}, {"_id": 0})
        return [{"item_id": row["item_id"], "amount": row["amount"]} for row in rows]

    # Een shipment hoort bij een order (shipment.order_id), daarom is dit een lijst met een id of leeg
    def get_order_ids_in_shipment(self, shipment_id):
        shipment = self.collection.find_one({"id": shipment_id}, {"_id": 0, "order_id": 1})
        if shipment is None or shipment.get("order_id") is None:
            return []
        return [shipment["order_id"]]

    def add_shipment(self, shipment):
        items = shipment.pop("items")
        shipment["created_at"] = get_timestamp()
        shipment["updated_at"] = get_timestamp()
        self.collection.insert_one(shipment)
        shipment.pop("_id", None)
        # Anders dan in v1 telt dit de items ook op bij quantity_ordered,
        # anders zakt de voorraad weg als de items later aangepast of verwijderd worden
        self.update_items_in_shipment(shipment["id"], items)

    def update_shipment(self, shipment_id, shipment):
        items = shipment.pop("items")
        shipment["updated_at"] = get_timestamp()
        self.collection.update_one({"id": shipment_id}, {"$set": shipment})
        self.update_items_in_shipment(shipment_id, items)

    # Zelfde als update_items_in_shipment() in v1:
    # vervangt de items en past quantity_ordered in de voorraad aan met het verschil
    def update_items_in_shipment(self, shipment_id, items):
        current_by_item = {x["item_id"]: x["amount"] for x in self.get_items_in_shipment(shipment_id)}
        new_by_item = {x["item_id"]: x["amount"] for x in items}

        for item_id, new_amount in new_by_item.items():
            delta = new_amount - current_by_item.get(item_id, 0)
            if delta != 0:
                apply_ordered_delta(item_id, delta)
        for item_id, old_amount in current_by_item.items():
            if item_id not in new_by_item:
                apply_ordered_delta(item_id, -old_amount)

        self.set_items_for_shipment(shipment_id, items)

    # Zelfde als update_orders_in_shipment() in v1: het eerste id wordt de order, een lege lijst haalt de order weg
    def update_orders_in_shipment(self, shipment_id, order_ids):
        self.collection.update_one(
            {"id": shipment_id},
            {"$set": {"order_id": order_ids[0] if order_ids else None, "updated_at": get_timestamp()}},
        )

    def remove_shipment(self, shipment_id):
        # Anders dan in v1 haalt dit de items eerst weg uit quantity_ordered, en daarna uit shipment_items
        self.update_items_in_shipment(shipment_id, [])
        self.collection.delete_one({"id": shipment_id})

    # Zelfde als set_items_for_shipment() in models/shipment_items.py van v1:
    # haalt de oude items weg en zet de nieuwe erin
    def set_items_for_shipment(self, shipment_id, items):
        self.items_collection.delete_many({"shipment_id": shipment_id})
        last = self.items_collection.find_one({}, {"id": 1}, sort=[("id", -1)])
        next_id = last["id"] if last else 0
        rows = []
        for item in items:
            next_id += 1
            rows.append({
                "id": next_id,
                "shipment_id": shipment_id,
                "item_id": item["item_id"],
                "amount": item["amount"],
            })
        if rows:
            self.items_collection.insert_many(rows)


# Zelfde als _apply_ordered_delta() in v1:
# past quantity_ordered aan op de locatie waar het meeste van dit item ligt, en nooit onder 0
def apply_ordered_delta(item_id, delta):
    inventories = list(db["inventories"].find({"item_id": item_id}))
    if not inventories:
        return
    target = max(inventories, key=lambda z: z["quantity_on_hand"])
    db["inventories"].update_one(
        {"_id": target["_id"]},
        {"$set": {"quantity_ordered": max(0, target["quantity_ordered"] + delta), "updated_at": get_timestamp()}},
    )


shipments = Shipments()
router = APIRouter(dependencies=[Depends(check_api_key)])


# Hieronder dezelfde stappen als in main.py van v1


@router.get("/v2/shipments")
def get_shipments():
    return shipments.get_shipments()


@router.get("/v2/shipments/{shipment_id}")
def get_shipment(shipment_id: int):
    shipment = shipments.get_shipment(shipment_id)
    if shipment is None:
        raise HTTPException(status_code=404, detail="Shipment not found")
    return shipment


@router.get("/v2/shipments/{shipment_id}/orders")
def get_order_ids_in_shipment(shipment_id: int):
    if shipments.get_shipment(shipment_id) is None:
        raise HTTPException(status_code=404, detail="Shipment not found")
    return shipments.get_order_ids_in_shipment(shipment_id)


@router.get("/v2/shipments/{shipment_id}/items")
def get_items_in_shipment(shipment_id: int):
    if shipments.get_shipment(shipment_id) is None:
        raise HTTPException(status_code=404, detail="Shipment not found")
    return shipments.get_items_in_shipment(shipment_id)


@router.post("/v2/shipments", status_code=201)
def add_shipment(shipment: Shipment):
    if shipments.get_shipment(shipment.id) is not None:
        raise HTTPException(status_code=409, detail="Shipment already exists")
    shipments.add_shipment(shipment.model_dump())
    return shipments.get_shipment(shipment.id)


@router.put("/v2/shipments/{shipment_id}")
def update_shipment(shipment_id: int, shipment: Shipment):
    # Voorkomt dat een PUT het id verandert en er dubbele id's ontstaan
    if shipment.id != shipment_id:
        raise HTTPException(status_code=400, detail="id in body must match id in URL")
    if shipments.get_shipment(shipment_id) is None:
        raise HTTPException(status_code=404, detail="Shipment not found")
    shipments.update_shipment(shipment_id, shipment.model_dump())
    return shipments.get_shipment(shipment_id)


# De body is een lijst met order id's, bijvoorbeeld [3]
@router.put("/v2/shipments/{shipment_id}/orders")
def update_orders_in_shipment(shipment_id: int, order_ids: list[int] = Body()):
    if shipments.get_shipment(shipment_id) is None:
        raise HTTPException(status_code=404, detail="Shipment not found")
    shipments.update_orders_in_shipment(shipment_id, order_ids)
    return shipments.get_shipment(shipment_id)


# De body is een lijst met items, bijvoorbeeld [{"item_id": 1, "amount": 5}]
@router.put("/v2/shipments/{shipment_id}/items")
def update_items_in_shipment(shipment_id: int, items: list[ShipmentItem] = Body(min_length=1)):
    if shipments.get_shipment(shipment_id) is None:
        raise HTTPException(status_code=404, detail="Shipment not found")
    shipments.update_items_in_shipment(shipment_id, [item.model_dump() for item in items])
    return shipments.get_shipment(shipment_id)


@router.delete("/v2/shipments/{shipment_id}")
def remove_shipment(shipment_id: int):
    if shipments.get_shipment(shipment_id) is None:
        raise HTTPException(status_code=404, detail="Shipment not found")
    shipments.remove_shipment(shipment_id)
    return {"message": "Shipment deleted"}
