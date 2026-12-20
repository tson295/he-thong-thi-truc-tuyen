"""Dữ liệu vào của API (JSON camelCase, đúng tên trên slide/đặc tả: maBL, hanNop…)."""
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

# Mã viết tắt giữ nguyên chữ hoa như trên slide: maSV, maBL, maCH, maHP, maGV…
_VIET_TAT = {"sv", "bl", "ch", "hp", "gv", "nd", "pk", "lc", "tl", "sk"}


def to_camel(ten: str) -> str:
    dau, *sau = ten.split("_")
    return dau + "".join(w.upper() if w in _VIET_TAT else w.capitalize() for w in sau)


class Vao(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, str_strip_whitespace=True)


# ---- FR14 đăng nhập, UC10 Quản lý tài khoản ----
class DangNhapVao(Vao):
    ten_dang_nhap: str
    mat_khau: str


class TaoNguoiDungVao(Vao):
    ten_dang_nhap: str = Field(min_length=3, max_length=50)
    mat_khau: str = Field(min_length=6)
    vai_tro: str = Field(pattern="^(student|lecturer|proctor|officer|admin)$")
    ho_ten: str = Field(min_length=1)
    email: str | None = None
    ma_sv: str | None = None      # bắt buộc khi vai trò student
    lop: str | None = None
    ma_gv: str | None = None      # bắt buộc khi vai trò lecturer / proctor
    bo_mon: str | None = None
    la_truong_bo_mon: bool = False


class SuaNguoiDungVao(Vao):
    ho_ten: str | None = None
    email: str | None = None
    vai_tro: str | None = Field(default=None, pattern="^(student|lecturer|proctor|officer|admin)$")
    trang_thai: str | None = Field(default=None, pattern="^(HOAT_DONG|KHOA)$")
    la_truong_bo_mon: bool | None = None
    mat_khau: str | None = Field(default=None, min_length=6)


# ---- UC01 ----
class LuaChonVao(Vao):
    noi_dung: str
    la_dap_an: bool = False


class CauHoiVao(Vao):
    noi_dung: str = Field(min_length=1)
    loai: str
    chuong: int = Field(ge=1, le=50)
    do_kho: str = Field(pattern="^(DE|TB|KHO)$")
    lua_chon: list[LuaChonVao] = []
    bo_qua_canh_bao_trung: bool = False


# ---- UC02, UC08 ----
class OMaTran(Vao):
    chuong: int = Field(ge=1)
    do_kho: str = Field(pattern="^(DE|TB|KHO)$")
    loai: str = "TRAC_NGHIEM"
    so_cau: int = Field(ge=0)
    diem_moi_cau: Decimal | None = Field(default=None, gt=0)


class SinhDeVao(Vao):
    ma_hp: str
    ten: str = Field(min_length=1)
    so_cau: int = Field(ge=1, le=200)
    ma_tran: list[OMaTran] = Field(min_length=1)
    so_ma_de: int = Field(ge=1, le=10)
    thoi_luong_goi_y: int | None = Field(default=None, ge=1)


class TraLaiVao(Vao):
    ly_do: str = ""


# ---- UC03 ----
class KyThiVao(Vao):
    ten_ky: str = Field(min_length=1)
    hoc_ky: str = Field(min_length=1)


class CaThiVao(Vao):
    ma_hp: str
    bat_dau: datetime
    thoi_luong: int = Field(ge=1, le=600)
    phong: str | None = None


class SuaCaThiVao(Vao):
    bat_dau: datetime | None = None
    thoi_luong: int | None = Field(default=None, ge=1, le=600)
    phong: str | None = None


class GanDeVao(Vao):
    ds_ma_de: list[int] = Field(min_length=1)


class GanGiamThiVao(Vao):
    ds_ma_gv: list[str] = Field(min_length=1)


class ThemSinhVienVao(Vao):
    ds_ma_sv: list[str] = Field(min_length=1)


# ---- UC04 ----
class TraLoiVao(Vao):
    noi_dung: str | None = None
    client_time: datetime | None = None


class SuKienVao(Vao):
    loai: str = Field(pattern="^(ROI_TAB|THOAT_TOAN_MAN_HINH)$")


# ---- UC05 ----
class CanhCaoVao(Vao):
    noi_dung: str = "Giám thị nhắc nhở: hãy tập trung làm bài, không rời màn hình thi."


class CongGioVao(Vao):
    phut: int = Field(ge=1, le=15)
    ly_do: str = Field(min_length=1)


class DinhChiVao(Vao):
    ly_do: str = Field(min_length=1)


# ---- UC06, UC07 ----
class ChamCauVao(Vao):
    diem: Decimal = Field(ge=0)
    nhan_xet: str | None = None


class PhucKhaoVao(Vao):
    ly_do: str = Field(min_length=1)


class XuLyPhucKhaoVao(Vao):
    phan_hoi: str = Field(min_length=1)
    diem_moi: Decimal | None = Field(default=None, ge=0, le=10)
