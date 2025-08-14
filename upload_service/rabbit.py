# upload_service/rabbit.py
import asyncio
from aio_pika import connect_robust, Message, ExchangeType
import os

RABBIT_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@rabbitmq/")
RABBIT_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")

async def get_connection():
    return await connect_robust(RABBIT_URL)

async def test_connection():
    """Test RabbitMQ connection"""
    try:
        print(f"🐰 [publisher] Testing connection to {RABBIT_URL}")
        conn = await get_connection()
        print("🐰 [publisher] ✅ Connection successful!")
        await conn.close()
        return True
    except Exception as e:
        print(f"🐰 [publisher] ❌ Connection failed: {e}")
        return False

async def publish_upload_event(file_id: str, filename: str, uploader: str, title: str, tags: str, description:str):
    try:
        print("🐰 [publisher] 🚀 Starting Upload publisher...")
        
        # Test connection first
        if not await test_connection():
            print("🐰 [publisher] ❌ Cannot publish - connection failed")
            return False
        
        conn = await get_connection()
        channel = await conn.channel()
        
        print("🐰 [publisher] Declaring exchange 'uploads'...")
        # Declare a fanout exchange (broadcast to any interested consumer)
        exchange = await channel.declare_exchange(
            "uploads", 
            ExchangeType.FANOUT,
            durable=True,
        )
        print("🐰 [publisher] ✅ Exchange 'uploads' declared!")
        
        # Create payload
        payload = f"{file_id}|{filename}|{uploader}|{title}|{tags}|{description}".encode()
        print(f"🐰 [publisher] Publishing payload: {payload}")
        
        # Create message with properties
        message = Message(
            payload,
            delivery_mode=2,  # Make message persistent
        )
        
        # Publish message
        await exchange.publish(message, routing_key="")
        print(f"🐰 [publisher] ✅ Published upload event: {payload}")
        
        await conn.close()
        print("🐰 [publisher] ✅ Connection closed")
        return True
        
    except Exception as e:
        print(f"🐰 [publisher] ❌ Error publishing upload event: {e}")
        print(f"🐰 [publisher] Exception type: {type(e).__name__}")
        return False
