"""Job nền. Hai máy chủ ứng dụng cùng chạy vòng lặp; mỗi lượt chỉ instance giữ khóa Redis mới chạy."""
import asyncio
import logging

from app.config import settings
from app.db import SessionLocal
from app.redis_client import redis
from app.services.exam_service import ExamService, tu_nop_het_gio

log = logging.getLogger("jobs")


async def mo_ca() -> int:
    async with SessionLocal() as s:
        return await ExamService(s).mo_ca_den_gio()


async def vang_thi() -> int:  # markAbsent: quá 15 phút → Vắng thi (QT04)
    async with SessionLocal() as s:
        return await ExamService(s).danh_dau_vang_thi()


async def tam_ngat() -> int:  # mất kết nối quá 30 giây → Tạm ngắt (QT06)
    async with SessionLocal() as s:
        return await ExamService(s).tam_ngat_mat_ket_noi()


async def dong_bo_nhap() -> int:  # nháp Redis → TraLoi (đặc tả 7.3)
    async with SessionLocal() as s:
        return await ExamService(s).dong_bo_nhap()


async def ket_thuc_ca() -> int:
    async with SessionLocal() as s:
        return await ExamService(s).ket_thuc_ca()


JOBS = [  # (tên, chu kỳ giây, hàm)
    ("mo-ca", 20, mo_ca),
    ("vang-thi", 20, vang_thi),
    ("tu-nop", 5, tu_nop_het_gio),  # autoSubmit: hết giờ → tự nộp phần đã lưu (QT06)
    ("tam-ngat", 10, tam_ngat),
    ("dong-bo-nhap", settings.dong_bo_nhap_giay, dong_bo_nhap),
    ("ket-thuc-ca", 60, ket_thuc_ca),
]


async def _vong_lap(ten: str, chu_ky: int, ham) -> None:
    while True:
        try:
            if await redis.set(f"job:{ten}", settings.instance_id, nx=True, px=int(chu_ky * 900)):
                so = await ham()
                if so:
                    log.info("job %s: xử lý %s mục", ten, so)
        except asyncio.CancelledError:
            raise
        except Exception:
            log.exception("job %s lỗi", ten)
        await asyncio.sleep(chu_ky)


def start() -> list[asyncio.Task]:
    return [asyncio.create_task(_vong_lap(*j)) for j in JOBS]
