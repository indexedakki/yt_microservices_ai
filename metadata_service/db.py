# db.py
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from typing import Generator
DATABASE_URL = "mysql+pymysql://appuser:appsecret@localhost:3306/mydb"

engine = create_engine(DATABASE_URL, echo=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
Base = declarative_base()

Base.metadata.create_all(bind=engine)

def get_db():
    """
    Yield a SQLAlchemy Session, and ensure it's closed after use.
    """
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()