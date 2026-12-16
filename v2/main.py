from fastapi import FastAPI
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from item_types import router as item_types_router
from orders import router as orders_router
from inventories import router as inventories_router
from items import router as items_router
from item_lines import router as item_lines_router
from item_groups import router as item_groups_router
from clients import router as clients_router
from suppliers import router as suppliers_router
from shipments import router as shipments_router
from warehouses import router as warehouses_router
from locations import router as locations_router
from transfers import router as transfers_router
from replenishment import router as replenishment_router


app = FastAPI(swagger_ui_parameters={"persistAuthorization": True})


# Net als v1,  foute invoer geeft 400
# in plaats van de standaard 422 van FastAPI
# dit is omdat we onze oude integration tests nog steeds willen laten werken
@app.exception_handler(RequestValidationError)
def bad_request(request, error):
    return JSONResponse(status_code=400, content={"detail": jsonable_encoder(error.errors())})


app.include_router(items_router)
app.include_router(item_lines_router)
app.include_router(item_groups_router)
app.include_router(item_types_router)

app.include_router(orders_router)
app.include_router(inventories_router)
app.include_router(clients_router)
app.include_router(suppliers_router)
app.include_router(shipments_router)

app.include_router(warehouses_router)
app.include_router(locations_router)
app.include_router(transfers_router)
app.include_router(replenishment_router)

@app.get("/")
def home():
    return {"message": "Hello from v2"}