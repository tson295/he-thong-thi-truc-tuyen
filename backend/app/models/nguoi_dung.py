"""Nhóm Người dùng (3 bảng). Kế thừa NguoiDung → SinhVien, GiangVien: mỗi lớp một bảng."""
from sqlalchemy import Boolean, CheckConstraint, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db import Base


class NguoiDung(Base):
    __tablename__ = "nguoi_dung"
    __table_args__ = (
        CheckConstraint("vai_tro IN ('student','lecturer','proctor','officer','admin')", name="ck_vai_tro"),
        CheckConstraint("trang_thai IN ('HOAT_DONG','KHOA')", name="ck_trang_thai_nd"),
    )
    ma_nd: Mapped[int] = mapped_column(Integer, primary_key=True)
    ten_dang_nhap: Mapped[str] = mapped_column(String(50), unique=True)
    mat_khau_hash: Mapped[str] = mapped_column(String(100))
    vai_tro: Mapped[str] = mapped_column(String(20))
    ho_ten: Mapped[str] = mapped_column(String(100))
    email: Mapped[str | None] = mapped_column(String(120))
    trang_thai: Mapped[str] = mapped_column(String(10), default="HOAT_DONG")  # HOAT_DONG / KHOA (UC10)

    sinh_vien: Mapped["SinhVien | None"] = relationship(back_populates="nguoi_dung", lazy="selectin")
    giang_vien: Mapped["GiangVien | None"] = relationship(back_populates="nguoi_dung", lazy="selectin")

    @property
    def bi_khoa(self) -> bool:
        return self.trang_thai == "KHOA"


class SinhVien(Base):
    __tablename__ = "sinh_vien"
    ma_sv: Mapped[str] = mapped_column(String(20), primary_key=True)
    ma_nd: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.ma_nd", ondelete="CASCADE"), unique=True)
    ho_ten: Mapped[str] = mapped_column(String(100))
    lop: Mapped[str | None] = mapped_column(String(50))
    nguoi_dung: Mapped[NguoiDung] = relationship(back_populates="sinh_vien", lazy="raise")


class GiangVien(Base):
    """Giảng viên, trưởng bộ môn và giám thị (cán bộ coi thi) đều có một bản ghi ở đây."""
    __tablename__ = "giang_vien"
    ma_gv: Mapped[str] = mapped_column(String(20), primary_key=True)
    ma_nd: Mapped[int] = mapped_column(ForeignKey("nguoi_dung.ma_nd", ondelete="CASCADE"), unique=True)
    ho_ten: Mapped[str] = mapped_column(String(100))
    bo_mon: Mapped[str | None] = mapped_column(String(100))
    la_truong_bo_mon: Mapped[bool] = mapped_column(Boolean, default=False)
    nguoi_dung: Mapped[NguoiDung] = relationship(back_populates="giang_vien", lazy="raise")
