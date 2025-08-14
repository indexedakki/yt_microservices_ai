# transcoder_service/rabbit_consumer.py
import asyncio
from aio_pika import connect_robust, IncomingMessage, ExchangeType, Message
import os
from logger_setup import setup_logger

logger = setup_logger(__name__, "logs/app.log")

# For Docker
RABBIT_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@rabbitmq/")
# For Localhost
RABBIT_URL = os.getenv("RABBITMQ_URL", "amqp://guest:guest@localhost:5672/")

print("🐇 [rabbit_consumer] module imported")

async def test_connection():
    """Test RabbitMQ connection before starting consumer"""
    try:
        print(f"🐇 [rabbit_consumer] Testing connection to {RABBIT_URL}")
        conn = await connect_robust(RABBIT_URL)
        print("🐇 [rabbit_consumer] ✅ Connection successful!")
        await conn.close()
        return True
    except Exception as e:
        print(f"🐇 [rabbit_consumer] ❌ Connection failed: {e}")
        logger.error(f"RabbitMQ connection test failed: {e}")
        return False

async def publish_transcoded_event(file_id: str, filename:str, output_path: str, uploader: str, title: str, tags: str, description: str):
    print(f"🐇 [rabbit_consumer] publishing transcoded event for {file_id}")
    try:
        conn = await connect_robust(RABBIT_URL)
        channel = await conn.channel()
        exchange = await channel.declare_exchange("transcoded", ExchangeType.FANOUT, durable=True)
        payload = f"{file_id}|{filename}|{uploader}|{title}|{tags}|{description}".encode()
        await exchange.publish(Message(payload), routing_key="")
        await conn.close()
        print(f"🐇 [rabbit_consumer] ✅ published transcoded event for {file_id}")
    except Exception as e:
        logger.error(f"Error publishing transcoded event: {e}")
        print(f"🐇 [rabbit_consumer] ❌ Error publishing: {e}")

async def on_message(msg: IncomingMessage):
    print("🐇 [rabbit_consumer] 📨 GOT A MESSAGE!")
    print(f"🐇 [rabbit_consumer] Message body: {msg.body}")
    print(f"🐇 [rabbit_consumer] Message properties: {msg.properties}")
    
    async with msg.process():
        try:
            body = msg.body.decode()
            print(f"🐇 [rabbit_consumer] Decoded body: {body}")
            
            # # Parse the message
            parts = body.split("|")
            # if len(parts) != 3:
            #     raise ValueError(f"Invalid message format. Expected 3 parts, got {len(parts)}: {parts}")
            
            file_id, filename, uploader, title, tags, description = parts
            source_path = f"./uploads/{file_id}_{filename}"
            
            print(f"🐇 [rabbit_consumer] Processing upload:")
            print(f"  - file_id: {file_id}")
            print(f"  - filename: {filename}")
            print(f"  - uploader: {uploader}")
            print(f"  - source_path: {source_path}")
            print(f"  - title: {title}")
            print(f"  - tags: {tags}")
            print(f"  - description: {description}")
            
            # # Check if file exists
            # if not os.path.exists(source_path):
            #     print(f"🐇 [rabbit_consumer] ❌ Source file not found: {source_path}")
            #     logger.error(f"Source file not found: {source_path}")
            #     return
            
            # Import and call transcode function
            from main import transcode_video
            print(f"🐇 [rabbit_consumer] Starting transcoding...")
            result = await transcode_video(filename)
            print(f"🐇 [rabbit_consumer] Transcoding result: {result}")
            
            if result.get("status") == "ok":
                await publish_transcoded_event(file_id, filename, result["output"], uploader, title, tags, description)
            else:
                print(f"🐇 [rabbit_consumer] ❌ Transcoding failed: {result.get('error')}")
                
        except Exception as e:
            logger.error("Error in on_message:", exc_info=True)
            print(f"🐇 [rabbit_consumer] ❌ Error processing message: {e}")
            print(f"🐇 [rabbit_consumer] Exception type: {type(e).__name__}")

async def start_consuming():
    print("🐇 [rabbit_consumer] 🚀 Starting consumer setup...")
    
    # Test connection first
    if not await test_connection():
        print("🐇 [rabbit_consumer] ❌ Cannot start consumer - connection failed")
        return
    
    try:
        print("🐇 [rabbit_consumer] Connecting to RabbitMQ...")
        conn = await connect_robust(RABBIT_URL)
        print("🐇 [rabbit_consumer] ✅ Connected!")
        
        channel = await conn.channel()
        print("🐇 [rabbit_consumer] ✅ Channel created!")
        
        # Set QoS to process one message at a time
        await channel.set_qos(prefetch_count=1)
        print("🐇 [rabbit_consumer] ✅ QoS set!")
        
        print("🐇 [rabbit_consumer] Declaring exchange 'uploads'...")
        upload_ex = await channel.declare_exchange(
            "uploads", 
            ExchangeType.FANOUT, 
            durable=True
        )
        print("🐇 [rabbit_consumer] ✅ Exchange 'uploads' declared!")
        
        print("🐇 [rabbit_consumer] Declaring queue 'transcoder_uploads_queue'...")
        q = await channel.declare_queue(
            "transcoder_uploads_queue", 
            durable=True
        )
        print(f"🐇 [rabbit_consumer] ✅ Queue declared: {q.name}")
        
        print("🐇 [rabbit_consumer] Binding queue to exchange...")
        await q.bind(upload_ex)
        print("🐇 [rabbit_consumer] ✅ Queue bound to exchange!")
        
        print("🐇 [rabbit_consumer] Starting to consume messages...")
        await q.consume(on_message)
        print("🐇 [rabbit_consumer] ✅ Consumer registered!")
        
        print("🐇 [rabbit_consumer] 👂 Waiting for messages... (Press CTRL+C to stop)")

        try:
            await asyncio.Future()  # Sleep for message to come
        except asyncio.CancelledError:
            print("🐇 [rabbit_consumer] 🛑 Consumer cancelled")
        except asyncio.CancelledError:
            print("🐇 [rabbit_consumer] 🛑 Consumer cancelled")
        finally:
            print("🐇 [rabbit_consumer] 🔌 Closing connection...")
            await conn.close()
            print("🐇 [rabbit_consumer] ✅ Connection closed")
            
    except Exception as e:
        logger.error(f"Error in start_consuming: {e}", exc_info=True)
        print(f"🐇 [rabbit_consumer] ❌ Error starting consumer: {e}")
        print(f"🐇 [rabbit_consumer] Exception type: {type(e).__name__}")
