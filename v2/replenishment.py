from fastapi import APIRouter, Depends

from auth import check_api_key
from db import db


router = APIRouter(dependencies=[Depends(check_api_key)])


@router.get("/v2/replenishment/low-stock")
def get_low_stock():
    result = []

    for inventory in db["inventories"].find({}, {"_id": 0}):
        minimum_stock = inventory.get("minimum_stock", 10)
        quantity_on_hand = inventory["quantity_on_hand"]

        if quantity_on_hand < minimum_stock:
            item = db["items"].find_one(
                {"id": inventory["item_id"]},
                {"_id": 0},
            )
            location = db["locations"].find_one(
                {"id": inventory["location_id"]},
                {"_id": 0},
            )

            result.append({
                "item_id": inventory["item_id"],
                "location_id": inventory["location_id"],
                "item": item,
                "location": location,
                "quantity_on_hand": quantity_on_hand,
                "minimum_stock": minimum_stock,
                "recommended_order_quantity": max(minimum_stock - quantity_on_hand, 0),
            })

    return result
