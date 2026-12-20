from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import HocPhan


class HocPhanRepository:
    def __init__(self, s: AsyncSession):
        self.s = s

    async def get(self, ma_hp: str) -> HocPhan | None:
        return await self.s.get(HocPhan, ma_hp)

    async def tat_ca(self) -> list[HocPhan]:
        return list((await self.s.execute(select(HocPhan).order_by(HocPhan.ma_hp))).scalars())
