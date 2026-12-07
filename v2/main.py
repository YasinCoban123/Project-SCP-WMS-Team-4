from fastapi import FastAPI 
from inventories import router as inventories_router

app = FastAPI()

app.include_router(inventories_router)

@app.get("/")
def home():
    return {"message": "Hello from v2"}