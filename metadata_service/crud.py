from schema import Video
from models import VideoORM
from sqlalchemy.orm import Session
from fastapi import HTTPException, status

def insert_video_in_db(v: Video, db: Session) -> VideoORM:
    orm_obj = VideoORM(
        id          = v.id,
        uploader    = v.uploader,
        title       = v.title,
        description = v.description,
        tags        = v.tags,
    )
    db.add(orm_obj)
    db.commit()
    db.refresh(orm_obj)
    return orm_obj

# Get current user for updates
def get_all_videos_(db: Session):
    video = db.query(VideoORM).all()
    if video is None:
        raise HTTPException(status_code=status.HTTP_404_UNAUTHORIZED, detail="No Videos found")
    return video