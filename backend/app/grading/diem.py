"""Chấm cả bài và tính điểm cuối theo tỷ lệ của học phần (UC06, đặc tả mục 8.3).

diemTN_10 = diemTracNghiem / tongDiemCauTN * 10
diemTL_10 = diemTuLuan     / tongDiemCauTL * 10
diem      = tyLe * diemTN_10 + (1 - tyLe) * diemTL_10      (đề chỉ có trắc nghiệm: diem = diemTN_10)
Làm tròn 2 chữ số thập phân.
"""
from collections import defaultdict
from dataclasses import dataclass
from decimal import ROUND_HALF_UP, Decimal

from app.grading.base import CauCham
from app.grading.registry import lay_bo_cham

HAI_SO = Decimal("0.01")


@dataclass
class TongHop:
    diem_tung_cau: dict[int, Decimal | None]
    diem_tn: Decimal
    tong_tn: Decimal
    diem_tl: Decimal
    tong_tl: Decimal
    con_cho_gv: bool


def cham_bai(cau_theo_loai: dict[str, list[CauCham]], tra_loi: dict[int, str | None],
             diem_da_co: dict[int, Decimal | None] | None = None) -> TongHop:
    """Chấm từng nhóm câu bằng bộ chấm của loại đó. diem_da_co: điểm GV đã chấm (ghi đè câu chờ chấm)."""
    diem: dict[int, Decimal | None] = {}
    tong = defaultdict(lambda: Decimal("0"))
    dat = defaultdict(lambda: Decimal("0"))
    for loai, ds_cau in cau_theo_loai.items():
        bo = lay_bo_cham(loai)
        kq = bo.cham(ds_cau, tra_loi)
        for c in ds_cau:
            d = kq.diem_tung_cau[c.ma_ch]
            if d is None and diem_da_co is not None:
                d = diem_da_co.get(c.ma_ch)
            diem[c.ma_ch] = d
            tong[bo.phan] += c.diem_toi_da
            dat[bo.phan] += d or Decimal("0")
    return TongHop(diem, dat["TRAC_NGHIEM"], tong["TRAC_NGHIEM"], dat["TU_LUAN"], tong["TU_LUAN"],
                   any(d is None for d in diem.values()))


def tinh_diem_cuoi(th: TongHop, ty_le_trac_nghiem: Decimal) -> Decimal:
    tn10 = th.diem_tn / th.tong_tn * 10 if th.tong_tn else None
    tl10 = th.diem_tl / th.tong_tl * 10 if th.tong_tl else None
    if tl10 is None:
        ket_qua = tn10 or Decimal("0")
    elif tn10 is None:
        ket_qua = tl10
    else:
        ket_qua = ty_le_trac_nghiem * tn10 + (1 - ty_le_trac_nghiem) * tl10
    return ket_qua.quantize(HAI_SO, rounding=ROUND_HALF_UP)
