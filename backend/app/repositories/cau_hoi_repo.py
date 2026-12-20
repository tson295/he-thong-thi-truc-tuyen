from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import BaiLam, CauHoi, DeThi, DeThiCauHoi, TraLoi
from app.models.bai_lam import DA_NOP_TRO_DI


class CauHoiRepository:
    def __init__(self, s: AsyncSession):
        self.s = s

    async def get(self, ma_ch: int) -> CauHoi | None:
        return await self.s.get(CauHoi, ma_ch)

    async def loc(self, ma_hp: str, chuong=None, do_kho=None, loai=None, ca_an=False) -> list[CauHoi]:
        q = select(CauHoi).where(CauHoi.ma_hp == ma_hp)
        if not ca_an:
            q = q.where(CauHoi.an.is_(False))
        if chuong is not None:
            q = q.where(CauHoi.chuong == chuong)
        if do_kho:
            q = q.where(CauHoi.do_kho == do_kho)
        if loai:
            q = q.where(CauHoi.loai == loai)
        return list((await self.s.execute(q.order_by(CauHoi.chuong, CauHoi.ma_ch))).scalars())

    async def trung_noi_dung(self, ma_hp: str, noi_dung: str, bo_qua: int | None = None) -> CauHoi | None:
        q = select(CauHoi).where(CauHoi.ma_hp == ma_hp, CauHoi.an.is_(False),
                                 func.lower(func.trim(CauHoi.noi_dung)) == noi_dung.strip().lower())
        if bo_qua:
            q = q.where(CauHoi.ma_ch != bo_qua)
        return (await self.s.execute(q.limit(1))).scalar_one_or_none()

    async def dang_dung_trong_de(self, ma_ch: int) -> bool:
        """Câu đã nằm trong đề Chờ duyệt / Đã duyệt thì không sửa nội dung được (giữ nguyên đề đã duyệt)."""
        q = (select(DeThi.ma_de).join(DeThiCauHoi, DeThiCauHoi.ma_de == DeThi.ma_de)
             .where(DeThiCauHoi.ma_ch == ma_ch, DeThi.trang_thai != "NHAP").limit(1))
        return (await self.s.execute(q)).first() is not None

    async def thong_ke(self, ma_hp: str) -> list[tuple[int, int, int]]:
        """FR01/PP8: (maCH, số lượt làm, số lượt đúng) trên các bài đã chấm."""
        q = (select(TraLoi.ma_ch, func.count(TraLoi.ma_tl),
                    func.count(TraLoi.ma_tl).filter(TraLoi.diem == DeThiCauHoi.diem))
             .join(BaiLam, BaiLam.ma_bl == TraLoi.ma_bl)
             .join(DeThiCauHoi, (DeThiCauHoi.ma_de == BaiLam.ma_de) & (DeThiCauHoi.ma_ch == TraLoi.ma_ch))
             .join(CauHoi, CauHoi.ma_ch == TraLoi.ma_ch)
             .where(CauHoi.ma_hp == ma_hp, BaiLam.trang_thai.in_(DA_NOP_TRO_DI), TraLoi.diem.is_not(None))
             .group_by(TraLoi.ma_ch))
        return [tuple(r) for r in (await self.s.execute(q)).all()]

    def them(self, ch: CauHoi) -> None:
        self.s.add(ch)
