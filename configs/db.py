
from pymongo import MongoClient
from pymongo.errors import ConnectionFailure, ServerSelectionTimeoutError
import logging
from typing import Optional

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

MONGO_URI = "mongodb+srv://mansishmahakul13329_db_user:3BVQWc0wQ110ym30@cluster-1.bqazw3s.mongodb.net/"

def get_database_connection() -> Optional[MongoClient]:
    """
    Create a connection to MongoDB with error handling
    Returns the MongoDB client or None if connection fails
    """
    try:
        # Set a shorter timeout for faster feedback (default is 30s)
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        
        # Verify the connection by attempting to get server info
        client.server_info()
        logger.info("Successfully connected to MongoDB")
        return client
        
    except ConnectionFailure as e:
        logger.error(f"Failed to connect to MongoDB: {e}")
        return None
    
    except ServerSelectionTimeoutError as e:
        logger.error(f"Server selection timeout: {e}")
        return None
    
    except Exception as e:
        logger.error(f"An unexpected error occurred: {e}")
        return None


# Create the connection
concn = get_database_connection()

# Verify connection was successful
if not concn:
    logger.critical("Could not establish MongoDB connection. Application may not function correctly.")
