from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import SuKienViPham


class SuKienViPhamRepository:
    def __init__(self, s: AsyncSession):
        self.s = s

    def them(self, sk: SuKienViPham) -> None:
        self.s.add(sk)

    async def theo_bai_lam(self, ma_bl: int) -> list[SuKienViPham]:
        q = select(SuKienViPham).where(SuKienViPham.ma_bl == ma_bl).order_by(SuKienViPham.thoi_diem)
        return list((await self.s.execute(q)).scalars())
