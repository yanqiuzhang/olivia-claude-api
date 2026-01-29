# Queue WebSocket Service

Real-time WebSocket service for queue system status broadcasting.

## Commands
- Run dev server: `uv run fastapi dev --port 3000`
- Run tests: `uv run pytest`
- Sync dependencies: `uv sync`

## Project Structure
```
app/
├── main.py          # WebSocket server entry point
├── config.py        # Pydantic settings
└── schemas/
    └── queue.py     # Queue data schemas
```

## Configuration
Environment variables (or .env file):
- `BACKEND_URL` - Backend API URL (default: http://localhost:8000)
- `POLL_INTERVAL` - Polling interval in seconds (default: 3)

## WebSocket API

### Connect
```
ws://localhost:3000/ws
```

### Message Format
```json
{
  "type": "state",
  "data": {
    "queue": [...],
    "current": {"number": 1, "counter": "A"},
    "waiting_count": 5
  }
}
```

### Client Commands
Send JSON to request actions:
```json
{"type": "refresh"}  // Force immediate state refresh
```

## HTTP Endpoints
- `GET /` - Service info
- `GET /health` - Health check with connected clients count
- `POST /notify` - Trigger immediate broadcast (for backend webhooks)

## Backend API Integration
Polls these endpoints from the backend:
- `GET /queue/list` - Get queue items
- `GET /queue/current` - Get currently serving number
