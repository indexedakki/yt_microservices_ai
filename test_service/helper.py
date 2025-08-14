# app.py
from fastapi import FastAPI
import asyncio
import signal
import sys
from contextlib import asynccontextmanager
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

print("🛠️ test_app.py imported!")

# Global variable to control the background task
background_task = None
shutdown_event = asyncio.Event()

async def background_worker():
    """Background task that runs continuously"""
    try:
        while not shutdown_event.is_set():
            logger.info("Background: Waiting")
            await asyncio.sleep(1)
            logger.info("Background: After Future")
    except asyncio.CancelledError:
        logger.info("Background task cancelled")
        raise
    except Exception as e:
        logger.error(f"Background task error: {e}")
        raise

def signal_handler(signum, frame):
    """Handle shutdown signals"""
    logger.info(f"Received signal {signum}")
    shutdown_event.set()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Handle startup and shutdown events"""
    # Startup
    logger.info("✅ FastAPI starting up!")
    
    # Register signal handlers for graceful shutdown
    signal.signal(signal.SIGTERM, signal_handler)
    signal.signal(signal.SIGINT, signal_handler)
    
    global background_task
    background_task = asyncio.create_task(background_worker())
    
    yield  # This is where the app runs
    
    # Shutdown
    logger.info("🛑 Shutting down transcoder consumer…")
    shutdown_event.set()
    
    if background_task:
        try:
            await asyncio.wait_for(background_task, timeout=5.0)
        except asyncio.TimeoutError:
            logger.warning("Background task didn't finish gracefully, cancelling...")
            background_task.cancel()
            try:
                await background_task
            except asyncio.CancelledError:
                pass

app = FastAPI(lifespan=lifespan)

@app.get("/")
async def root():
    return {"message": "Hello World"}

@app.get("/health")
async def health():
    return {
        "status": "healthy", 
        "background_task_running": background_task and not background_task.done(),
        "shutdown_requested": shutdown_event.is_set()
    }