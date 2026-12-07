from fastapi import FastAPI 
from item_types import router as item_types_router
from orders import router as orders_router
from inventories import router as inventories_router

app = FastAPI()
app.include_router(item_types_router)

app.include_router(orders_router)
app.include_router(inventories_router)

@app.get("/")
def home():
    return {"message": "Hello from v2"}