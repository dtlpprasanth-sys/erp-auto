# clear_database.py

import os
from dotenv import load_dotenv
from pymongo import MongoClient

# --- Configuration ---
load_dotenv()
MONGO_URI = os.getenv('MONGO_URI')
MONGO_DB_NAME = os.getenv('MONGO_DB_NAME')

def clear_all_collections():
    """Connects to the MongoDB database and deletes all documents from every collection."""
    
    if not MONGO_URI or not MONGO_DB_NAME:
        print("❌ Error: MONGO_URI and MONGO_DB_NAME must be set in your .env file.")
        return

    client = None  # Initialize client to None
    try:
        print(f"Connecting to MongoDB at {MONGO_URI}...")
        client = MongoClient(MONGO_URI)
        
        # Check connection
        client.admin.command('ping')
        print("✅ MongoDB connection successful!")
        
        db = client[MONGO_DB_NAME]
        
        # --- THIS IS THE FIX ---
        # Instead of 'if not db:', we explicitly check for None.
        if db is None:
            print("❌ Failed to get database object.")
            return

        collection_names = db.list_collection_names()
        
        if not collection_names:
            print("ℹ️ No collections found in the database. Nothing to clear.")
            return

        print(f"Found {len(collection_names)} collections: {', '.join(collection_names)}")
        print("--- Starting Deletion ---")

        for name in collection_names:
            print(f"Clearing collection: '{name}'...")
            collection = db[name]
            delete_result = collection.delete_many({}) # delete_many({}) deletes all documents
            print(f"✅ Deleted {delete_result.deleted_count} documents from '{name}'.")
        
        print("--- Deletion Complete ---")
        print("✅ All specified collections have been cleared.")

    except Exception as e:
        print(f"❌ An error occurred: {e}")
    finally:
        if client:
            client.close()
            print("Connection to MongoDB closed.")

# This makes the script runnable from the command line
if __name__ == "__main__":
    # Add a confirmation step to prevent accidental deletion
    confirm = input(f"⚠️ Are you sure you want to delete ALL documents from the database '{MONGO_DB_NAME}'? (yes/no): ")
    if confirm.lower() == 'yes':
        clear_all_collections()
    else:
        print("Aborted. No data was deleted.")