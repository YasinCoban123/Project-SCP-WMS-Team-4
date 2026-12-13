import os
from datetime import datetime, timezone

from dotenv import load_dotenv
from pymongo import MongoClient

load_dotenv()

client = MongoClient(os.environ.get("MONGODB_URI", "mongodb://localhost:27017"), serverSelectionTimeoutMS=5000)
db = client[os.environ.get("MONGODB_DB", "wms_import_test")]


def get_timestamp():
    # Zelfde als Base.get_timestamp() in v1, maar zonder microseconden zoals in de data
    # dit is zodat de manier van hoe mongo de date opslaat hetzelfde is als hier
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


