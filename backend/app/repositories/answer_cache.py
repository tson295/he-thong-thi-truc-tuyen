"""AnswerCache «cache · Redis» [S23]: nháp bài làm. Ghi mỗi lần luuTraLoi, không ghi thẳng PostgreSQL."""
import json
from datetime import datetime

from app.redis_client import redis

TTL_GIAY = 24 * 3600


def _key(ma_bl: int) -> str:
    return f"draft:{ma_bl}"


class AnswerCache:
    async def ghi_nhap(self, ma_bl: int, ma_ch: int, noi_dung: str | None, luc: datetime) -> None:
        key = _key(ma_bl)
        await redis.hset(key, str(ma_ch), json.dumps({"noiDung": noi_dung, "luc": luc.isoformat()}))
        await redis.hset(f"{key}:meta", "daLuuLuc", luc.isoformat())
        await redis.expire(key, TTL_GIAY)
        await redis.expire(f"{key}:meta", TTL_GIAY)

    async def lay_nhap(self, ma_bl: int) -> dict[int, str | None]:
        raw = await redis.hgetall(_key(ma_bl))
        return {int(k): json.loads(v)["noiDung"] for k, v in raw.items()}

    async def da_luu_luc(self, ma_bl: int) -> str | None:
        return await redis.hget(f"{_key(ma_bl)}:meta", "daLuuLuc")

    async def da_dong_bo_luc(self, ma_bl: int) -> str | None:
        return await redis.hget(f"{_key(ma_bl)}:meta", "dongBoLuc")

    async def danh_dau_dong_bo(self, ma_bl: int, luc: str) -> None:
        await redis.hset(f"{_key(ma_bl)}:meta", "dongBoLuc", luc)


answer_cache = AnswerCache()
