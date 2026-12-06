import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

BASE_DIR = os.path.abspath(os.path.dirname(__file__))

class Config:
    """Base application configuration."""
    SECRET_KEY = os.getenv("SECRET_KEY", "queueflow-default-secret-key-cse-2026")
    
    # Database Settings
    USE_SQLITE = os.getenv("USE_SQLITE", "false").lower() in ("true", "1", "yes")
    
    MYSQL_USER = os.getenv("MYSQL_USER", "root")
    MYSQL_PASSWORD = os.getenv("MYSQL_PASSWORD", "")
    MYSQL_HOST = os.getenv("MYSQL_HOST", "localhost")
    MYSQL_PORT = os.getenv("MYSQL_PORT", "3306")
    MYSQL_DB = os.getenv("MYSQL_DB", "queueflow_db")
    
    # If explicit DATABASE_URL is provided, use it
    ENV_DB_URL = os.getenv("DATABASE_URL")
    
    if ENV_DB_URL:
        SQLALCHEMY_DATABASE_URI = ENV_DB_URL
    elif USE_SQLITE:
        SQLALCHEMY_DATABASE_URI = f"sqlite:///{os.path.join(BASE_DIR, 'queueflow.db')}"
    else:
        # Standard MySQL connection using PyMySQL
        # Format: mysql+pymysql://user:password@host:port/dbname
        SQLALCHEMY_DATABASE_URI = (
            f"mysql+pymysql://{MYSQL_USER}:{MYSQL_PASSWORD}@{MYSQL_HOST}:{MYSQL_PORT}/{MYSQL_DB}"
            f"?charset=utf8mb4"
        )
    
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_recycle": 280,
        "pool_pre_ping": True,
    }

    # Queue defaults
    DEFAULT_AVG_SERVICE_TIME = int(os.getenv("DEFAULT_AVG_SERVICE_TIME", 5))
    TOKEN_PREFIX = "Q"

