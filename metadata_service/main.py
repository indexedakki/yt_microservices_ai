# metadata_service/main.py
from fastapi import FastAPI, Depends, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List
from uuid import uuid4
from rabbit_consumer import main as start_consumer
import os, json
# from redis.asyncio import Redis
from schema import Video
from models import VideoORM
from db import get_db
from sqlalchemy import or_
from sqlalchemy.orm import Session
from crud import get_all_videos_
# from db import Base, engine
# Base.metadata.create_all(bind=engine)

app = FastAPI(title="Metadata Service")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
# REDIS_HOST = os.getenv("REDIS_HOST", "127.0.0.1")
# REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
# SESSION_TTL_SECONDS = 3600

# redis: Redis  # global client

@app.on_event("startup")
async def startup_event():
    # launches the RabbitMQ listener in background
    app.state.rabbit_conn = await start_consumer()

@app.on_event("shutdown")
async def shutdown():
    await app.state.rabbit_conn.close()

@app.get("/all_videos")
async def get_all_videos(
    db: Session = Depends(get_db),
):
    videos = get_all_videos_(db)
    return videos

@app.get("/videos/{video_id}", response_model=Video)
async def read_video(video_id: str,
                    db: Session = Depends(get_db)):
    video = db.query(VideoORM).filter(VideoORM.id == video_id).first()
    if not video:
        raise HTTPException(status_code=404, detail="Video not found")
    return video

@app.get("/search", response_model=List[Video])
async def search(q: str,
                skip: int = 0,
                limit: int = 100,
                db: Session = Depends(get_db)):
    """
    Search videos by title, description, or tags.
    - **session_id**: for tracking/search analytics (optional)
    - **q**: search query string
    - **skip**/**limit**: pagination
    """
    # Build filter conditions
    conditions = or_(
        VideoORM.title.ilike(f"%{q}%"),
        VideoORM.description.ilike(f"%{q}%"),
        VideoORM.tags.contains([q])
    )
    results = db.query(VideoORM).filter(conditions).all()
    if not results:
        raise HTTPException(status_code=404, detail="No matching videos found")
    return results