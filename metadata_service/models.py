# models.py
from sqlalchemy import Column, String, Text
from sqlalchemy.dialects.mysql import JSON
from db import Base

class VideoORM(Base):
    __tablename__ = "videos"

    id          = Column(String(60), primary_key=True, index=True)
    uploader    = Column(String(20), nullable=False)
    title       = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    tags        = Column(JSON, nullable=True)

