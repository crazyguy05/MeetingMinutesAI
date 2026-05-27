from functools import lru_cache
from pymongo import MongoClient, ASCENDING
from pymongo.collection import Collection
from pymongo.database import Database

from backend.config import get_settings


@lru_cache
def get_client() -> MongoClient:
    settings = get_settings()
    return MongoClient(settings.mongo_uri)


def get_db() -> Database:
    settings = get_settings()
    return get_client()[settings.mongo_db]


def users_collection() -> Collection:
    return get_db()["users"]


def meetings_collection() -> Collection:
    return get_db()["meetings"]


def ensure_indexes() -> None:
    users_collection().create_index([("email", ASCENDING)], unique=True)
    meetings_collection().create_index([("meeting_id", ASCENDING)], unique=True)
    meetings_collection().create_index([("owner_id", ASCENDING), ("created_at", -1)])
