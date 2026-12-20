"""Đăng ký bộ chấm theo CauHoi.loai. Thêm loại câu mới: thêm một dòng ở đây."""
from app.core.errors import du_lieu_sai
from app.grading.base import BoCham
from app.grading.trac_nghiem import BoChamTracNghiem
from app.grading.tu_luan import BoChamTuLuan

_BO_CHAM: dict[str, BoCham] = {b.loai: b for b in (BoChamTracNghiem(), BoChamTuLuan())}


def lay_bo_cham(loai: str) -> BoCham:
    try:
        return _BO_CHAM[loai]
    except KeyError:
        raise du_lieu_sai(f"Loại câu hỏi không hỗ trợ: {loai}") from None


def cac_loai() -> list[BoCham]:
    return list(_BO_CHAM.values())
