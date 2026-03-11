# Stores environment variables and application settings.

from decouple import config

# SQLAlchemy
DATABASE_URL = config("DATABASE_URL", default="sqlite+aiosqlite:///:memory:")


# JWT Token
SECRET_KEY = config("SECRET_KEY")
ALGORITHM = config("ALGORITHM")
ACCESS_TOKEN_EXPIRE_MINUTES = int(config("ACCESS_TOKEN_EXPIRE_MINUTES"))
REFRESH_TOKEN_EXPIRE_DAYS = int(config("REFRESH_TOKEN_EXPIRE_DAYS"))


# REDIS
REDIS_HOST = config("REDIS_HOST")
REDIS_PORT = config("REDIS_PORT")
REDIS_DB = config("REDIS_DB")

# HTTP-ONLY --> Controls whether cookies are secure (HTTPS) or not.
ENVIRONMENT = config("ENVIRONMENT", default="development")
IS_PRODUCTION = ENVIRONMENT == "production"