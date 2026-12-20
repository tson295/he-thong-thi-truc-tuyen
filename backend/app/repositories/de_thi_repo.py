from collections import defaultdict
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.grading.base import CauCham
from app.models import CaThi, CaThiDeThi, DeThi


class DeThiRepository:
    def __init__(self, s: AsyncSession):
        self.s = s

    async def get(self, ma_de: int) -> DeThi | None:
        return await self.s.get(DeThi, ma_de)

    async def theo_bo(self, ma_bo: str) -> list[DeThi]:
        q = select(DeThi).where(DeThi.ma_bo == ma_bo).order_by(DeThi.ma_de)
        return list((await self.s.execute(q)).scalars())

    async def loc(self, trang_thai=None, ma_hp=None, ma_gv_tao=None) -> list[DeThi]:
        q = select(DeThi).order_by(DeThi.ngay_tao.desc(), DeThi.ma_de)
        if trang_thai:
            q = q.where(DeThi.trang_thai == trang_thai)
        if ma_hp:
            q = q.where(DeThi.ma_hp == ma_hp)
        if ma_gv_tao:
            q = q.where(DeThi.ma_gv_tao == ma_gv_tao)
        return list((await self.s.execute(q)).scalars())

    async def bi_khoa(self, ds_ma_de: list[int], now: datetime) -> bool:
        """QT01: đề đang dùng trong ca đã bắt đầu thì bị khóa."""
        q = (select(CaThi.ma_ca).join(CaThiDeThi, CaThiDeThi.ma_ca == CaThi.ma_ca)
             .where(CaThiDeThi.ma_de.in_(ds_ma_de), CaThi.bat_dau <= now).limit(1))
        return (await self.s.execute(q)).first() is not None

    async def de_cho_sinh_vien(self, ma_de: int) -> list[dict]:
        """DTO đề cho SV: không có trường đáp án (NFR02). Thứ tự câu, lựa chọn theo mã đề đã trộn."""
        de = await self.get(ma_de)
        ket_qua = []
        for dch in de.cau_hoi:
            ch = dch.cau_hoi
            theo_ma = {lc.ma_lc: lc for lc in ch.lua_chon}
            thu_tu = dch.thu_tu_lua_chon or [lc.ma_lc for lc in ch.lua_chon]
            ket_qua.append({
                "maCH": ch.ma_ch, "thuTu": dch.thu_tu, "diem": float(dch.diem), "noiDung": ch.noi_dung,
                "loai": ch.loai, "chuong": ch.chuong,
                "luaChon": [{"maLC": m, "noiDung": theo_ma[m].noi_dung} for m in thu_tu if m in theo_ma],
            })
        return ket_qua

    async def cau_de_cham(self, ma_de: int) -> dict[str, list[CauCham]]:
        """Câu hỏi của mã đề kèm đáp án, nhóm theo loại — chỉ dùng ở máy chủ."""
        de = await self.get(ma_de)
        nhom: dict[str, list[CauCham]] = defaultdict(list)
        for dch in de.cau_hoi:
            ch = dch.cau_hoi
            nhom[ch.loai].append(CauCham(ch.ma_ch, dch.diem, {str(lc.ma_lc) for lc in ch.lua_chon if lc.la_dap_an}))
        return dict(nhom)

    def them(self, de: DeThi) -> None:
        self.s.add(de)

    async def xoa(self, de: DeThi) -> None:
        await self.s.delete(de)
