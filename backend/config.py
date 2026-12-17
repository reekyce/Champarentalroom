
import os
from dotenv import load_dotenv

load_dotenv()


class Config:
    SECRET_KEY = os.getenv("SECRET_KEY")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")

    SQLALCHEMY_DATABASE_URI = os.getenv("DATABASE_URL")
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    SQLALCHEMY_ENGINE_OPTIONS = {
        "pool_pre_ping": True,
        "pool_recycle": 300,
    }

    FRONTEND_URL = os.getenv(
        "FRONTEND_URL",
        "http://localhost:5173"
    )

    # Champaroom webhook authentication
    CHAMPAROOM_WEBHOOK_SECRET = os.getenv(
        "CHAMPAROOM_WEBHOOK_SECRET"
    )

    # Champaroom server-to-server API integration
    CHAMPAROOM_INTEGRATION_SECRET = os.getenv(
        "CHAMPAROOM_INTEGRATION_SECRET"
    )

    # Maximum incoming request size: 5 MB
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024
