from typing import Optional, List
from pydantic import BaseModel
from sqlalchemy import (
    Column, String, Text, create_engine, MetaData
)
from sqlalchemy.dialects.mysql import JSON
from sqlalchemy.orm import declarative_base, sessionmaker

# 1) Your Pydantic model
class Video(BaseModel):
    id: str
    title: str
    description: str
    tags: Optional[List[str]]

# 2) SQLAlchemy setup
DATABASE_URL = "mysql+pymysql://appuser:appsecret@localhost:3306/mydb"

engine = create_engine(DATABASE_URL, echo=True)   # echo=True for SQL logging
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

# 3) ORM mapping
class VideoORM(Base):
    __tablename__ = "videos"

    id          = Column(String(36), primary_key=True, index=True)
    uploader    = Column(String(20), nullable=False)
    title       = Column(String(255), nullable=False)
    description = Column(Text, nullable=False)
    tags        = Column(JSON, nullable=True)

# 4) Create the table
Base.metadata.create_all(bind=engine)


def insert_video(v: Video):
    """Convert Pydantic `Video` to ORM and insert it."""
    db = SessionLocal()
    try:
        orm_obj = VideoORM(
            id          = v.id,
            title       = v.title,
            description = v.description,
            tags        = v.tags,
        )
        db.add(orm_obj)
        db.commit()
    except:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    # 5) Example insert
    video = Video(
        id="vid-5678",
        title="My Test Video",
        description="This is just a test insert",
        tags=["test", "demo", "fastapi"]
    )
    # insert_video(video)
    print("Inserted:", video.dict())
