from datetime import datetime, timedelta

from sqlalchemy import delete, func, literal_column, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import CaThi, CaThiDeThi, DangKyThi, KyThi, PhanCongCoiThi, SinhVien


class CaThiRepository:
    """Kỳ thi, ca thi và các bảng liên kết của ca (đề, sinh viên, giám thị)."""

    def __init__(self, s: AsyncSession):
        self.s = s

    # ---- kỳ thi ----
    async def ky_thi(self, ma_ky: int) -> KyThi | None:
        return await self.s.get(KyThi, ma_ky)

    async def tat_ca_ky_thi(self) -> list[KyThi]:
        return list((await self.s.execute(select(KyThi).order_by(KyThi.ma_ky.desc()))).scalars())

    # ---- ca thi ----
    async def get(self, ma_ca: int, khoa: bool = False) -> CaThi | None:
        if khoa:
            return (await self.s.execute(select(CaThi).where(CaThi.ma_ca == ma_ca).with_for_update()
                                   .execution_options(populate_existing=True))).scalar_one_or_none()
        return await self.s.get(CaThi, ma_ca)

    async def theo_ky(self, ma_ky: int) -> list[CaThi]:
        q = select(CaThi).where(CaThi.ma_ky == ma_ky).order_by(CaThi.bat_dau)
        return list((await self.s.execute(q)).scalars())

    async def theo_trang_thai(self, trang_thai: str) -> list[CaThi]:
        return list((await self.s.execute(select(CaThi).where(CaThi.trang_thai == trang_thai))).scalars())

    async def can_mo(self, now: datetime, truoc_phut: int) -> list[CaThi]:
        q = select(CaThi).where(CaThi.trang_thai == "CHUA_MO", CaThi.da_cong_bo_lich.is_(True),
                                CaThi.bat_dau <= now + timedelta(minutes=truoc_phut))
        return list((await self.s.execute(q)).scalars())

    async def cua_sinh_vien(self, ma_sv: str) -> list[CaThi]:
        q = (select(CaThi).join(DangKyThi, DangKyThi.ma_ca == CaThi.ma_ca)
             .where(DangKyThi.ma_sv == ma_sv, CaThi.da_cong_bo_lich.is_(True)).order_by(CaThi.bat_dau))
        return list((await self.s.execute(q)).scalars())

    async def cua_giam_thi(self, ma_gv: str) -> list[CaThi]:
        q = (select(CaThi).join(PhanCongCoiThi, PhanCongCoiThi.ma_ca == CaThi.ma_ca)
             .where(PhanCongCoiThi.ma_gv == ma_gv).order_by(CaThi.bat_dau))
        return list((await self.s.execute(q)).scalars())

    def them(self, obj) -> None:
        self.s.add(obj)

    # ---- đề của ca ----
    async def de_cua_ca(self, ma_ca: int) -> list[int]:
        q = select(CaThiDeThi.ma_de).where(CaThiDeThi.ma_ca == ma_ca).order_by(CaThiDeThi.ma_de)
        return list((await self.s.execute(q)).scalars())

    async def gan_de(self, ma_ca: int, ds_ma_de: list[int]) -> None:
        if ds_ma_de:
            await self.s.execute(insert(CaThiDeThi).values([{"ma_ca": ma_ca, "ma_de": m} for m in ds_ma_de])
                                 .on_conflict_do_nothing())

    async def go_de(self, ma_ca: int, ma_de: int) -> None:
        await self.s.execute(delete(CaThiDeThi).where(CaThiDeThi.ma_ca == ma_ca, CaThiDeThi.ma_de == ma_de))

    # ---- giám thị ----
    async def giam_thi_cua_ca(self, ma_ca: int) -> list[str]:
        q = select(PhanCongCoiThi.ma_gv).where(PhanCongCoiThi.ma_ca == ma_ca)
        return list((await self.s.execute(q)).scalars())

    async def la_giam_thi(self, ma_ca: int, ma_gv: str) -> bool:
        return await self.s.get(PhanCongCoiThi, (ma_ca, ma_gv)) is not None

    async def phan_cong(self, ma_ca: int, ma_gv: str) -> None:
        await self.s.execute(insert(PhanCongCoiThi).values(ma_ca=ma_ca, ma_gv=ma_gv).on_conflict_do_nothing())

    async def bo_phan_cong(self, ma_ca: int, ma_gv: str) -> None:
        await self.s.execute(delete(PhanCongCoiThi).where(PhanCongCoiThi.ma_ca == ma_ca, PhanCongCoiThi.ma_gv == ma_gv))

    # ---- sinh viên của ca ----
    async def sinh_vien_cua_ca(self, ma_ca: int) -> list[SinhVien]:
        q = (select(SinhVien).join(DangKyThi, DangKyThi.ma_sv == SinhVien.ma_sv)
             .where(DangKyThi.ma_ca == ma_ca).order_by(SinhVien.ma_sv))
        return list((await self.s.execute(q)).scalars())

    async def co_ten_trong_ca(self, ma_ca: int, ma_sv: str) -> bool:
        return await self.s.get(DangKyThi, (ma_ca, ma_sv)) is not None

    async def dem_sinh_vien(self, ma_ca: int) -> int:
        return (await self.s.execute(select(func.count()).where(DangKyThi.ma_ca == ma_ca))).scalar_one()

    async def them_sinh_vien(self, ma_ca: int, ds_ma_sv: list[str]) -> None:
        if ds_ma_sv:
            await self.s.execute(insert(DangKyThi).values([{"ma_ca": ma_ca, "ma_sv": m} for m in ds_ma_sv])
                                 .on_conflict_do_nothing())

    async def xoa_sinh_vien(self, ma_ca: int, ma_sv: str) -> None:
        await self.s.execute(delete(DangKyThi).where(DangKyThi.ma_ca == ma_ca, DangKyThi.ma_sv == ma_sv))

    async def khoa_sinh_vien(self, ds_ma_sv: list[str]) -> None:
        """Khóa hàng SinhVien để hai lần gán đồng thời không cùng lọt qua kiểm tra trùng lịch."""
        if ds_ma_sv:
            await self.s.execute(select(SinhVien.ma_sv).where(SinhVien.ma_sv.in_(ds_ma_sv))
                                 .order_by(SinhVien.ma_sv).with_for_update())

    async def ca_trung_gio(self, ma_ca: int, bat_dau: datetime, ket_thuc: datetime,
                           ds_ma_sv: list[str]) -> list[tuple[str, int, datetime]]:
        """QT03: (maSV, maCa khác, giờ bắt đầu) của các ca giao khung giờ [bat_dau, ket_thuc)."""
        if not ds_ma_sv:
            return []
        ket_thuc_khac = CaThi.bat_dau + CaThi.thoi_luong * literal_column("interval '1 minute'")
        q = (select(DangKyThi.ma_sv, CaThi.ma_ca, CaThi.bat_dau)
             .join(CaThi, CaThi.ma_ca == DangKyThi.ma_ca)
             .where(DangKyThi.ma_sv.in_(ds_ma_sv), CaThi.ma_ca != ma_ca,
                    CaThi.bat_dau < ket_thuc, ket_thuc_khac > bat_dau)
             .order_by(DangKyThi.ma_sv))
        return [tuple(r) for r in (await self.s.execute(q)).all()]
