from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict

from auth import check_api_key
from db import db, get_timestamp


# Zelfde velden en types als REQUIRED_FIELDS en FIELD_TYPES in v1
class Client(BaseModel):
    model_config = ConfigDict(strict=True)

    id: int
    name: str
    address: str
    city: str
    zip_code: str
    province: str
    country: str
    contact_name: str
    contact_phone: str
    contact_email: str


# Zelfde class en methodes als models/clients.py in v1,
# alleen staat de data nu in MongoDB in plaats van in een json bestand
class Clients:
    def __init__(self):
        self.collection = db["clients"]

    def get_clients(self):
        return list(self.collection.find({}, {"_id": 0}))

    def get_client(self, client_id):
        return self.collection.find_one({"id": client_id}, {"_id": 0})

    def add_client(self, client):
        client["created_at"] = get_timestamp()
        client["updated_at"] = get_timestamp()
        self.collection.insert_one(client)
        client.pop("_id", None)

    def update_client(self, client_id, client):
        client["updated_at"] = get_timestamp()
        self.collection.update_one({"id": client_id}, {"$set": client})

    def remove_client(self, client_id):
        self.collection.delete_one({"id": client_id})


clients = Clients()
router = APIRouter(dependencies=[Depends(check_api_key)])


# Hieronder dezelfde stappen als in main.py van v1


@router.get("/v2/clients")
def get_clients():
    return clients.get_clients()


@router.get("/v2/clients/{client_id}")
def get_client(client_id: int):
    client = clients.get_client(client_id)
    if client is None:
        raise HTTPException(status_code=404, detail="Client not found")
    return client


@router.get("/v2/clients/{client_id}/orders")
def get_orders_for_client(client_id: int):
    if clients.get_client(client_id) is None:
        raise HTTPException(status_code=404, detail="Client not found")
    # In v1 is dit orders.get_orders_for_client(), verplaats het als orders naar Mongo gaat
    # Net als in v1 telt een order mee als de client de klant, ontvanger of betaler is
    orders = list(db["orders"].find(
        {"$or": [
            {"client_id": client_id},
            {"ship_to_client_id": client_id},
            {"bill_to_client_id": client_id},
        ]},
        {"_id": 0},
    ))
    # Net als in v1 krijgt elke order zijn items mee, alleen item_id en amount
    order_ids = [order["id"] for order in orders]
    order_items = db["order_items"].find({"order_id": {"$in": order_ids}}, {"_id": 0})
    for order in orders:
        order["items"] = []
    orders_by_id = {order["id"]: order for order in orders}
    for row in order_items:
        orders_by_id[row["order_id"]]["items"].append({"item_id": row["item_id"], "amount": row["amount"]})
    return orders


@router.post("/v2/clients", status_code=201)
def add_client(client: Client):
    if clients.get_client(client.id) is not None:
        raise HTTPException(status_code=409, detail="Client already exists")
    new_client = client.model_dump()
    clients.add_client(new_client)
    return new_client


@router.put("/v2/clients/{client_id}")
def update_client(client_id: int, client: Client):
    # Voorkomt dat een PUT het id verandert en er dubbele id's ontstaan
    if client.id != client_id:
        raise HTTPException(status_code=400, detail="id in body must match id in URL")
    if clients.get_client(client_id) is None:
        raise HTTPException(status_code=404, detail="Client not found")
    clients.update_client(client_id, client.model_dump())
    return clients.get_client(client_id)


@router.delete("/v2/clients/{client_id}")
def remove_client(client_id: int):
    if clients.get_client(client_id) is None:
        raise HTTPException(status_code=404, detail="Client not found")
    clients.remove_client(client_id)
    return {"message": "Client deleted"}
