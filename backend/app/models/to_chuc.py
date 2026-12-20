"""Nhóm Tổ chức thi (5 bảng)."""
from datetime import datetime, timedelta

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class KyThi(Base):
    __tablename__ = "ky_thi"
    ma_ky: Mapped[int] = mapped_column(Integer, primary_key=True)
    ten_ky: Mapped[str] = mapped_column(String(200))
    hoc_ky: Mapped[str] = mapped_column(String(20))


class CaThi(Base):
    __tablename__ = "ca_thi"
    __table_args__ = (CheckConstraint("thoi_luong > 0", name="ck_thoi_luong"),)
    ma_ca: Mapped[int] = mapped_column(Integer, primary_key=True)
    ma_ky: Mapped[int] = mapped_column(ForeignKey("ky_thi.ma_ky"))
    ma_hp: Mapped[str] = mapped_column(ForeignKey("hoc_phan.ma_hp"))
    bat_dau: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    thoi_luong: Mapped[int] = mapped_column(Integer)  # phút
    phong: Mapped[str | None] = mapped_column(String(50))
    trang_thai: Mapped[str] = mapped_column(String(20), default="CHUA_MO")
    da_cong_bo_lich: Mapped[bool] = mapped_column(Boolean, default=False)
    da_cong_bo_diem: Mapped[bool] = mapped_column(Boolean, default=False)
    ngay_cong_bo_diem: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    @property
    def ket_thuc(self) -> datetime:
        return self.bat_dau + timedelta(minutes=self.thoi_luong)

    def da_bat_dau(self, now: datetime) -> bool:
        return now >= self.bat_dau


class CaThiDeThi(Base):
    __tablename__ = "ca_thi_de_thi"
    ma_ca: Mapped[int] = mapped_column(ForeignKey("ca_thi.ma_ca", ondelete="CASCADE"), primary_key=True)
    ma_de: Mapped[int] = mapped_column(ForeignKey("de_thi.ma_de"), primary_key=True)


class DangKyThi(Base):
    __tablename__ = "dang_ky_thi"
    ma_ca: Mapped[int] = mapped_column(ForeignKey("ca_thi.ma_ca", ondelete="CASCADE"), primary_key=True)
    ma_sv: Mapped[str] = mapped_column(ForeignKey("sinh_vien.ma_sv"), primary_key=True)


class PhanCongCoiThi(Base):
    __tablename__ = "phan_cong_coi_thi"
    ma_ca: Mapped[int] = mapped_column(ForeignKey("ca_thi.ma_ca", ondelete="CASCADE"), primary_key=True)
    ma_gv: Mapped[str] = mapped_column(ForeignKey("giang_vien.ma_gv"), primary_key=True)
