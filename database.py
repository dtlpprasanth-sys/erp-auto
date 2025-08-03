from pymongo import MongoClient
from pymongo.errors import ConnectionFailure
import os
from dotenv import load_dotenv

load_dotenv()

MONGO_URI = os.getenv('MONGO_URI', 'mongodb://localhost:27017/')
MONGO_DB_NAME = os.getenv('MONGO_DB_NAME', 'erp_data')

client = None
db = None

def connect_to_mongodb():
    global client, db
    if client is not None and db is not None:
        return db

    try:
        client = MongoClient(MONGO_URI)
        client.admin.command('ping')  # Better than 'ismaster' (deprecated)
        print("✅ MongoDB connection successful!")
        db = client[MONGO_DB_NAME]
        return db
    except Exception as e:
        print(f"❌ MongoDB connection failed: {e}")
        return None

def insert_erp_document(erp_document_data, collection_name):
    db = connect_to_mongodb()
    if db is None:
        return None
    try:
        collection = db[collection_name]
        return collection.insert_one(erp_document_data)
    except Exception as e:
        print(f"❌ Insert failed: {e}")
        return None

def get_db():
    return connect_to_mongodb()

def get_mongo_collection(collection_name):
    db = connect_to_mongodb()
    if db is not None:
        return db[collection_name]
    return None
