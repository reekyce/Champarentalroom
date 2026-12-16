
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

database_url = os.getenv("DATABASE_URL")

if not database_url:
    raise RuntimeError("DATABASE_URL is missing from .env")

try:
    engine = create_engine(database_url, pool_pre_ping=True)

    with engine.connect() as connection:
        result = connection.execute(text("""
            SELECT current_database(), current_user, version()
        """))

        database, user, version = result.fetchone()

        print("DATABASE CONNECTION SUCCESSFUL")
        print("Database:", database)
        print("User:", user)
        print("Version:", version.split(",")[0])

    engine.dispose()

except Exception as error:
    print("DATABASE CONNECTION FAILED")
    print(error)
