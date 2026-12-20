"""Nhóm Ngân hàng & đề (5 bảng)."""
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (ARRAY, Boolean, CheckConstraint, DateTime, ForeignKey, Integer, Numeric,
                        String, Text, func)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class HocPhan(Base):
    __tablename__ = "hoc_phan"
    ma_hp: Mapped[str] = mapped_column(String(20), primary_key=True)
    ten_hp: Mapped[str] = mapped_column(String(200))
    # Tỷ lệ điểm trắc nghiệm trong điểm cuối (UC06), 0..1
    ty_le_trac_nghiem: Mapped[Decimal] = mapped_column(Numeric(3, 2), default=Decimal("1"))


class CauHoi(Base):
    __tablename__ = "cau_hoi"
    __table_args__ = (
        CheckConstraint("do_kho IN ('DE','TB','KHO')", name="ck_do_kho"),
        CheckConstraint("chuong >= 1", name="ck_chuong"),
    )
    ma_ch: Mapped[int] = mapped_column(Integer, primary_key=True)
    ma_hp: Mapped[str] = mapped_column(ForeignKey("hoc_phan.ma_hp"))
    ma_gv: Mapped[str] = mapped_column(ForeignKey("giang_vien.ma_gv"))
    noi_dung: Mapped[str] = mapped_column(Text)
    loai: Mapped[str] = mapped_column(String(30))
    chuong: Mapped[int] = mapped_column(Integer)
    do_kho: Mapped[str] = mapped_column(String(3))
    an: Mapped[bool] = mapped_column(Boolean, default=False)
    ngay_tao: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    lua_chon: Mapped[list["LuaChon"]] = relationship(
        back_populates="cau_hoi", lazy="selectin", cascade="all, delete-orphan", order_by="LuaChon.thu_tu")


class LuaChon(Base):
    __tablename__ = "lua_chon"
    ma_lc: Mapped[int] = mapped_column(Integer, primary_key=True)
    ma_ch: Mapped[int] = mapped_column(ForeignKey("cau_hoi.ma_ch", ondelete="CASCADE"))
    noi_dung: Mapped[str] = mapped_column(Text)
    la_dap_an: Mapped[bool] = mapped_column(Boolean, default=False)
    thu_tu: Mapped[int] = mapped_column(Integer)
    cau_hoi: Mapped[CauHoi] = relationship(back_populates="lua_chon")


class DeThi(Base):
    __tablename__ = "de_thi"
    __table_args__ = (
        CheckConstraint("trang_thai IN ('NHAP','CHO_DUYET','DA_DUYET')", name="ck_trang_thai_de"),
    )
    ma_de: Mapped[int] = mapped_column(Integer, primary_key=True)
    ma_hp: Mapped[str] = mapped_column(ForeignKey("hoc_phan.ma_hp"))
    ma_bo: Mapped[str] = mapped_column(String(40), index=True)  # gom các mã đề sinh cùng lần
    ten: Mapped[str] = mapped_column(String(200))
    ma_gv_tao: Mapped[str] = mapped_column(ForeignKey("giang_vien.ma_gv"))
    ma_gv_duyet: Mapped[str | None] = mapped_column(ForeignKey("giang_vien.ma_gv"))
    trang_thai: Mapped[str] = mapped_column(String(20), default="NHAP")
    ly_do_tra_lai: Mapped[str | None] = mapped_column(Text)
    thoi_luong_goi_y: Mapped[int | None] = mapped_column(Integer)
    ngay_tao: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    ngay_duyet: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    cau_hoi: Mapped[list["DeThiCauHoi"]] = relationship(
        lazy="selectin", cascade="all, delete-orphan", order_by="DeThiCauHoi.thu_tu")


class DeThiCauHoi(Base):
    """CauHoiTrongDe trên mô hình lĩnh vực: thứ tự và điểm của từng câu trong một mã đề."""
    __tablename__ = "de_thi_cau_hoi"
    ma_de: Mapped[int] = mapped_column(ForeignKey("de_thi.ma_de", ondelete="CASCADE"), primary_key=True)
    ma_ch: Mapped[int] = mapped_column(ForeignKey("cau_hoi.ma_ch"), primary_key=True)
    thu_tu: Mapped[int] = mapped_column(Integer)
    diem: Mapped[Decimal] = mapped_column(Numeric(5, 2))
    thu_tu_lua_chon: Mapped[list[int]] = mapped_column(ARRAY(Integer), default=list)  # maLC đã trộn
    cau_hoi: Mapped[CauHoi] = relationship(lazy="selectin")
