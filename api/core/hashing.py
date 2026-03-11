# Provides password hashing and verification utilities
from pwdlib import PasswordHash


# Argon2 setup
pwd_hasher = PasswordHash.recommended()