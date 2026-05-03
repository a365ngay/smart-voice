from __future__ import annotations

from fastapi import APIRouter, WebSocket, status

router = APIRouter()


@router.websocket("/tasks/{task_id}")
async def task_updates(websocket: WebSocket, task_id: str) -> None:
    await websocket.accept()
    await websocket.send_json(
        {"event": "not_implemented", "task_id": task_id, "message": "Task updates are not ready yet"}
    )
    await websocket.close(code=status.WS_1000_NORMAL_CLOSURE)
