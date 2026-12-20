"""WebSocket: /ws?token=JWT. Client gửi {"type":"join","room":"..."}; máy chủ kiểm quyền vào phòng.

- SV vào `bai-lam:{maBL}` của chính mình. Ngắt kết nối → Tạm ngắt, nối lại → Đang làm (QT06).
- Giám thị vào `ca:{maCa}:giam-thi` của ca được phân công.
"""
import json
import logging

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.errors import AppError
from app.db import SessionLocal
from app.deps import xac_thuc_token
from app.repositories.bai_lam_repo import BaiLamRepository
from app.repositories.ca_thi_repo import CaThiRepository
from app.services.exam_service import ExamService
from app.ws.hub import hub

router = APIRouter()
log = logging.getLogger("ws")


async def _duoc_vao(nd, room: str) -> int | None:
    """Trả maBL nếu là phòng bài làm của SV; 0 nếu phòng giám thị hợp lệ; None nếu không được vào."""
    parts = room.split(":")
    async with SessionLocal() as s:
        if nd.vai_tro == "student" and len(parts) == 2 and parts[0] == "bai-lam" and parts[1].isdigit():
            bl = await BaiLamRepository(s).thong_tin_nhanh(int(parts[1]))
            return bl.ma_bl if bl and bl.ma_sv == nd.ma_sv else None
        if (nd.vai_tro == "proctor" and len(parts) == 3 and parts[0] == "ca" and parts[2] == "giam-thi"
                and parts[1].isdigit()):
            return 0 if await CaThiRepository(s).la_giam_thi(int(parts[1]), nd.ma_gv) else None
    return None


async def _ket_noi(ma_bl: int, online: bool) -> None:
    async with SessionLocal() as s:
        await ExamService(s).cap_nhat_ket_noi(ma_bl, online)


@router.websocket("/ws")
async def ws_endpoint(ws: WebSocket, token: str = ""):
    try:
        nd = await xac_thuc_token(token)
    except AppError:
        await ws.close(code=4401)
        return
    await ws.accept()
    bai_lam: set[int] = set()
    try:
        while True:
            msg = json.loads(await ws.receive_text())
            if msg.get("type") == "join":
                room = str(msg.get("room", ""))
                ma_bl = await _duoc_vao(nd, room)
                if ma_bl is None:
                    await ws.send_text(json.dumps({"event": "loi", "data": {"thongDiep": "Không được vào phòng " + room}}))
                    continue
                hub.vao(room, ws)
                if ma_bl and ma_bl not in bai_lam:
                    bai_lam.add(ma_bl)
                    await _ket_noi(ma_bl, True)
                await ws.send_text(json.dumps({"event": "da-vao", "data": {"room": room}}))
            elif msg.get("type") == "ping":
                await ws.send_text(json.dumps({"event": "pong", "data": {}}))
    except (WebSocketDisconnect, RuntimeError, json.JSONDecodeError):
        pass
    finally:
        hub.roi(ws)
        for ma_bl in bai_lam:
            try:
                await _ket_noi(ma_bl, False)
            except Exception:
                log.exception("Không cập nhật được trạng thái ngắt kết nối của bài %s", ma_bl)
