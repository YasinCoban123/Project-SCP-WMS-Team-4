from pymongo import ReturnDocument


async def initialize_counter(db, resource):
    last_record = await db[resource].find_one(sort=[("id", -1)])
    if last_record is None:
        max_id = 0
    else:
        max_id = last_record["id"]

    await db["counters"].update_one(
        {"_id": resource},
        {"$max": {"sequence": max_id}},
        upsert=True,
    )


async def generate_id(db, resource):
    counter = await db["counters"].find_one_and_update(
        {"_id": resource},
        {"$inc": {"sequence": 1}},
        return_document=ReturnDocument.AFTER,
    )

    if counter is None:
        raise RuntimeError(f"Counter not initialized for {resource}")

    return counter["sequence"]