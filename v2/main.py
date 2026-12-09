import os
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from pymongo import AsyncMongoClient

from item_types import router as item_types_router
from orders import router as orders_router
from inventories import router as inventories_router
from items import router as items_router
from item_lines import router as item_lines_router
from item_groups import router as item_groups_router
from clients import router as clients_router
from shipments import router as shipments_router
from warehouses import router as warehouses_router
from locations import router as locations_router
from transfers import router as transfers_router

load_dotenv()

MONGODB_URI = os.environ["MONGODB_URI"]


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.mongodb_client = AsyncMongoClient(MONGODB_URI, tz_aware=True)
    yield
    await app.mongodb_client.close()


app = FastAPI(lifespan=lifespan)

app.include_router(items_router)
app.include_router(item_lines_router)
app.include_router(item_groups_router)
app.include_router(item_types_router)

app.include_router(orders_router)
app.include_router(inventories_router)
app.include_router(clients_router)
app.include_router(shipments_router)

app.include_router(warehouses_router)
app.include_router(locations_router)
app.include_router(transfers_router)


@app.get("/")
def home():
    return {"message": "Hello from v2"}


@app.get("/ping-db")
async def ping_db():
    await app.mongodb_client.admin.command("ping")
    return {"ok": True}