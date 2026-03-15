import os
from dotenv import load_dotenv
load_dotenv()

class DevConfig:
    MONGO_URI    = os.getenv("MONGO_URI")
    DB_NAME      = os.getenv("DB_NAME")
    SECRET_KEY   = os.getenv("SECRET_KEY")
    CORS_ORIGINS = "http://localhost:3000"
    DEBUG        = True

class ProdConfig:
    MONGO_URI    = os.getenv("MONGO_URI")
    DB_NAME      = os.getenv("DB_NAME")
    SECRET_KEY   = os.getenv("SECRET_KEY")
    CORS_ORIGINS = os.getenv("CLIENT_URL")
    DEBUG        = False