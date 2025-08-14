# upload_service/main.py
from fastapi import FastAPI, UploadFile, File, BackgroundTasks, HTTPException, Depends, Form
from typing import List, Optional, Dict, Any
import os
import uuid
import asyncio
import httpx
# from schema import Upload
from rabbit import publish_upload_event
from auth_common import verify_token

app = FastAPI(title="Upload Service")
UPLOAD_DIR = "./uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)


@app.post("/upload")
async def upload_video(
    *,
    file: UploadFile = File(...),
    username: str = Depends(verify_token),
    filename: str = Form(...),
    title: str = Form(...),
    description: str = Form(...),
    tags: Optional[List[str]] = Form(...)
):
    if not file.content_type.startswith("video/"):
        raise HTTPException(400, detail="Only video files allowed")
    file_id = str(uuid.uuid4())
    out_path = os.path.join(UPLOAD_DIR, f"{file_id}_{filename}.mp4")
    with open(out_path, "wb") as f:
        f.write(await file.read())

    new_filename = f"{file_id}_{filename}.mp4"
    async with httpx.AsyncClient() as client:
        # Open the saved file and send *only* its bytes and original filename
        with open(out_path, "rb") as f:
            files = {
                # first element is the filename as the server should see it
                "file": (new_filename, f, file.content_type)
            }
            response = await client.post(
                "http://localhost:8003/uploads",
                files=files
            )
    await publish_upload_event(file_id, new_filename, username, title, tags, description)
    return {"file_id": file_id, "filename": filename}
