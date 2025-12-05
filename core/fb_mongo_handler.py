from pymongo import MongoClient
from pymongo import DESCENDING


class MongoHandler:
    def __init__(self, settings, database_uri=None, database=None):
        self.db_data_lake = settings.DB_DATA_LAKE

        if database_uri and database:
            self.mongo_client = MongoClient(database_uri)[database]
        else:
            self.mongo_client = MongoClient(self.db_data_lake)["crawlerDL"]

class FacebookCommentMongoHandler(MongoHandler):
    def __init__(self, settings):
        super().__init__(settings=settings)
