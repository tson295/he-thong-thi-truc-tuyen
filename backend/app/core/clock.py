"""Đồng hồ máy chủ. Mọi quy tắc thời gian đọc giờ qua đây để test có thể tua giờ."""
from datetime import datetime, timezone

_offset = None


def now() -> datetime:
    t = datetime.now(timezone.utc)
    return t + _offset if _offset is not None else t


def set_offset(delta) -> None:  # chỉ dùng trong test
    global _offset
    _offset = delta
