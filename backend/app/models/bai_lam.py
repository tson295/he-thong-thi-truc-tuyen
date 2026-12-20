"""Nhóm Làm bài & kết quả (4 bảng). BaiLam là trung tâm nghiệp vụ [S10].

Mọi chuyển trạng thái của bài làm đi qua phương thức của entity BaiLam (vòng đời 9 trạng thái [S25]).
Phương thức từ chối chuyển không hợp lệ bằng lỗi 409.
"""
from datetime import datetime, timedelta
from decimal import Decimal

from sqlalchemy import (CheckConstraint, DateTime, ForeignKey, Integer, Numeric, String, Text,
                        UniqueConstraint)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.errors import vi_pham
from app.db import Base
from app.models.enums import TrangThaiBaiLam as TT

# Bảng chuyển trạng thái hợp lệ [S25]
_CHUYEN = {
    TT.CHO_VAO_THI: {TT.DANG_LAM, TT.VANG_THI},
    TT.DANG_LAM: {TT.TAM_NGAT, TT.DA_NOP, TT.DINH_CHI},
    TT.TAM_NGAT: {TT.DANG_LAM, TT.DA_NOP, TT.DINH_CHI},
    TT.DA_NOP: {TT.DA_CHAM},
    TT.DA_CHAM: {TT.DA_CONG_BO},
    TT.DA_CONG_BO: {TT.DANG_PHUC_KHAO},
    TT.DANG_PHUC_KHAO: {TT.DA_CONG_BO},
    TT.VANG_THI: set(),
    TT.DINH_CHI: set(),
}

DANG_THI = (TT.DANG_LAM, TT.TAM_NGAT)
DA_NOP_TRO_DI = (TT.DA_NOP, TT.DA_CHAM, TT.DA_CONG_BO, TT.DANG_PHUC_KHAO)


class BaiLam(Base):
    __tablename__ = "bai_lam"
    __table_args__ = (
        UniqueConstraint("ma_sv", "ma_ca", name="uq_bai_lam_sv_ca"),  # 1 bài / SV / ca (QT05)
        CheckConstraint("cong_gio_phut BETWEEN 0 AND 15", name="ck_cong_gio"),  # QT07
    )
    ma_bl: Mapped[int] = mapped_column(Integer, primary_key=True)
    ma_sv: Mapped[str] = mapped_column(ForeignKey("sinh_vien.ma_sv"))
    ma_ca: Mapped[int] = mapped_column(ForeignKey("ca_thi.ma_ca"))
    ma_de: Mapped[int | None] = mapped_column(ForeignKey("de_thi.ma_de"))
    trang_thai: Mapped[str] = mapped_column(String(20), default=TT.CHO_VAO_THI)
    bat_dau_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    han_nop: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cong_gio_phut: Mapped[int] = mapped_column(Integer, default=0)
    nop_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    diem_trac_nghiem: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    diem_tu_luan: Mapped[Decimal | None] = mapped_column(Numeric(6, 2))
    diem: Mapped[Decimal | None] = mapped_column(Numeric(4, 2))  # điểm cuối thang 10
    so_lan_vi_pham: Mapped[int] = mapped_column(Integer, default=0)
    ghi_chu_giam_thi: Mapped[str | None] = mapped_column(Text)  # lý do cộng giờ, đình chỉ

    # Hợp thành: bài làm khóa sau khi nộp; xóa bài làm thì xóa câu trả lời
    tra_loi: Mapped[list["TraLoi"]] = relationship(
        back_populates="bai_lam", lazy="selectin", cascade="all, delete-orphan")

    # ---- vòng đời ----
    def _chuyen(self, toi: TT) -> None:
        hien_tai = TT(self.trang_thai)
        if toi not in _CHUYEN[hien_tai]:
            raise vi_pham("TRANG_THAI", f"Bài làm đang ở trạng thái {hien_tai}, không chuyển sang {toi} được")
        self.trang_thai = toi

    def bat_dau_lam(self, ma_de: int, now: datetime, ket_thuc_ca: datetime) -> None:
        """QT04: giờ nộp chung cho cả ca; vào muộn không được thêm giờ."""
        self._chuyen(TT.DANG_LAM)
        self.ma_de = ma_de
        self.bat_dau_luc = now
        self.han_nop = ket_thuc_ca + timedelta(minutes=self.cong_gio_phut)

    def vang_thi(self) -> None:
        self._chuyen(TT.VANG_THI)

    def tam_ngat(self) -> None:
        self._chuyen(TT.TAM_NGAT)

    def noi_lai(self) -> None:
        self._chuyen(TT.DANG_LAM)

    def con_thoi_gian(self, now: datetime) -> bool:
        return self.han_nop is not None and now < self.han_nop

    def nop(self, ds_tl: dict[int, str | None], now: datetime) -> None:
        """Khóa bài: ghi câu trả lời mới nhất của từng câu, đặt giờ nộp, chuyển Đã nộp."""
        self._chuyen(TT.DA_NOP)
        hien_co = {tl.ma_ch: tl for tl in self.tra_loi}
        for ma_ch, noi_dung in ds_tl.items():
            if ma_ch in hien_co:
                hien_co[ma_ch].noi_dung = noi_dung
            else:
                self.tra_loi.append(TraLoi(ma_ch=ma_ch, noi_dung=noi_dung, cap_nhat_luc=now))
        self.nop_luc = now

    def ghi_diem_tam(self, diem_tn: Decimal, diem_tl: Decimal) -> None:
        self.diem_trac_nghiem, self.diem_tu_luan = diem_tn, diem_tl

    def cham_xong(self, diem_cuoi: Decimal) -> None:
        self._chuyen(TT.DA_CHAM)
        self.diem = diem_cuoi

    def dinh_chi(self, ly_do: str) -> None:
        """QT07: giám thị đình chỉ; bài bị khóa, không chấm."""
        self._chuyen(TT.DINH_CHI)
        self._ghi_chu(f"Đình chỉ: {ly_do}")

    def cong_gio(self, phut: int, ly_do: str, toi_da: int) -> None:
        if TT(self.trang_thai) not in DANG_THI:
            raise vi_pham("TRANG_THAI", "Chỉ cộng giờ cho bài đang làm")
        if phut <= 0:
            raise vi_pham("QT07", "Số phút cộng phải lớn hơn 0")
        if self.cong_gio_phut + phut > toi_da:
            raise vi_pham("QT07", f"Tổng cộng giờ tối đa {toi_da} phút; bài này đã cộng {self.cong_gio_phut} phút")
        self.cong_gio_phut += phut
        self.han_nop = self.han_nop + timedelta(minutes=phut)
        self._ghi_chu(f"Cộng {phut} phút: {ly_do}")

    def cong_bo(self) -> None:
        self._chuyen(TT.DA_CONG_BO)

    def gui_phuc_khao(self) -> None:
        self._chuyen(TT.DANG_PHUC_KHAO)

    def cap_nhat_phuc_khao(self, diem_moi: Decimal) -> None:
        self._chuyen(TT.DA_CONG_BO)
        self.diem = diem_moi

    def _ghi_chu(self, dong: str) -> None:
        self.ghi_chu_giam_thi = f"{self.ghi_chu_giam_thi}\n{dong}" if self.ghi_chu_giam_thi else dong


