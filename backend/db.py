import os

from pymongo import ASCENDING, DESCENDING, MongoClient
from pymongo.errors import ConfigurationError, PyMongoError

_db = None


def get_db():
    """Connect on first use and reuse the same connection afterwards."""
    global _db
    if _db is None:
        uri = os.getenv("MONGO_URI")
        if not uri:
            raise ConfigurationError("MONGO_URI is empty in backend/.env")
        client = MongoClient(uri, serverSelectionTimeoutMS=5000)
        database = client[os.getenv("MONGO_DB_NAME") or "finsight_ai"]
        create_indexes(database)
        _db = database
    return _db


def create_indexes(database):
    database.users.create_index("email", unique=True)
    database.transactions.create_index([("user_id", ASCENDING), ("date", DESCENDING)])
    database.budgets.create_index(
        [("user_id", ASCENDING), ("category", ASCENDING)], unique=True
    )


def is_connected():
    try:
        get_db().command("ping")
        return True
    except PyMongoError:
        return False