from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import PhucKhao


class PhucKhaoRepository:
    def __init__(self, s: AsyncSession):
        self.s = s

    async def get(self, ma_pk: int, khoa: bool = False) -> PhucKhao | None:
        q = select(PhucKhao).where(PhucKhao.ma_pk == ma_pk)
        if khoa:
            q = q.with_for_update()
        return (await self.s.execute(q)).scalar_one_or_none()

    async def theo_bai_lam(self, ma_bl: int) -> PhucKhao | None:
        return (await self.s.execute(select(PhucKhao).where(PhucKhao.ma_bl == ma_bl))).scalar_one_or_none()

    async def loc(self, trang_thai: str | None) -> list[PhucKhao]:
        q = select(PhucKhao).order_by(PhucKhao.gui_luc)
        if trang_thai:
            q = q.where(PhucKhao.trang_thai == trang_thai)
        return list((await self.s.execute(q)).scalars())

    def them(self, pk: PhucKhao) -> None:
        self.s.add(pk)
