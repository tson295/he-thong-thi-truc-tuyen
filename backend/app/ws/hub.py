"""WebSocket hub. Hai máy chủ ứng dụng dùng chung kênh Redis Pub/Sub: instance nào phát sự kiện
thì client nối vào instance kia vẫn nhận được.

Phòng: `ca:{maCa}:giam-thi` cho giám thị của ca; `bai-lam:{maBL}` cho sinh viên.
"""
import asyncio
import json
import logging
from collections import defaultdict

from fastapi import WebSocket

from app.redis_client import redis

KENH = "ws-events"
log = logging.getLogger("ws")


class Hub:
    def __init__(self) -> None:
        self.phong: dict[str, set[WebSocket]] = defaultdict(set)
        self._task: asyncio.Task | None = None

    def vao(self, room: str, ws: WebSocket) -> None:
        self.phong[room].add(ws)

    def roi(self, ws: WebSocket) -> None:
        for room in list(self.phong):
            self.phong[room].discard(ws)
            if not self.phong[room]:
                del self.phong[room]

    async def phat(self, room: str, event: str, data: dict) -> None:
        """Phát qua Redis để mọi instance cùng nhận."""
        await redis.publish(KENH, json.dumps({"room": room, "event": event, "data": data}, default=str))

    async def _gui_cuc_bo(self, room: str, msg: str) -> None:
        for ws in list(self.phong.get(room, ())):
            try:
                await ws.send_text(msg)
            except Exception:
                self.roi(ws)

    async def _nghe(self) -> None:
        while True:
            try:
                pubsub = redis.pubsub()
                await pubsub.subscribe(KENH)
                async for m in pubsub.listen():
                    if m["type"] != "message":
                        continue
                    goi = json.loads(m["data"])
                    await self._gui_cuc_bo(goi["room"], json.dumps({"event": goi["event"], "data": goi["data"]}))
            except asyncio.CancelledError:
                raise
            except Exception:
                log.exception("Mất kết nối Redis Pub/Sub, thử lại sau 2 giây")
                await asyncio.sleep(2)

    def start(self) -> None:
        self._task = asyncio.create_task(self._nghe())

    async def stop(self) -> None:
        if self._task:
            self._task.cancel()


hub = Hub()


def phong_giam_thi(ma_ca: int) -> str:
    return f"ca:{ma_ca}:giam-thi"


def phong_bai_lam(ma_bl: int) -> str:
    return f"bai-lam:{ma_bl}"