class TraLoi(Base):
    __tablename__ = "tra_loi"
    __table_args__ = (UniqueConstraint("ma_bl", "ma_ch", name="uq_tra_loi_bl_ch"),)
    ma_tl: Mapped[int] = mapped_column(Integer, primary_key=True)
    ma_bl: Mapped[int] = mapped_column(ForeignKey("bai_lam.ma_bl", ondelete="CASCADE"))
    ma_ch: Mapped[int] = mapped_column(ForeignKey("cau_hoi.ma_ch"))
    noi_dung: Mapped[str | None] = mapped_column(Text)  # maLC đã chọn hoặc văn bản tự luận
    diem: Mapped[Decimal | None] = mapped_column(Numeric(5, 2))
    nhan_xet: Mapped[str | None] = mapped_column(Text)
    cap_nhat_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    bai_lam: Mapped[BaiLam] = relationship(back_populates="tra_loi")


class SuKienViPham(Base):
    __tablename__ = "su_kien_vi_pham"
    ma_sk: Mapped[int] = mapped_column(Integer, primary_key=True)
    ma_bl: Mapped[int] = mapped_column(ForeignKey("bai_lam.ma_bl", ondelete="CASCADE"), index=True)
    loai: Mapped[str] = mapped_column(String(30))
    thoi_diem: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    ghi_chu: Mapped[str | None] = mapped_column(Text)


class PhucKhao(Base):
    __tablename__ = "phuc_khao"
    ma_pk: Mapped[int] = mapped_column(Integer, primary_key=True)
    ma_bl: Mapped[int] = mapped_column(ForeignKey("bai_lam.ma_bl", ondelete="CASCADE"), unique=True)  # QT08
    ly_do: Mapped[str] = mapped_column(Text)
    trang_thai: Mapped[str] = mapped_column(String(20), default="CHO_XU_LY")
    diem_cu: Mapped[Decimal | None] = mapped_column(Numeric(4, 2))
    diem_moi: Mapped[Decimal | None] = mapped_column(Numeric(4, 2))
    phan_hoi: Mapped[str | None] = mapped_column(Text)
    ma_gv_xu_ly: Mapped[str | None] = mapped_column(ForeignKey("giang_vien.ma_gv"))
    gui_luc: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    xu_ly_luc: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
