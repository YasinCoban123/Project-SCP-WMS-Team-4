from pydantic import BaseModel, ConfigDict, Field
from fastapi import APIRouter, HTTPException
from datetime import datetime, timezone


class ClientCreate(BaseModel):

    model_config = ConfigDict(str_strip_whitespace=True)
    name: str = Field(min_length=1)
    address: str
    city: str
    zip_code: str
    province: str
    country: str
    contact_name: str
    contact_phone: str
    contact_email: str


router = APIRouter()

clients = {}


@router.get("/v2/clients")
def get_all_clients():
    return list(clients.values())


@router.get("/v2/clients/{client_id}")
def get_client(client_id: int):
    client = clients.get(client_id)

    if client is None:
        raise HTTPException(status_code=404, detail="Client not found")

    return client


@router.post("/v2/clients", status_code=201)
def create_client(client: ClientCreate):
    new_id = max(clients, default=0) + 1
    now = datetime.now(timezone.utc)

    record = {
        "id": new_id,
        **client.model_dump(),
        "created_at": now,
        "updated_at": now,
    }

    clients[new_id] = record
    return record


@router.put("/v2/clients/{client_id}")
def update_client(client_id: int, client: ClientCreate):
    existing_client = clients.get(client_id)

    if existing_client is None:
        raise HTTPException(status_code=404, detail="Client not found")

    existing_client.update(client.model_dump())
    existing_client["updated_at"] = datetime.now(timezone.utc)
    return existing_client


@router.delete("/v2/clients/{client_id}", status_code=204)
def delete_client(client_id: int):
    removed_client = clients.pop(client_id, None)

    if removed_client is None:
        raise HTTPException(status_code=404, detail="Client not found")
