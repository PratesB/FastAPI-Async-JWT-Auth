# Stores environment variables and application settings.

from decouple import config

DATABASE_URL = config("DATABASE_URL")
