import asyncio
import json
from contextlib import asynccontextmanager
from typing import Set

import httpx
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings

# Backend API configuration
BACKEND_URL = settings.backend_url
POLL_INTERVAL = settings.poll_interval  # seconds

# Connected WebSocket clients
connected_clients: Set[WebSocket] = set()

# Current queue state cache
current_state: dict = {"queue": [], "current": None, "waiting_count": 0}


async def fetch_queue_state() -> dict:
    """Fetch queue state from backend API"""
    async with httpx.AsyncClient() as client:
        try:
            queue_resp = await client.get(f"{BACKEND_URL}/queue/list", timeout=5.0)
            current_resp = await client.get(f"{BACKEND_URL}/queue/current", timeout=5.0)

            queue_data = queue_resp.json() if queue_resp.status_code == 200 else []
            current_data = current_resp.json() if current_resp.status_code == 200 else None

            # Handle list response - might be wrapped in an object
            if isinstance(queue_data, dict) and "items" in queue_data:
                queue_list = queue_data["items"]
            elif isinstance(queue_data, list):
                queue_list = queue_data
            else:
                queue_list = []

            waiting_count = len([q for q in queue_list if q.get("status") == "waiting"])

            return {
                "queue": queue_list,
                "current": current_data,
                "waiting_count": waiting_count
            }
        except Exception as e:
            print(f"Error fetching queue state: {e}")
            return current_state


async def broadcast_state(state: dict):
    """Broadcast queue state to all connected clients"""
    if not connected_clients:
        return

    message = json.dumps({
        "type": "state",
        "data": state
    })

    disconnected = set()
    for client in connected_clients:
        try:
            await client.send_text(message)
        except Exception:
            disconnected.add(client)

    # Clean up disconnected clients
    for client in disconnected:
        connected_clients.discard(client)


async def poll_backend():
    """Periodically poll backend API for queue updates"""
    global current_state

    while True:
        await asyncio.sleep(POLL_INTERVAL)
        new_state = await fetch_queue_state()

        # Check if state changed
        if new_state != current_state:
            current_state = new_state
            await broadcast_state(current_state)
            print(f"Queue state updated: {current_state['waiting_count']} waiting")


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan - start/stop background tasks"""
    # Startup: fetch initial state and start polling
    global current_state
    current_state = await fetch_queue_state()
    print(f"Initial queue state loaded: {current_state['waiting_count']} waiting")

    # Start background polling task
    poll_task = asyncio.create_task(poll_backend())

    yield

    # Shutdown: cancel polling task
    poll_task.cancel()
    try:
        await poll_task
    except asyncio.CancelledError:
        pass


app = FastAPI(
    title="Queue WebSocket Service",
    description="Real-time queue status broadcast service",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {
        "service": "Queue WebSocket Service",
        "websocket": "ws://localhost:3000/ws",
        "status": "running"
    }


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "connected_clients": len(connected_clients),
        "queue_state": current_state
    }


@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket endpoint for queue updates"""
    global current_state

    await websocket.accept()
    connected_clients.add(websocket)
    print(f"Client connected. Total clients: {len(connected_clients)}")

    try:
        # Send current state immediately on connect
        await websocket.send_text(json.dumps({
            "type": "state",
            "data": current_state
        }))

        # Keep connection alive and handle incoming messages
        while True:
            try:
                # Wait for messages (ping/pong, commands, etc.)
                data = await websocket.receive_text()
                message = json.loads(data)

                # Handle refresh request
                if message.get("type") == "refresh":
                    current_state = await fetch_queue_state()
                    await broadcast_state(current_state)

            except json.JSONDecodeError:
                await websocket.send_text(json.dumps({
                    "type": "error",
                    "data": {"message": "Invalid JSON"}
                }))

    except WebSocketDisconnect:
        pass
    finally:
        connected_clients.discard(websocket)
        print(f"Client disconnected. Total clients: {len(connected_clients)}")


# Manual trigger endpoint for queue updates (can be called by backend)
@app.post("/notify")
async def notify_update():
    """Trigger immediate queue state refresh and broadcast"""
    global current_state
    current_state = await fetch_queue_state()
    await broadcast_state(current_state)
    return {"status": "broadcasted", "clients": len(connected_clients)}
