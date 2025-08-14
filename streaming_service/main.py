# streaming_service/main.py
from fastapi import FastAPI, HTTPException, UploadFile, File
from fastapi.responses import FileResponse
import os, shutil

app = FastAPI(title="Streaming Service")
STREAMING_DIR = "./video-streaming-app/public/videos/"

@app.get("/stream/{filename}")
async def stream_video(filename: str):
    path = os.path.join(STREAMING_DIR, filename)
    if not os.path.isfile(path):
        raise HTTPException(404, "File not found")
    # FileResponse supports Range requests by default
    return FileResponse(path, media_type="video/mp4", filename=filename)

@app.post("/recieve_files")
async def recieve_videos(file: UploadFile = File):
    out_path = os.path.join(STREAMING_DIR, file.filename)
    try:
        # write the contents of file.file to the new file
        with open(f"{out_path}", "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    finally:
        await file.close()
    return {
        "filename": file.filename,
        "saved_to": out_path
    }