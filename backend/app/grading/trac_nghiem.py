from decimal import Decimal

from app.grading.base import BoCham, CauCham, KetQuaCham


class BoChamTracNghiem(BoCham):
    """So maLC đã chọn với đáp án đúng; đúng thì được trọn điểm câu."""
    loai = "TRAC_NGHIEM"
    phan = "TRAC_NGHIEM"
    tu_cham = True
    ten_hien_thi = "Trắc nghiệm"

    def cham(self, cau: list[CauCham], tra_loi: dict[int, str | None]) -> KetQuaCham:
        return KetQuaCham({
            c.ma_ch: c.diem_toi_da if tra_loi.get(c.ma_ch) in c.dap_an else Decimal("0") for c in cau
        })

    def kiem_tra_cau_hoi(self, lua_chon: list[tuple[str, bool]]) -> None:
        if len(lua_chon) < 2:
            raise self._loi("Câu trắc nghiệm cần ít nhất 2 lựa chọn")
        if any(not nd.strip() for nd, _ in lua_chon):
            raise self._loi("Lựa chọn không được để trống")
        so_dung = sum(1 for _, dung in lua_chon if dung)
        if so_dung == 0:
            raise self._loi("Chưa chọn đáp án đúng")  # ngoại lệ UC01
        if so_dung > 1:
            raise self._loi("Câu trắc nghiệm chỉ có 1 đáp án đúng")
