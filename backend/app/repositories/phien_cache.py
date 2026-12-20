"""Phiên làm bài trên Redis (QT05): mỗi SV chỉ 1 phiên hoạt động / ca."""
from app.redis_client import redis

TTL_GIAY = 24 * 3600


def _key(ma_sv: str, ma_ca: int) -> str:
    return f"session:{ma_sv}:{ma_ca}"


class PhienCache:
    async def dat_phien(self, ma_sv: str, ma_ca: int, session_id: str) -> str | None:
        """Ghi phiên mới, trả về phiên cũ (nếu có)."""
        return await redis.set(_key(ma_sv, ma_ca), session_id, ex=TTL_GIAY, get=True)

    async def lay_phien(self, ma_sv: str, ma_ca: int) -> str | None:
        return await redis.get(_key(ma_sv, ma_ca))

    async def xoa_phien(self, ma_sv: str, ma_ca: int) -> None:
        await redis.delete(_key(ma_sv, ma_ca))


phien_cache = PhienCache()
