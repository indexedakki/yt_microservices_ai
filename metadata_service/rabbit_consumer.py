# metadata_service/rabbit_consumer.py

import asyncio
from aio_pika import connect_robust, IncomingMessage, ExchangeType
import os, json
from db import SessionLocal
from crud import insert_video_in_db
RABBIT_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")

async def on_transcoded(msg: IncomingMessage):
    from main import Video
    async with msg.process():
        body = msg.body.decode()
        file_id, filename, uploader, title, str_tags, description = body.split("|")
        tags = str_tags.strip("[]'\"").split(',')
        # Build a Video instance
        video = Video(
            id=filename,
            uploader=uploader,
            title=title,
            description=description,
            tags=tags
        )
        # create your own session here:
        db = SessionLocal()
        try:
            insert_video_in_db(video, db)
        except Exception:
            db.rollback()
            raise
        finally:
            db.close()
        # # Call the endpoint logic with a proper model
        # await create_video(video)

async def main():
    conn = await connect_robust(RABBIT_URL)
    channel = await conn.channel()
    ex = await channel.declare_exchange("transcoded", ExchangeType.FANOUT, durable=True)
    q = await channel.declare_queue("", exclusive=True)
    await q.bind(ex)
    await q.consume(on_transcoded)
    return conn
