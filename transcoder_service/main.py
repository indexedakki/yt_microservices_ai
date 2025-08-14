# transcoder_service/main.py
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import os
import asyncio
# import ffmpeg
import shutil
from rabbit_consumer import start_consuming
import httpx
TRANSCODED_DIR = "./transcoded"
os.makedirs(TRANSCODED_DIR, exist_ok=True)

app = FastAPI(title="Transcoder Service")
@app.on_event("startup")
async def startup_event():
    print("🚀 Starting transcoder consumer…")
    # launch the consumer in background
    app.state.consumer_task = asyncio.create_task(start_consuming())

@app.on_event("shutdown")
async def shutdown_event():
    print("🛑 Shutting down transcoder consumer…")
    task = getattr(app.state, "consumer_task", None)
    if task:
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            print("🛑 Consumer task cancelled successfully")

@app.post("/transcode/")
async def transcode_video(filename: str):
    # basename = os.path.basename(source_path)
    # name, _ = os.path.splitext(basename)
    # target = os.path.join("./transcoded", f"{name}_240p.mp4")
    try:
        # (
        #     ffmpeg
        #     .input(source_path)
        #     .output(target, vf='scale=426:240', c='libx264', profile='baseline', level='3.0', acodec='aac', audio_bitrate='64k')
        #     .run(overwrite_output=True)
        # )
        file_path = os.path.join(TRANSCODED_DIR, filename)
        async with httpx.AsyncClient() as client:
            with open(file_path, "rb") as f:
                files = {
                    "file": (filename, f, "mime/type")
                }
                response = await client.post(
                    "http://localhost:8005/recieve_files",
                    files=files
                )
    except Exception as e:
        print(f"Error occurred: {e}")
    return {"status": "ok", "output": f"File {filename} sent for streaming"}

@app.post("/uploads")
async def handle_upload(file: UploadFile = File):
    out_path = os.path.join(TRANSCODED_DIR, file.filename)

    try:
        # write the contents of file.file to the new file
        with open(f"{out_path}", "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
    finally:
        await file.close()

    return JSONResponse({
        "filename": file.filename,
        "saved_to": out_path
    })

# async def startup_tasks(app: FastAPI):
#     """Handle startup tasks"""
#     print("🚀 Starting transcoder consumer…")
#     consumer_task = asyncio.create_task(start_consuming())
#     app.state.consumer_task = consumer_task

# async def shutdown_tasks(app: FastAPI):
#     """Handle shutdown tasks"""
#     print("🛑 Shutting down transcoder consumer…")
#     if hasattr(app.state, 'consumer_task'):
#         app.state.consumer_task.cancel()
#         try:
#             await app.state.consumer_task
#         except asyncio.CancelledError:
#             print("🛑 Consumer task cancelled successfully")

# @asynccontextmanager
# async def lifespan(app: FastAPI):
#     # Startup
#     await startup_tasks(app)
#     yield
#     # Shutdown  
#     await shutdown_tasks(app)

# app = FastAPI(title="Transcoder Service", lifespan=lifespan)