import hashlib
import json
import os
from pathlib import Path

from dotenv import load_dotenv
from pymongo import MongoClient

PROJECT_ROOT = Path(__file__).resolve().parents[1]


def prepare_api_users():
    with (PROJECT_ROOT / "data" / "user.json").open(encoding="utf-8") as file:
        users = json.load(file)

    api_users = []

    for user in users:
        api_key = user["api_key"]
        if not api_key or api_key == "REPLACE_WITH_YOUR_GENERATED_KEY":
            raise ValueError("Set the missing API key in data/user.json.")

        api_key_hash = hashlib.sha256(api_key.encode("utf-8")).hexdigest()
        api_users.append({
            "app": user["app"],
            "endpoint_access": user["endpoint_access"],
            "api_key_hash": api_key_hash,
        })

    return api_users


def save_api_users(api_users):
    load_dotenv(PROJECT_ROOT / ".env")

    with MongoClient(
        "mongodb+srv://cluster0.eel8gqw.mongodb.net/",
        username=os.environ["MONGODB_USERNAME"],
        password=os.environ["MONGODB_PASSWORD"],
        authSource="admin",
        serverSelectionTimeoutMS=5000,
    ) as client:
        collection = client["wms_import_test"]["api_users"]
        collection.create_index("api_key_hash", unique=True)

        for api_user in api_users:
            collection.update_one(
                {"api_key_hash": api_user["api_key_hash"]},
                {"$setOnInsert": api_user},
                upsert=True,
            )


if __name__ == "__main__":
    api_users = prepare_api_users()
    save_api_users(api_users)
    print(f"Processed {len(api_users)} API user records in MongoDB.")