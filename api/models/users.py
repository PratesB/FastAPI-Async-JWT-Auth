# Defines the SQLAlchemy User model and database table mapping.
# To database migration we will use alembic

from api.db.session import Base
from sqlalchemy import Column, String, Boolean
import uuid


class User(Base):
    __tablename__ = "user"

    id = Column("id", String(36), primary_key=True, default=lambda: str(uuid.uuid4()))
    name = Column("name", String(50), nullable=False, index=True)
    email = Column("email", String(50), nullable=False, index=True, unique=True)
    password = Column("password", String(255), nullable=False)
    admin = Column("admin", Boolean, default=False)

    def __init__(self, name, email, password, admin):
        self.name = name
        self.email = email
        self.password = password
        self.admin = admin
        
    