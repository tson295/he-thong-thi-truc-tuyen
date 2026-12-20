from datetime import datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import BaiLam, CaThi, DangKyThi, DeThiCauHoi, TraLoi
from app.models.bai_lam import DANG_THI
from app.models.enums import TrangThaiBaiLam as TT


class BaiLamRepository:
    """[S23] +luu(bl) +timTheoMa(maBL). Không chứa nghiệp vụ."""

    def __init__(self, s: AsyncSession):
        self.s = s

    async def tim_theo_ma(self, ma_bl: int, khoa: bool = False) -> BaiLam | None:
        q = select(BaiLam).where(BaiLam.ma_bl == ma_bl)
        if khoa:  # giữ khóa hàng và đọc lại giá trị mới nhất
            q = q.with_for_update().execution_options(populate_existing=True)
        return (await self.s.execute(q)).scalar_one_or_none()

    async def tim_theo_sv_ca(self, ma_sv: str, ma_ca: int, khoa: bool = False) -> BaiLam | None:
        q = select(BaiLam).where(BaiLam.ma_sv == ma_sv, BaiLam.ma_ca == ma_ca)
        if khoa:
            q = q.with_for_update().execution_options(populate_existing=True)
        return (await self.s.execute(q)).scalar_one_or_none()

    async def dam_bao_ton_tai(self, ma_sv: str, ma_ca: int) -> None:
        """Bài làm ở Chờ vào thi; UQ(maSV, maCa) bảo đảm mỗi SV chỉ 1 bài / ca."""
        await self.s.execute(insert(BaiLam).values(ma_sv=ma_sv, ma_ca=ma_ca, trang_thai=TT.CHO_VAO_THI,
                                                   cong_gio_phut=0, so_lan_vi_pham=0)
                             .on_conflict_do_nothing(constraint="uq_bai_lam_sv_ca"))

    async def tao_cho_ca(self, ma_ca: int) -> None:
        sv = select(DangKyThi.ma_sv).where(DangKyThi.ma_ca == ma_ca)
        for ma_sv in (await self.s.execute(sv)).scalars():
            await self.dam_bao_ton_tai(ma_sv, ma_ca)

    async def thong_tin_nhanh(self, ma_bl: int):
        """Chỉ đọc cột cần cho luuTraLoi / ghiSuKien (không nạp câu trả lời)."""
        q = select(BaiLam.ma_bl, BaiLam.ma_sv, BaiLam.ma_ca, BaiLam.ma_de, BaiLam.trang_thai, BaiLam.han_nop
                   ).where(BaiLam.ma_bl == ma_bl)
        return (await self.s.execute(q)).first()

    async def cau_thuoc_de(self, ma_de: int, ma_ch: int) -> bool:
        return await self.s.get(DeThiCauHoi, (ma_de, ma_ch)) is not None

    async def luu(self, bl: BaiLam) -> None:
        """Ghi BaiLam + toàn bộ TraLoi; service commit trong cùng một transaction."""
        self.s.add(bl)
        await self.s.flush()

    async def theo_ca(self, ma_ca: int) -> list[BaiLam]:
        q = select(BaiLam).where(BaiLam.ma_ca == ma_ca).order_by(BaiLam.ma_sv)
        return list((await self.s.execute(q)).scalars())

    async def theo_ca_trang_thai(self, ma_ca: int, trang_thai: list[str]) -> list[BaiLam]:
        q = select(BaiLam).where(BaiLam.ma_ca == ma_ca, BaiLam.trang_thai.in_(trang_thai)).order_by(BaiLam.ma_sv)
        return list((await self.s.execute(q)).scalars())

    async def theo_sinh_vien(self, ma_sv: str) -> list[BaiLam]:
        return list((await self.s.execute(select(BaiLam).where(BaiLam.ma_sv == ma_sv))).scalars())

    async def ma_bl_het_gio(self, now: datetime) -> list[int]:
        q = select(BaiLam.ma_bl).where(BaiLam.trang_thai.in_(DANG_THI), BaiLam.han_nop <= now)
        return list((await self.s.execute(q)).scalars())

    async def ma_bl_dang_thi(self) -> list[int]:
        q = select(BaiLam.ma_bl).where(BaiLam.trang_thai.in_(DANG_THI))
        return list((await self.s.execute(q)).scalars())

    async def khoa_neu_dang_thi(self, ma_bl: int) -> bool:
        """Khóa dòng bài làm nếu còn đang thi; đang bị nopBai giữ khóa thì bỏ qua lượt này (SKIP LOCKED)."""
        q = (select(BaiLam.ma_bl).where(BaiLam.ma_bl == ma_bl, BaiLam.trang_thai.in_(DANG_THI))
             .with_for_update(skip_locked=True))
        return (await self.s.execute(q)).scalar_one_or_none() is not None

    async def ghi_nhap_xuong_db(self, ma_bl: int, nhap: dict[int, str | None], luc: datetime) -> None:
        """Upsert TraLoi từ nháp Redis (đặc tả 7.3). Gọi sau khoa_neu_dang_thi, cùng transaction."""
        if not nhap:
            return
        q = insert(TraLoi).values([{"ma_bl": ma_bl, "ma_ch": k, "noi_dung": v, "cap_nhat_luc": luc}
                                   for k, v in nhap.items()])
        q = q.on_conflict_do_update(index_elements=[TraLoi.ma_bl, TraLoi.ma_ch],
                                    set_={"noi_dung": q.excluded.noi_dung, "cap_nhat_luc": q.excluded.cap_nhat_luc})
        await self.s.execute(q)

    async def qua_gio_vao_phong(self, now: datetime, sau_phut: int) -> list[BaiLam]:
        q = (select(BaiLam).join(CaThi, CaThi.ma_ca == BaiLam.ma_ca)
             .where(BaiLam.trang_thai == TT.CHO_VAO_THI, CaThi.bat_dau < now - timedelta(minutes=sau_phut)))
        return list((await self.s.execute(q)).scalars())

    async def dem_dang_mo(self, ma_ca: int) -> int:
        q = select(BaiLam.ma_bl).where(BaiLam.ma_ca == ma_ca,
                                       BaiLam.trang_thai.in_([TT.CHO_VAO_THI, *DANG_THI]))
        return len((await self.s.execute(q)).all())

    async def tang_vi_pham(self, ma_bl: int) -> int:
        q = (update(BaiLam).where(BaiLam.ma_bl == ma_bl)
             .values(so_lan_vi_pham=BaiLam.so_lan_vi_pham + 1).returning(BaiLam.so_lan_vi_pham))
        return (await self.s.execute(q)).scalar_one()

    async def tra_loi(self, ma_tl: int) -> TraLoi | None:
        return await self.s.get(TraLoi, ma_tl)
