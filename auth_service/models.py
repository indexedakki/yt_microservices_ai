# models.py
from sqlalchemy import (
    Column, String, Boolean, DateTime, func
)
from sqlalchemy.dialects.mysql import CHAR
import uuid
from db import Base

def gen_uuid():
    return str(uuid.uuid4())

class UsersORM(Base):
    __tablename__ = "users"

    id               = Column(CHAR(36), primary_key=True, default=gen_uuid)
    username         = Column(String(100), unique=True, nullable=False, index=True)
    email            = Column(String(254), unique=True, nullable=False, index=True)
    phone            = Column(String(11), unique=True, nullable=False, index=True)
    password_hash    = Column(String(255), nullable=False)
    is_active        = Column(Boolean, default=True, nullable=False)
    is_superuser     = Column(Boolean, default=False, nullable=False)
    created_at       = Column(DateTime, server_default=func.now(), nullable=False)
    updated_at       = Column(DateTime, server_default=func.now(),
                              onupdate=func.now(), nullable=False)

    # Optional extras:
    last_login       = Column(DateTime, nullable=True)
    email_verified   = Column(Boolean, default=False, nullable=False)
    email_verified_at= Column(DateTime, nullable=True)
    first_name       = Column(String(100), nullable=True)
    last_name        = Column(String(100), nullable=True)
    avatar_url       = Column(String(512), nullable=True)