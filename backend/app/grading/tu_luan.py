from decimal import Decimal

from app.grading.base import BoCham, CauCham, KetQuaCham


class BoChamTuLuan(BoCham):
    """Không tự chấm: câu có bài viết chờ giảng viên chấm (UC06); câu bỏ trống được 0 điểm."""
    loai = "TU_LUAN"
    phan = "TU_LUAN"
    tu_cham = False  # giảng viên chấm
    ten_hien_thi = "Tự luận"

    def cham(self, cau: list[CauCham], tra_loi: dict[int, str | None]) -> KetQuaCham:
        return KetQuaCham({
            c.ma_ch: None if (tra_loi.get(c.ma_ch) or "").strip() else Decimal("0") for c in cau
        })

    def kiem_tra_cau_hoi(self, lua_chon: list[tuple[str, bool]]) -> None:
        if lua_chon:
            raise self._loi("Câu tự luận không có lựa chọn")
