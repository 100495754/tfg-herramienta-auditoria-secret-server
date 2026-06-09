from pymongo import MongoClient

from config import (
    MONGO_HOST,
    MONGO_PORT,
    MONGO_DB_NAME,
    MONGO_URI,
    MONGO_USER,
    MONGO_PASSWORD,
)


class ConexionMongo:
    def __init__(self, mongo_uri: str | None = None, db_name: str | None = None):
        # Construye una conexion reutilizable usando URI completa o host/puerto.
        self.uri = mongo_uri or MONGO_URI
        self.db_name = db_name or MONGO_DB_NAME

        if self.uri:
            self.client = MongoClient(self.uri)
        else:
            self.client = MongoClient(
                host=MONGO_HOST,
                port=MONGO_PORT,
                username=MONGO_USER,
                password=MONGO_PASSWORD,
            )

        self.database = self.client.get_database(self.db_name)
