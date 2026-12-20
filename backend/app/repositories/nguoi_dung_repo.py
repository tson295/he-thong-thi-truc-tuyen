from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import GiangVien, NguoiDung, SinhVien


class NguoiDungRepository:
    def __init__(self, s: AsyncSession):
        self.s = s

    async def theo_ten_dang_nhap(self, ten: str) -> NguoiDung | None:
        return (await self.s.execute(select(NguoiDung).where(NguoiDung.ten_dang_nhap == ten))).scalar_one_or_none()

    async def get(self, ma_nd: int) -> NguoiDung | None:
        return await self.s.get(NguoiDung, ma_nd)

    async def tat_ca(self, vai_tro: str | None = None, trang_thai: str | None = None) -> list[NguoiDung]:
        q = select(NguoiDung).order_by(NguoiDung.vai_tro, NguoiDung.ten_dang_nhap)
        if vai_tro:
            q = q.where(NguoiDung.vai_tro == vai_tro)
        if trang_thai:
            q = q.where(NguoiDung.trang_thai == trang_thai)
        return list((await self.s.execute(q)).scalars())

    async def sinh_vien(self, ma_sv: str) -> SinhVien | None:
        return await self.s.get(SinhVien, ma_sv)

    async def sinh_vien_nhieu(self, ds_ma: list[str]) -> list[SinhVien]:
        if not ds_ma:
            return []
        return list((await self.s.execute(select(SinhVien).where(SinhVien.ma_sv.in_(ds_ma)))).scalars())

    async def giang_vien(self, ma_gv: str) -> GiangVien | None:
        return await self.s.get(GiangVien, ma_gv)

    async def giang_vien_theo_vai_tro(self, vai_tro: str) -> list[GiangVien]:
        q = (select(GiangVien).join(NguoiDung, NguoiDung.ma_nd == GiangVien.ma_nd)
             .where(NguoiDung.vai_tro == vai_tro).order_by(GiangVien.ho_ten))
        return list((await self.s.execute(q)).scalars())

    async def email_sinh_vien(self, ds_ma_sv: list[str]) -> list[str]:
        q = (select(NguoiDung.email).join(SinhVien, SinhVien.ma_nd == NguoiDung.ma_nd)
             .where(SinhVien.ma_sv.in_(ds_ma_sv), NguoiDung.email.is_not(None)))
        return list((await self.s.execute(q)).scalars())

    async def email_giang_vien(self, ds_ma_gv: list[str]) -> list[str]:
        q = (select(NguoiDung.email).join(GiangVien, GiangVien.ma_nd == NguoiDung.ma_nd)
             .where(GiangVien.ma_gv.in_(ds_ma_gv), NguoiDung.email.is_not(None)))
        return list((await self.s.execute(q)).scalars())

    def them(self, obj) -> None:
        self.s.add(obj)
